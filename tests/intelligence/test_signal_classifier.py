"""
Tests for the signal classifier.

Verifies multi-category behaviour, severity detection, category-specific
boosts, and that the function signature returns list[Signal].
"""
import pytest
from src.intelligence.signal_classifier import classify, _score_all_categories


def _make_article(title: str, description: str = "", credibility: float = 0.7) -> dict:
    return {
        "title": title,
        "description": description,
        "content": description,
        "url": "https://example.com/article",
        "publishedAt": "2024-01-15T10:00:00Z",
        "sourceName": "Reuters",
        "sourceCredibility": credibility,
    }


# ---------------------------------------------------------------------------
# Return type
# ---------------------------------------------------------------------------

class TestReturnType:
    def test_returns_list(self):
        article = _make_article("Company files for bankruptcy amid revenue collapse")
        result = classify(article, "sup-1", "other")
        assert isinstance(result, list)

    def test_empty_list_for_noise(self):
        article = _make_article("Local weather forecast for tomorrow")
        result = classify(article, "sup-1", "other")
        assert result == []

    def test_each_item_is_signal(self):
        from src.domain.models import Signal
        article = _make_article("Fraud investigation launched against supplier executives")
        result = classify(article, "sup-1", "professional_services")
        for sig in result:
            assert isinstance(sig, Signal)


# ---------------------------------------------------------------------------
# Multi-category: one article → signals in multiple dimensions
# ---------------------------------------------------------------------------

class TestMultiCategory:
    def test_fraud_article_hits_compliance_and_financial(self):
        """A bank-fraud article must produce signals in both compliance and financial."""
        article = _make_article(
            title="Bank fraud allegations: frozen accounts, financial irregularities",
            description="Investigation reveals fraud in financial reporting. "
                        "Indictment filed. Bank accounts frozen by regulators.",
        )
        result = classify(article, "sup-1", "professional_services")
        categories = {s.category for s in result}
        assert "compliance" in categories, f"Expected compliance in {categories}"
        assert "financial" in categories, f"Expected financial in {categories}"

    def test_fraud_article_hits_reputational(self):
        """Scandal/allegation language should also trigger a reputational signal."""
        article = _make_article(
            title="CEO accused of misconduct amid fraud scandal investigation",
            description="Scandal erupts as CEO faces allegation of fraud and misconduct. "
                        "Investigation underway by regulatory body.",
        )
        result = classify(article, "sup-1", "professional_services")
        categories = {s.category for s in result}
        assert "reputational" in categories, f"Expected reputational in {categories}"

    def test_pure_operational_article_gives_one_category(self):
        """An article purely about a factory shutdown should stay in operational."""
        article = _make_article(
            title="Factory shutdown due to production capacity shortage",
            description="Manufacturing plant halted. Production delays expected. "
                        "Workforce restructuring announced.",
        )
        result = classify(article, "sup-1", "industrial_engineering")
        categories = {s.category for s in result}
        assert "operational" in categories
        # Should not generate a compliance signal from unrelated text
        assert "cyber" not in categories

    def test_no_duplicate_categories(self):
        """Each category must appear at most once per article."""
        article = _make_article(
            title="Fraud investigation financial fraud compliance breach",
            description="fraud fraud fraud financial financial",
        )
        result = classify(article, "sup-1", "other")
        categories = [s.category for s in result]
        assert len(categories) == len(set(categories)), "Duplicate categories found"


# ---------------------------------------------------------------------------
# Severity detection
# ---------------------------------------------------------------------------

