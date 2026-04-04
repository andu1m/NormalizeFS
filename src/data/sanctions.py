"""
OpenSanctions lookup.
Loads targets.simple.csv and provides fuzzy name matching against the global sanctions database.
"""
import csv
from pathlib import Path
from typing import Optional

_CSV_PATH = Path(__file__).parent.parent.parent / "Supplier Dataset" / "targets.simple.csv"

# Module-level cache
_SANCTIONS_DATA: list[dict] = []


def _load() -> None:
    """Load the OpenSanctions targets CSV once into memory."""
    global _SANCTIONS_DATA
    if _SANCTIONS_DATA:
        return
    with open(_CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            schema = row.get("schema", "")
            # Only keep Organization and Company entries (skip Person for perf)
            if schema in ("Organization", "Company", "LegalEntity"):
                _SANCTIONS_DATA.append({
                    "id": row.get("id", ""),
                    "name": row.get("name", ""),
                    "aliases": row.get("aliases", ""),
                    "countries": row.get("countries", ""),
                    "sanctions": row.get("sanctions", ""),
                    "dataset": row.get("dataset", ""),
                })


def check_sanctions(company_name: str) -> list[dict]:
    """
    Check if a company name appears in the OpenSanctions database.
    Uses case-insensitive substring matching on name and aliases.
    Returns a list of matching sanction entries.
    """
    _load()

    if not company_name or len(company_name) < 3:
        return []

    needle = company_name.lower().strip()
    matches = []

    for entry in _SANCTIONS_DATA:
        name_lower = entry["name"].lower()
        aliases_lower = entry["aliases"].lower()

        # Forward match: supplier name appears in the sanctions entry name/aliases
        if needle in name_lower or needle in aliases_lower:
            matches.append(entry)
        # Reverse match: all *significant* words from the sanctions entry appear
        # as whole words in the supplier name.  Requires ≥2 significant words so
        # that short/generic entries like "Bank" never trigger a false positive.
        else:
            import re as _re
            sig_words = [w for w in _re.split(r'\W+', name_lower) if len(w) >= 4]
            if len(sig_words) >= 2 and all(
                _re.search(r'\b' + _re.escape(w) + r'\b', needle)
                for w in sig_words
            ):
                matches.append(entry)

    return matches[:10]  # Cap at 10 results


def is_sanctioned(company_name: str) -> bool:
    """Quick boolean check."""
    return len(check_sanctions(company_name)) > 0


def get_sanctions_summary(company_name: str) -> Optional[str]:
    """Return a brief summary of any sanctions found."""
    hits = check_sanctions(company_name)
    if not hits:
        return None
    names = [h["name"] for h in hits[:3]]
    datasets = list(set(h["dataset"] for h in hits if h["dataset"]))[:3]
    return f"Matched {len(hits)} sanctions entries ({', '.join(names[:2])}). Datasets: {', '.join(datasets[:2])}"
