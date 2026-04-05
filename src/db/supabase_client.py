"""
Supabase client wrapper for NormalizeFS cache tables.

Provides typed helper functions for reading and writing to the three
backend cache tables:
  - llm_cache       : MD5-keyed LLM classifier responses
  - gnews_cache     : Per-supplier GNews article lists (24h TTL)
  - risk_snapshots  : Latest RiskProfile per supplier

Design principles:
  - Per-thread client: each thread gets its own supabase.Client via
    threading.local(). This avoids WinError 10035 (WSAEWOULDBLOCK) that
    occurs when multiple threads share a single httpx client on Windows.
  - All public functions are fail-safe: any Supabase error is caught,
    logged, and returns None / raises nothing. The pipeline treats a
    cache miss and a transient DB error identically.

Credentials are read from environment variables (load_dotenv() is called
by api.py before any requests come in):
  SUPABASE_URL      = https://<ref>.supabase.co
  SUPABASE_ANON_KEY = <anon or publishable key>
"""
import os
import logging
import threading
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Per-thread client (avoids concurrent socket errors on Windows)
# ---------------------------------------------------------------------------

_thread_local = threading.local()


def _get_client():
    """
    Return a supabase.Client for the current thread, creating one if needed.
    Using threading.local() ensures each pipeline worker thread has its own
    httpx connection pool, preventing WinError 10035 on Windows.
    """
    if getattr(_thread_local, "client", None) is not None:
        return _thread_local.client

    try:
        from supabase import create_client  # type: ignore
    except ImportError:
        logger.error("[DB] supabase-py is not installed. Run: pip install supabase>=2.0.0")
        return None

    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_ANON_KEY", "")

    if not url or not key:
        logger.warning("[DB] SUPABASE_URL or SUPABASE_ANON_KEY not set — cache disabled.")
        return None

    try:
        _thread_local.client = create_client(url, key)
        return _thread_local.client
    except Exception as exc:
        logger.error(f"[DB] Failed to create Supabase client: {exc}")
        return None


# ---------------------------------------------------------------------------
# LLM cache helpers
# ---------------------------------------------------------------------------

def llm_cache_get(cache_key: str) -> Optional[dict]:
    """
    Retrieve a cached LLM response for the given MD5 cache key.
    Returns the parsed JSON dict, or None if not found / on error.
    """
    client = _get_client()
    if client is None:
        return None
    try:
        result = (
            client.table("llm_cache")
            .select("response")
            .eq("cache_key", cache_key)
            .maybe_single()
            .execute()
        )
        if result is not None and result.data:
            return result.data["response"]
        return None
    except Exception as exc:
        logger.warning(f"[DB] llm_cache_get error for key {cache_key[:8]}…: {exc}")
        return None


def llm_cache_set(cache_key: str, data: dict) -> None:
    """
    Upsert an LLM response into the cache.
    data may be {} (noise marker) — that is valid and prevents re-querying.
    """
    client = _get_client()
    if client is None:
        return
    try:
        client.table("llm_cache").upsert(
            {"cache_key": cache_key, "response": data},
            on_conflict="cache_key",
        ).execute()
    except Exception as exc:
        logger.warning(f"[DB] llm_cache_set error for key {cache_key[:8]}…: {exc}")


# ---------------------------------------------------------------------------
# GNews cache helpers
# ---------------------------------------------------------------------------

def gnews_cache_get(supplier_id: str) -> Optional[tuple[list[dict], datetime]]:
    """
    Retrieve cached GNews articles for a supplier.
    Returns (articles, fetched_at) or None if not found / on error.
    The caller checks the 24h TTL using fetched_at.
    """
    client = _get_client()
    if client is None:
        return None
    try:
        result = (
            client.table("gnews_cache")
            .select("articles, fetched_at")
            .eq("supplier_id", supplier_id)
            .maybe_single()
            .execute()
        )
        if result is not None and result.data:
            fetched_at = datetime.fromisoformat(
                result.data["fetched_at"].replace("Z", "+00:00")
            )
            return result.data["articles"], fetched_at
        return None
    except Exception as exc:
        logger.warning(f"[DB] gnews_cache_get error for {supplier_id}: {exc}")
        return None


def gnews_cache_set(supplier_id: str, articles: list[dict]) -> None:
    """Upsert a supplier's GNews article list into the cache."""
    client = _get_client()
    if client is None:
        return
    try:
        client.table("gnews_cache").upsert(
            {
                "supplier_id": supplier_id,
                "articles": articles,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            },
            on_conflict="supplier_id",
        ).execute()
    except Exception as exc:
        logger.warning(f"[DB] gnews_cache_set error for {supplier_id}: {exc}")


# ---------------------------------------------------------------------------
# Risk snapshot helpers
# ---------------------------------------------------------------------------

def snapshot_get(supplier_id: str) -> Optional[dict]:
    """
    Retrieve the latest saved RiskProfile dict for a supplier.
    Returns the raw dict (ready for RiskProfile(**data)), or None.
    """
    client = _get_client()
    if client is None:
        return None
    try:
        result = (
            client.table("risk_snapshots")
            .select("profile")
            .eq("supplier_id", supplier_id)
            .maybe_single()
            .execute()
        )
        if result is not None and result.data:
            return result.data["profile"]
        return None
    except Exception as exc:
        logger.warning(f"[DB] snapshot_get error for {supplier_id}: {exc}")
        return None


