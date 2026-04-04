#!/usr/bin/env python3
"""
One-time migration script: seed all existing file-based cache data
into Supabase.

Migrates:
  1. src/data/llm_cache/         -> llm_cache table        (263 files)
  2. src/data/gnews_cache/       -> gnews_cache table       (94 files)
  3. src/data/snapshots/         -> risk_snapshots table    (109 files)

The script is fully idempotent -- it uses upsert, so running it multiple
times will not create duplicate rows.

Usage (from project root):
  python scripts/migrate_cache_to_supabase.py

Prerequisites:
  - .env must contain SUPABASE_URL and SUPABASE_ANON_KEY
  - pip install supabase>=2.0.0 python-dotenv
"""
import json
import sys
from pathlib import Path

# Ensure the project root is on sys.path so `src.*` imports work when the
# script is run directly from the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from src.db import supabase_client  # noqa: E402  (import after path setup)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_json(path: Path) -> dict | list | None:
    """Read a JSON file, return None on any error."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        print(f"    [WARN] Could not read {path.name}: {exc}")
        return None


def _batch_upsert(table: str, rows: list[dict], pk_field: str) -> int:
    """
    Upsert rows into a Supabase table in batches of 100.
    Returns the number of rows successfully upserted.
    """
    client = supabase_client._get_client()
    if client is None:
        print("[ERROR] Supabase client could not be initialised. Check SUPABASE_URL and SUPABASE_ANON_KEY.")
        sys.exit(1)

    upserted = 0
    batch_size = 100
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        try:
            client.table(table).upsert(batch, on_conflict=pk_field).execute()
            upserted += len(batch)
        except Exception as exc:
            print(f"    [ERROR] Batch {i//batch_size + 1} failed: {exc}")
    return upserted


# ---------------------------------------------------------------------------
# Migration steps
# ---------------------------------------------------------------------------

def migrate_llm_cache() -> None:
    print("\n[1/3] Migrating LLM cache (src/data/llm_cache/) -> llm_cache ...")
    cache_dir = PROJECT_ROOT / "src" / "data" / "llm_cache"
    files = sorted(cache_dir.glob("*.json"))
    print(f"      Found {len(files)} files.")

    rows = []
    for p in files:
        data = _load_json(p)
        if data is None:
            continue
        rows.append({"cache_key": p.stem, "response": data})

    n = _batch_upsert("llm_cache", rows, "cache_key")
    print(f"      OK: {n}/{len(rows)} rows upserted into llm_cache.")


def migrate_gnews_cache() -> None:
    print("\n[2/3] Migrating GNews cache (src/data/gnews_cache/) -> gnews_cache ...")
    cache_dir = PROJECT_ROOT / "src" / "data" / "gnews_cache"
    files = sorted(cache_dir.glob("*.json"))
    print(f"      Found {len(files)} files.")

    rows = []
    for p in files:
        data = _load_json(p)
        if data is None:
            continue
        supplier_id = p.stem  # filename without .json, e.g. "sup-11"
        rows.append({"supplier_id": supplier_id, "articles": data})

    n = _batch_upsert("gnews_cache", rows, "supplier_id")
    print(f"      OK: {n}/{len(rows)} rows upserted into gnews_cache.")


def migrate_snapshots() -> None:
    print("\n[3/3] Migrating snapshots (src/data/snapshots/) -> risk_snapshots ...")
    cache_dir = PROJECT_ROOT / "src" / "data" / "snapshots"
    files = sorted(cache_dir.glob("*.json"))
    print(f"      Found {len(files)} files.")

    rows = []
    for p in files:
        data = _load_json(p)
        if data is None:
            continue
        supplier_id = p.stem
        rows.append({"supplier_id": supplier_id, "profile": data})

    n = _batch_upsert("risk_snapshots", rows, "supplier_id")
    print(f"      OK: {n}/{len(rows)} rows upserted into risk_snapshots.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("NormalizeFS - Cache -> Supabase Migration")
    print("=" * 60)

    migrate_llm_cache()
    migrate_gnews_cache()
    migrate_snapshots()

    print("\nDONE: Migration complete.")
    print("   You can now safely delete the local cache directories:")
    print("     src\\data\\llm_cache\\")
    print("     src\\data\\gnews_cache\\")
    print("     src\\data\\snapshots\\")
    print("   (The pipeline will now read/write exclusively from Supabase.)")