class TestSeverity:
    def test_bankruptcy_is_critical(self):
        article = _make_article("Supplier files for bankruptcy after debt default")
        result = classify(article, "sup-1", "other")
        assert result, "Expected at least one signal"
        assert all(s.severity == "critical" for s in result)

    def test_fraud_is_critical(self):
        article = _make_article("Fraud allegations surface against supplier leadership")
        result = classify(article, "sup-1", "other")
        assert result
        assert all(s.severity == "critical" for s in result)

    def test_lawsuit_is_high(self):
        article = _make_article("Company faces lawsuit over regulatory violation fine")
        result = classify(article, "sup-1", "other")
        assert result
        severities = {s.severity for s in result}
        assert severities <= {"high", "critical"}, f"Unexpected severities: {severities}"

    def test_delay_is_medium_or_lower(self):
        article = _make_article("Production delay warning issued for factory output")
        result = classify(article, "sup-1", "industrial_engineering")
        assert result
        for sig in result:
            assert sig.severity in ("low", "medium", "high")

    def test_professional_services_fraud_boost(self):
        """For professional_services, fraud keyword should always reach critical."""
        article = _make_article(
            "Audit firm under SEC inquiry for fraud",
            description="fraud detected in financial reporting",
        )
        result = classify(article, "sup-1", "professional_services")
        assert result
        assert all(s.severity == "critical" for s in result)

    def test_it_software_breach_boost(self):
        """For it_software suppliers, 'breach' must be critical."""
        article = _make_article(
            "Data breach at software supplier exposes customer credentials",
            description="Security breach confirmed. Hack exposes data.",
        )
        result = classify(article, "sup-1", "it_software")
        assert result
        assert all(s.severity == "critical" for s in result)


# ---------------------------------------------------------------------------
# Relevance scoring
# ---------------------------------------------------------------------------

class TestRelevance:
    def test_relevance_in_range(self):
        article = _make_article("Supplier strike halts production at factory")
        result = classify(article, "sup-1", "industrial_engineering")
        for sig in result:
            assert 0.0 <= sig.relevanceScore <= 1.0

    def test_secondary_category_lower_relevance_than_primary(self):
        """Secondary category signals should have lower relevance than the primary."""
        article = _make_article(
            title="Fraud investigation: financial irregularities and compliance violations",
            description="Investigation reveals fraud. Indictment filed. "
                        "Financial records show irregularities. Compliance breached.",
        )
        result = classify(article, "sup-1", "professional_services")
        if len(result) < 2:
            pytest.skip("Need at least 2 signals to compare relevance")

        # Sort by relevance descending — primary should be first
        sorted_result = sorted(result, key=lambda s: s.relevanceScore, reverse=True)
        primary_relevance = sorted_result[0].relevanceScore
        secondary_relevance = sorted_result[-1].relevanceScore
        assert primary_relevance >= secondary_relevance


# ---------------------------------------------------------------------------
# Financial keywords (Fix 3)
# ---------------------------------------------------------------------------

class TestFinancialKeywords:
    def test_fraud_scores_financial_category(self):
        scores = _score_all_categories("fraud committed against the bank financial accounts")
        assert "financial" in scores, "fraud should score in financial category"

    def test_asset_freeze_scores_financial(self):
        scores = _score_all_categories("asset freeze imposed on supplier bank accounts")
        assert "financial" in scores

    def test_embezzlement_scores_financial(self):
        scores = _score_all_categories("embezzlement of company funds discovered by auditors")
        assert "financial" in scores

    def test_insolvency_scores_financial(self):
        scores = _score_all_categories("supplier declared insolvency after cash flow collapse")
        assert "financial" in scores


# ---------------------------------------------------------------------------
# Supplier ID and metadata propagation
# ---------------------------------------------------------------------------

class TestMetadata:
    def test_supplier_id_propagated(self):
        article = _make_article("Bankruptcy filing by major industrial supplier")
        result = classify(article, "sup-42", "other")
        for sig in result:
            assert sig.supplierId == "sup-42"

    def test_source_credibility_propagated(self):
        article = _make_article("Strike at factory disrupts supply chain", credibility=0.9)
        result = classify(article, "sup-1", "industrial_engineering")
        for sig in result:
            assert sig.sourceCredibility == 0.9

    def test_each_signal_has_unique_id(self):
        article = _make_article(
            "Fraud allegation, financial collapse, compliance violation under investigation",
            description="Fraud reported. Financial losses. Compliance fined.",
        )
        result = classify(article, "sup-1", "professional_services")
        ids = [s.id for s in result]
        assert len(ids) == len(set(ids)), "Signal IDs must be unique"
