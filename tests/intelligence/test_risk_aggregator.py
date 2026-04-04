"""
Tests for the risk aggregator.

Covers severity-aware dampening, max-dimension component in overall score,
and that zero-signal dimensions don't inflate or suppress scores.
"""
import pytest
from src.intelligence.risk_aggregator import aggregate, _compute_signal_score, _compute_signal_confidence
from src.domain.models import Signal


def _make_signal(
    severity: str,
    category: str,
    credibility: float = 0.8,
    epistemic: str = "fact",
    epistemic_conf: float = 0.8,
) -> Signal:
    return Signal(
        id="sig-test",
        supplierId="sup-1",
        title="Test signal",
        summary="Test",
        source="Reuters",
        sourceCredibility=credibility,
        date="2024-01-15T10:00:00Z",
        relevanceScore=0.8,
        category=category,
        severity=severity,
        epistemic=epistemic,
        epistemicConfidence=epistemic_conf,
        whyItMatters="Test",
    )


# ---------------------------------------------------------------------------
# _compute_signal_score
# ---------------------------------------------------------------------------

class TestComputeSignalScore:
    def test_empty_signals_returns_zero(self):
        assert _compute_signal_score([]) == 0.0

    def test_single_critical_signal_high_score(self):
        signals = [_make_signal("critical", "compliance", credibility=0.9)]
        score = _compute_signal_score(signals)
        # critical × 0.9 × 0.95 damping + 1 × 0.05 ≈ 0.9055
        assert score >= 0.85

    def test_single_low_signal_low_score(self):
        signals = [_make_signal("low", "operational", credibility=0.5)]
        score = _compute_signal_score(signals)
        # 0.15 × 0.5 × 0.75 + 1 × 0.05 ≈ 0.106
        assert score < 0.20

    def test_critical_scores_higher_than_high(self):
        critical = [_make_signal("critical", "compliance", credibility=0.8)]
        high = [_make_signal("high", "compliance", credibility=0.8)]
        assert _compute_signal_score(critical) > _compute_signal_score(high)

    def test_high_scores_higher_than_medium(self):
        high = [_make_signal("high", "compliance", credibility=0.7)]
        medium = [_make_signal("medium", "compliance", credibility=0.7)]
        assert _compute_signal_score(high) > _compute_signal_score(medium)

    def test_volume_bonus_increases_score(self):
        one = [_make_signal("high", "compliance", credibility=0.7)]
        three = [_make_signal("high", "compliance", credibility=0.7)] * 3
        assert _compute_signal_score(three) > _compute_signal_score(one)

    def test_score_capped_at_one(self):
        many = [_make_signal("critical", "compliance", credibility=1.0)] * 20
        assert _compute_signal_score(many) <= 1.0

    def test_score_in_valid_range(self):
        for sev in ("critical", "high", "medium", "low"):
            signals = [_make_signal(sev, "financial", credibility=0.8)] * 3
            score = _compute_signal_score(signals)
            assert 0.0 <= score <= 1.0, f"Out of range for severity={sev}: {score}"


# ---------------------------------------------------------------------------
# Severity-aware damping (Fix 5)
# ---------------------------------------------------------------------------

class TestSeverityAwareDamping:
    def test_critical_damped_less_than_low(self):
        """Three critical signals should produce a higher score than three low signals
        even when raw weights are scaled to be equal (they won't be, but this verifies
        direction of the damping effect on top of severity weights)."""
        critical = [_make_signal("critical", "compliance", credibility=0.5)] * 3
        low = [_make_signal("low", "compliance", credibility=0.5)] * 3
        assert _compute_signal_score(critical) > _compute_signal_score(low)

    def test_three_high_fraud_signals_reach_medium_threshold(self):
        """Three HIGH signals from moderate-credibility sources should cross 0.40."""
        signals = [_make_signal("high", "compliance", credibility=0.6)] * 3
        score = _compute_signal_score(signals)
        assert score >= 0.40, f"Expected >= 0.40, got {score}"


# ---------------------------------------------------------------------------
# Overall score — max-dimension component (Fix 4)
# ---------------------------------------------------------------------------

