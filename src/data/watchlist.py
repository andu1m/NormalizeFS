import json
from pathlib import Path
from datetime import datetime, timezone

_WATCHLIST_PATH = Path(__file__).parent / "watchlist.json"


def load_watchlist() -> list[dict]:
    """Return all watched companies. Empty list if file is missing or corrupt."""
    if not _WATCHLIST_PATH.exists():
        return []
    try:
        with open(_WATCHLIST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_to_watchlist(name: str, country: str = "", country_name: str = "") -> str:
    """
    Append a new company to the watchlist and return its assigned ID.
    ID scheme: watched-1, watched-2, ...
    """
    entries = load_watchlist()

    # Avoid duplicates (case-insensitive name match)
    for entry in entries:
        if entry.get("name", "").lower() == name.lower():
            return entry["id"]

    # Assign next ID
    existing_ids = [e.get("id", "") for e in entries]
    max_n = 0
    for eid in existing_ids:
        if eid.startswith("watched-"):
            try:
                n = int(eid.split("-")[1])
                max_n = max(max_n, n)
            except (IndexError, ValueError):
                pass
    new_id = f"watched-{max_n + 1}"

    entries.append({
        "id": new_id,
        "name": name,
        "country": country,
        "country_name": country_name,
        "added_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })

    with open(_WATCHLIST_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)

    return new_id


def remove_from_watchlist(company_id: str) -> bool:
    """Remove a company by ID. Returns True if found and removed."""
    entries = load_watchlist()
    new_entries = [e for e in entries if e.get("id") != company_id]
    if len(new_entries) == len(entries):
        return False
    with open(_WATCHLIST_PATH, "w", encoding="utf-8") as f:
        json.dump(new_entries, f, indent=2)
    return True
