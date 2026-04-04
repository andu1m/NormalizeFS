"""
Tests for the OpenSanctions lookup.

Covers the forward and reverse substring matching logic, specifically
the fix for F-1: reverse match now requires ALL significant words (>=4 chars)
from the sanctions entry to appear as whole words in the supplier name,
preventing generic single-word or short phrase false positives.
"""
import pytest
from unittest.mock import patch
from src.data.sanctions import check_sanctions


# Minimal fake sanctions dataset for unit testing
_FAKE_SANCTIONS = [
    {
        "id": "s-001",
        "name": "Hezbollah",
        "aliases": "",
        "countries": "LB",
        "sanctions": "US OFAC",
        "dataset": "us_ofac_sdn",
    },
    {
        "id": "s-002",
        "name": "Acme Trading Group",
        "aliases": "ATG Corp",
        "countries": "RU",
        "sanctions": "EU",
        "dataset": "eu_fsf",
    },
    {
        "id": "s-003",
        "name": "Bank",  # Single short word — should never trigger reverse match
        "aliases": "",
        "countries": "IR",
        "sanctions": "US",
        "dataset": "us_ofac_sdn",
    },
    {
        "id": "s-004",
        "name": "Crimson Wave Shipping",
        "aliases": "CWS Ltd",
        "countries": "KP",
        "sanctions": "UN",
        "dataset": "un_sc",
    },
]


def _patched_check(company_name: str) -> list[dict]:
    """Run check_sanctions with the fake dataset injected."""
    with patch("src.data.sanctions._SANCTIONS_DATA", _FAKE_SANCTIONS):
        # Bypass _load() which reads from disk
        return check_sanctions(company_name)


class TestForwardMatch:
    def test_exact_name_match(self):
        """Supplier name that exactly equals a sanctions entry should match."""
        hits = _patched_check("Hezbollah")
        assert len(hits) == 1
        assert hits[0]["id"] == "s-001"

    def test_supplier_name_in_longer_sanctions_name(self):
        """Supplier 'Acme Trading' is a substring of 'Acme Trading Group'."""
        hits = _patched_check("Acme Trading")
        assert any(h["id"] == "s-002" for h in hits)

    def test_alias_forward_match(self):
        """Match via the aliases field."""
        hits = _patched_check("ATG Corp")
        assert any(h["id"] == "s-002" for h in hits)


class TestReverseMatch:
    def test_full_multi_word_reverse_match(self):
        """'Acme Trading Group Ltd' contains all significant words from 'Acme Trading Group'."""
        hits = _patched_check("Acme Trading Group Ltd")
        assert any(h["id"] == "s-002" for h in hits)

    def test_single_word_sanctions_entry_no_false_positive(self):
        """'Bank' is only 4 chars and only 1 word — reverse match must NOT trigger."""
        hits = _patched_check("National Bank Corporation")
        # 'Bank' entry has only 1 significant word, reverse match requires >=2
        assert not any(h["id"] == "s-003" for h in hits)

    def test_partial_word_overlap_no_false_positive(self):
        """'Crimson' alone appears in a supplier name but 'Wave' and 'Shipping' don't."""
        hits = _patched_check("Crimson International Ltd")
        assert not any(h["id"] == "s-004" for h in hits)

    def test_all_words_present_triggers_match(self):
        """Supplier whose name contains all significant words from sanctions entry."""
        hits = _patched_check("Crimson Wave Shipping Holdings")
        assert any(h["id"] == "s-004" for h in hits)


class TestEdgeCases:
    def test_short_company_name_skipped(self):
        """Names under 3 chars return empty immediately."""
        hits = _patched_check("AB")
        assert hits == []

    def test_empty_name_returns_empty(self):
        hits = _patched_check("")
        assert hits == []

    def test_no_match_returns_empty(self):
        hits = _patched_check("Totally Unrelated Company LLC")
        assert hits == []

    def test_results_capped_at_ten(self):
        """Even with many matches, at most 10 results returned."""
        import src.data.sanctions as sanctions_mod
        many = [
            {"id": f"s-{i}", "name": f"Test Company {i}", "aliases": "Test Company",
             "countries": "XX", "sanctions": "XX", "dataset": "test"}
            for i in range(20)
        ]
        with patch.object(sanctions_mod, "_SANCTIONS_DATA", many):
            hits = sanctions_mod.check_sanctions("Test Company")
        assert len(hits) <= 10