class TestOverallScore:
    def test_overall_reflects_max_dimension(self):
        """Even with 5 zero-score dimensions, a high compliance score must push
        the overall above zero."""
        signals = [_make_signal("critical", "compliance", credibility=0.9)] * 3
        profile = aggregate(
            signals=signals,
            sanctions_hits=[],
            altman_z=None,
            country="IN",
            category="professional_services",
        )
        # max_dim ≈ 0.87; weighted_sum = 0.87 × 0.30 + 0.38 × 0.05 ≈ 0.28
        # overall = 0.75 × 0.28 + 0.25 × 0.87 ≈ 0.427
        assert profile.overall > 0.35, f"Overall too low: {profile.overall}"

    def test_single_dimension_crisis_not_masked(self):
        """A supplier with critical compliance signals must not show as 'low' risk."""
        signals = [
            _make_signal("critical", "compliance", credibility=0.85),
            _make_signal("critical", "compliance", credibility=0.80),
            _make_signal("high", "compliance", credibility=0.75),
        ]
        profile = aggregate(
            signals=signals,
            sanctions_hits=[],
            altman_z=None,
            country="IN",
            category="professional_services",
        )
        assert profile.overallLabel != "low", (
            f"Expected medium/high/critical, got low (overall={profile.overall})"
        )

    def test_no_signals_overall_is_zero_or_geo_floor(self):
        """Without any signals, overall should be very low (only geo baseline)."""
        profile = aggregate(
            signals=[],
            sanctions_hits=[],
            altman_z=None,
            country="DE",
            category="other",
        )
        # Germany geo baseline 0.10 × 0.10 weight = 0.01 in weighted sum
        # max_dim = 0.10; overall = 0.75×0.01 + 0.25×0.10 = 0.0325
        assert profile.overall < 0.20

    def test_zero_signals_gives_low_label(self):
        profile = aggregate(
            signals=[],
            sanctions_hits=[],
            altman_z=None,
            country="US",
            category="other",
        )
        assert profile.overallLabel == "low"

    def test_overall_in_valid_range(self):
        signals = [_make_signal("critical", "financial", credibility=1.0)] * 5
        profile = aggregate(
            signals=signals,
            sanctions_hits=[],
            altman_z=None,
            country="CN",
            category="industrial_engineering",
        )
        assert 0.0 <= profile.overall <= 1.0

    def test_sanctions_hit_raises_compliance(self):
        profile = aggregate(
            signals=[],
            sanctions_hits=[{"name": "Blacklisted Corp"}],
            altman_z=None,
            country="US",
            category="other",
        )
        assert profile.compliance.score >= 0.25
        assert profile.compliance.confidence >= 0.90


# ---------------------------------------------------------------------------
# Confidence calculation
# ---------------------------------------------------------------------------

class TestConfidence:
    def test_no_signals_zero_confidence(self):
        assert _compute_signal_confidence([]) == 0.0

    def test_five_signals_near_max_volume_factor(self):
        signals = [_make_signal("high", "compliance", credibility=0.9)] * 5
        conf = _compute_signal_confidence(signals)
        # volume_factor = 1.0; source_quality = 0.8 × 0.9 = 0.72
        # confidence = 1.0 × 0.4 + 0.72 × 0.6 = 0.832
        assert conf >= 0.70

    def test_confidence_in_valid_range(self):
        signals = [_make_signal("medium", "operational", credibility=0.6)] * 3
        conf = _compute_signal_confidence(signals)
        assert 0.0 <= conf <= 1.0


# ---------------------------------------------------------------------------
# Dimension partitioning
# ---------------------------------------------------------------------------

class TestDimensionPartitioning:
    def test_financial_signals_go_to_financial_dimension(self):
        signals = [_make_signal("critical", "financial", credibility=0.9)]
        profile = aggregate(signals=signals, sanctions_hits=[], country="US", category="other")
        assert profile.financial.score > 0.0
        assert profile.operational.score == 0.0

    def test_cyber_signals_go_to_cyber_dimension(self):
        signals = [_make_signal("critical", "cyber", credibility=0.9)]
        profile = aggregate(signals=signals, sanctions_hits=[], country="US", category="it_software")
        assert profile.cyber.score > 0.0
        assert profile.operational.score == 0.0

    def test_geopolitical_uses_country_baseline(self):
        profile_cn = aggregate(signals=[], sanctions_hits=[], country="CN", category="other")
        profile_de = aggregate(signals=[], sanctions_hits=[], country="DE", category="other")
        assert profile_cn.geopolitical.score > profile_de.geopolitical.score


# ---------------------------------------------------------------------------
# Risk labels
# ---------------------------------------------------------------------------

class TestRiskLabels:
    def test_heavy_multi_signal_reaches_medium_or_above(self):
        signals = (
            [_make_signal("critical", "compliance", credibility=0.85)] * 3
            + [_make_signal("high", "financial", credibility=0.80)] * 2
            + [_make_signal("high", "reputational", credibility=0.75)] * 2
        )
        profile = aggregate(
            signals=signals,
            sanctions_hits=[],
            altman_z=None,
            country="IN",
            category="professional_services",
        )
        assert profile.overallLabel in ("medium", "high", "critical"), (
            f"Expected at least medium, got {profile.overallLabel} (overall={profile.overall})"
        )
