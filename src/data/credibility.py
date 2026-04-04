"""
CRED-1 credibility lookup.
Loads the cred1_current.csv and maps news domains to trust scores (0-1).
"""
import csv
from pathlib import Path
from urllib.parse import urlparse

_CSV_PATH = Path(__file__).parent.parent.parent / "Supplier Dataset" / "cred1_current.csv"

# Module-level cache: domain -> credibility_score
_CRED_MAP: dict[str, float] = {}


def _load() -> None:
    """Load CSV once into memory."""
    global _CRED_MAP
    if _CRED_MAP:
        return
    with open(_CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            domain = row.get("domain", "").strip().lower()
            try:
                score = float(row.get("credibility_score", 0.5))
            except (ValueError, TypeError):
                score = 0.5
            if domain:
                _CRED_MAP[domain] = score

# Curated whitelist of known trustworthy publishers.
# CRED-1 is primarily a blocklist (unreliable/fake sites), so major publishers
# like Reuters or BBC are simply absent. This fills that gap.
_TRUSTED_SOURCES: dict[str, float] = {
    "reuters.com": 0.95, "apnews.com": 0.95, "bbc.com": 0.92, "bbc.co.uk": 0.92,
    "nytimes.com": 0.90, "washingtonpost.com": 0.88, "theguardian.com": 0.88,
    "bloomberg.com": 0.92, "ft.com": 0.93, "wsj.com": 0.91,
    "cnbc.com": 0.85, "cnn.com": 0.82, "aljazeera.com": 0.80,
    "economist.com": 0.90, "sec.gov": 0.98, "europa.eu": 0.95,
    "who.int": 0.95, "un.org": 0.95, "imf.org": 0.93,
    "forbes.com": 0.80, "businessinsider.com": 0.75, "techcrunch.com": 0.78,
    "yahoo.com": 0.70, "news.yahoo.com": 0.72,
}


def get_credibility(url_or_domain: str) -> float:
    """
    Given a URL (https://reuters.com/article/...) or bare domain (reuters.com),
    return a credibility score 0-1.

    Lookup order:
    1. CRED-1 CSV (primarily catches unreliable/fake sites → low scores)
    2. Curated trusted sources whitelist (major publishers → high scores)
    3. Default 0.5 (unknown)
    """
    _load()

    # Extract domain from URL
    if "://" in url_or_domain:
        domain = urlparse(url_or_domain).netloc.lower()
    else:
        domain = url_or_domain.strip().lower()

    # Strip www. prefix
    if domain.startswith("www."):
        domain = domain[4:]

    # Check CRED-1 blocklist first (if it's in there, it's flagged)
    if domain in _CRED_MAP:
        return _CRED_MAP[domain]

    # Check trusted whitelist
    if domain in _TRUSTED_SOURCES:
        return _TRUSTED_SOURCES[domain]

    # Unknown domain — neutral
    return 0.5


def get_credibility_category(score: float) -> str:
    """Map numeric credibility to a human label."""
    if score >= 0.8:
        return "highly_credible"
    elif score >= 0.6:
        return "credible"
    elif score >= 0.4:
        return "mixed"
    elif score >= 0.2:
        return "unreliable"
    return "very_unreliable"
