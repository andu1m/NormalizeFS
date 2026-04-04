"""
Supabase client wrapper for NormalizeFS cache tables.

Provides typed helper functions for reading and writing to the three
backend cache tables:
  - llm_cache       : MD5-keyed LLM classifier responses
  - gnews_cache     : Per-supplier GNews article lists (24h TTL)
  - risk_snapshots  : Latest RiskProfile per supplier

Design principles:
  - Lazy singleton: the supabase client is created once on first use.
  - All public functions are fail-safe: any Supabase error is caught,
    logged, and returns None / raises nothing. The pipeline treats a
    cache miss and a transient DB error identically.
  - Thread-safe: supabase-py (v2) uses httpx under the hood which is
    safe for concurrent reads/writes from multiple threads.

Credentials are read from environment variables (load_dotenv() is called
by api.py before any requests come in):
  SUPABASE_URL      = https://<ref>.supabase.co
  SUPABASE_ANON_KEY = <anon or publishable key>
"""
import os
import json
import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------

_client = None


def _get_client():
    """Return a cached supabase.Client, creating it on first call."""
    global _client
    if _client is not None:
        return _client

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
        _client = create_client(url, key)
        logger.info("[DB] Supabase client initialised.")
        return _client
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
        if result.data:
            return result.data["response"]
        return None
    except Exception as exc:
        logger.warning(f"[DB] llm_cache_get error for key {cache_key[:8]}…: {exc}")
        return None


def llm_cache_set(cache_key: str, data: dict) -> None:
    """
    Upsert an LLM response into the cache.

    data may be an empty dict {} (noise article marker) — that is valid
    and intentional; it prevents re-querying the LLM for known-noise articles.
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

    Returns (articles, fetched_at) if a fresh cache entry exists,
    or None if not found / on error.
    The caller is responsible for checking the 24h TTL using fetched_at.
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
        if result.data:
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

    Returns the raw dict (ready to pass to RiskProfile(**data)), or None.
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
        if result.data:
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