def snapshot_set(supplier_id: str, profile: dict) -> None:
    """Upsert the current RiskProfile for a supplier."""
    client = _get_client()
    if client is None:
        return
    try:
        client.table("risk_snapshots").upsert(
            {
                "supplier_id": supplier_id,
                "profile": profile,
                "saved_at": datetime.now(timezone.utc).isoformat(),
            },
            on_conflict="supplier_id",
        ).execute()
    except Exception as exc:
        logger.warning(f"[DB] snapshot_set error for {supplier_id}: {exc}")


# ---------------------------------------------------------------------------
# Full SupplierReport cache (fast startup — avoids re-running the pipeline)
#
# Primary store: Supabase `supplier_reports` table (requires manual creation,
#   see SQL below).
# Fallback store: local disk at src/data/report_cache/ — works with zero
#   Supabase setup, activated automatically when the table is missing.
#
# SQL to create the table in Supabase (run once in the SQL editor):
#   CREATE TABLE supplier_reports (
#     supplier_id TEXT PRIMARY KEY,
#     report      JSONB NOT NULL,
#     saved_at    TIMESTAMPTZ DEFAULT NOW()
#   );
# ---------------------------------------------------------------------------

import json as _json
from pathlib import Path as _Path

_REPORT_TTL_HOURS = 24
_DISK_CACHE_DIR = _Path(__file__).parent.parent / "data" / "report_cache"
_SUPABASE_TABLE_MISSING = False  # flipped on first PGRST205 to stop log spam


def _disk_report_get_all() -> dict[str, tuple[dict, datetime]]:
    """Load all reports from the local disk fallback cache."""
    _DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for f in _DISK_CACHE_DIR.glob("*.json"):
        try:
            data = _json.loads(f.read_text(encoding="utf-8"))
            saved_at = datetime.fromisoformat(data["_saved_at"])
            out[f.stem] = (data["report"], saved_at)
        except Exception:
            pass
    return out


def _disk_report_set(supplier_id: str, report: dict) -> None:
    """Write a report to the local disk fallback cache."""
    _DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"_saved_at": datetime.now(timezone.utc).isoformat(), "report": report}
    (_DISK_CACHE_DIR / f"{supplier_id}.json").write_text(
        _json.dumps(payload), encoding="utf-8"
    )


def full_report_get_all() -> dict[str, tuple[dict, datetime]]:
    """
    Load all cached SupplierReport dicts.
    Tries Supabase first; falls back to local disk when the table is missing.
    Returns {supplier_id: (report_dict, saved_at)}.
    """
    global _SUPABASE_TABLE_MISSING
    client = _get_client()
    if client is not None and not _SUPABASE_TABLE_MISSING:
        try:
            result = client.table("supplier_reports").select("supplier_id, report, saved_at").execute()
            if result is None or not result.data:
                return {}
            out = {}
            for row in result.data:
                saved_at = datetime.fromisoformat(row["saved_at"].replace("Z", "+00:00"))
                out[row["supplier_id"]] = (row["report"], saved_at)
            return out
        except Exception as exc:
            msg = str(exc)
            if "PGRST205" in msg or "supplier_reports" in msg:
                _SUPABASE_TABLE_MISSING = True
                logger.info("[DB] supplier_reports table not found — using disk cache. "
                            "Create it in Supabase: CREATE TABLE supplier_reports "
                            "(supplier_id TEXT PRIMARY KEY, report JSONB NOT NULL, "
                            "saved_at TIMESTAMPTZ DEFAULT NOW());")
            else:
                logger.warning(f"[DB] full_report_get_all error: {exc}")
    return _disk_report_get_all()


def full_report_set(supplier_id: str, report: dict) -> None:
    """
    Persist a full serialised SupplierReport.
    Writes to Supabase when available, otherwise to local disk.
    """
    global _SUPABASE_TABLE_MISSING
    client = _get_client()
    if client is not None and not _SUPABASE_TABLE_MISSING:
        try:
            client.table("supplier_reports").upsert(
                {
                    "supplier_id": supplier_id,
                    "report": report,
                    "saved_at": datetime.now(timezone.utc).isoformat(),
                },
                on_conflict="supplier_id",
            ).execute()
            return
        except Exception as exc:
            msg = str(exc)
            if "PGRST205" in msg or "supplier_reports" in msg:
                _SUPABASE_TABLE_MISSING = True
            else:
                logger.warning(f"[DB] full_report_set error for {supplier_id}: {exc}")
    # Disk fallback
    try:
        _disk_report_set(supplier_id, report)
    except Exception as exc:
        logger.warning(f"[DB] disk report_set error for {supplier_id}: {exc}")


def full_report_delete(supplier_id: str) -> None:
    """
    Remove a full serialised SupplierReport from the cache.
    Deletes from Supabase when available, and also attempts local disk deletion.
    """
    client = _get_client()
    if client is not None and not _SUPABASE_TABLE_MISSING:
        try:
            client.table("supplier_reports").delete().eq("supplier_id", supplier_id).execute()
        except Exception as exc:
            logger.warning(f"[DB] full_report_delete error for {supplier_id}: {exc}")
    # Disk fallback
    try:
        (_DISK_CACHE_DIR / f"{supplier_id}.json").unlink(missing_ok=True)
    except Exception as exc:
        pass
