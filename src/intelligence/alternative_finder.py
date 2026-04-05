"""
Alternative supplier finder — hybrid Tier 1 + Tier 2 recommendations.

Tier 1: Same-category suppliers already in the pipeline cache with
        lower risk than the flagged supplier.
Tier 2: LLM-generated suggestions for additional companies in the
        same industry that are NOT in the buyer's existing portfolio.
        Results are cached in Supabase for 7 days.
"""
import os
import json
import logging
import requests
from datetime import datetime, timezone

from src.domain.models import SupplierReport
from src.data.supplier_categories import CATEGORY_LABELS
from src.db import supabase_client

logger = logging.getLogger(__name__)

# Number of days to cache LLM alternative suggestions
_LLM_CACHE_TTL_DAYS = 7

# Risk label ordering for comparison
_RISK_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


# ---------------------------------------------------------------------------
# Tier 1 — Internal portfolio matching
# ---------------------------------------------------------------------------

def find_internal_alternatives(
    supplier_id: str,
    category: str,
    cached_reports: list[SupplierReport],
    max_results: int = 5,
) -> list[dict]:
    """
    Filter cached pipeline reports for same-category suppliers with lower risk.

    Args:
        supplier_id:    ID of the flagged supplier (excluded from results)
        category:       Business category slug (e.g. "it_software")
        cached_reports: All supplier reports currently in memory
        max_results:    Maximum number of alternatives to return

    Returns:
        List of dicts with keys: id, name, category, overallScore, overallLabel, country
    """
    source_report = next((r for r in cached_reports if r.id == supplier_id), None)
    source_score = source_report.riskProfile.overall if source_report else 1.0

    alternatives = []
    for report in cached_reports:
        if report.id == supplier_id:
            continue
        if report.category != category:
            continue
        if report.riskProfile.overall >= source_score:
            continue
        alternatives.append({
            "id": report.id,
            "name": report.name,
            "parentName": report.parentName,
            "category": report.category,
            "overallScore": round(report.riskProfile.overall, 3),
            "overallLabel": report.riskProfile.overallLabel,
            "country": report.country,
            "countryName": report.countryName,
        })

    # Sort by risk score ascending (safest first)
    alternatives.sort(key=lambda r: r["overallScore"])
    return alternatives[:max_results]


# ---------------------------------------------------------------------------
# Tier 2 — LLM-generated suggestions (with Supabase caching)
# ---------------------------------------------------------------------------

def _is_cache_valid(generated_at_str: str) -> bool:
    """Return True if the cached entry is still within the TTL window."""
    try:
        generated_at = datetime.fromisoformat(generated_at_str.replace("Z", "+00:00"))
        age_days = (datetime.now(timezone.utc) - generated_at).total_seconds() / 86400
        return age_days < _LLM_CACHE_TTL_DAYS
    except Exception:
        return False


def suggest_llm_alternatives(
    supplier_id: str,
    supplier_name: str,
    category: str,
    risk_label: str,
    existing_names: list[str],
    product_hint: str = None,
    max_results: int = 5,
) -> list[dict]:
    """
    Ask the LLM to suggest alternative companies in the same industry.

    Results are cached in the `alternative_suggestions` Supabase table
    for _LLM_CACHE_TTL_DAYS days to avoid redundant LLM calls.

    Returns:
        List of dicts with keys: name, rationale, website
        Empty list if OPENROUTER_API_KEY is not set or on any error.
    """
    # --- Check Supabase cache first ---
    client = supabase_client._get_client()
    if client:
        try:
            result = (
                client.table("alternative_suggestions")
                .select("suggestions, generated_at")
                .eq("supplier_id", supplier_id)
                .maybe_single()
                .execute()
            )
            if result is not None and result.data and _is_cache_valid(result.data["generated_at"]):
                logger.info(f"[Alternatives] Cache hit for {supplier_id}")
                return result.data["suggestions"]
        except Exception as exc:
            logger.warning(f"[Alternatives] Cache read error: {exc}")

    # --- Call LLM ---
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    model = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3-haiku")

    if not api_key:
        logger.info("[Alternatives] OPENROUTER_API_KEY not set — skipping LLM suggestions.")
        return []

    category_label = CATEGORY_LABELS.get(category, category.replace("_", " ").title())
    # Use product_hint if provided — it reflects the user's actual intent
    # (e.g. 'HP laptops' rather than the database category 'industrial_engineering')
    effective_subject = product_hint if product_hint else f"{supplier_name} ({category_label} industry)"
    existing_str = ", ".join(existing_names[:20]) if existing_names else "none"

    prompt = f"""You are a procurement advisor helping a buyer find alternative suppliers.

The buyer wants to replace: {effective_subject}
The current supplier "{supplier_name}" has been flagged as {risk_label.upper()} risk.

Suggest exactly {max_results} alternative REAL companies that directly supply "{effective_subject}". 
Focus on the actual product/service category described above — NOT the supplier's database classification.
Only suggest established, reputable companies with a real presence in this market.

For each alternative, provide:
- name: the company's legal or trading name
- rationale: a 1-sentence explanation of why they supply the same product/service
- website: the company's main website URL (use your best knowledge, or "" if unsure)

Exclude these companies already in the buyer's portfolio: {existing_str}

Return ONLY a valid JSON array. No explanation, no markdown, just the JSON array:
[
  {{"name": "...", "rationale": "...", "website": "..."}},
  ...
]"""

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "temperature": 0.3,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=20,
        )
        if not response.ok:
            logger.warning(f"[Alternatives] LLM HTTP {response.status_code}")
            return []

        raw = response.json()
        content = raw["choices"][0]["message"]["content"].strip()

        # Strip markdown code fences if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]

        suggestions = json.loads(content)
        if not isinstance(suggestions, list):
            return []

        # Normalise and cap
        suggestions = [
            {
                "name": str(s.get("name", "")).strip(),
                "rationale": str(s.get("rationale", "")).strip(),
                "website": str(s.get("website", "")).strip(),
            }
            for s in suggestions
            if s.get("name")
        ][:max_results]

        # --- Persist to Supabase cache ---
        if client and suggestions:
            try:
                client.table("alternative_suggestions").upsert(
                    {
                        "supplier_id": supplier_id,
                        "category": category,
                        "suggestions": suggestions,
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                    },
                    on_conflict="supplier_id",
                ).execute()
            except Exception as exc:
                logger.warning(f"[Alternatives] Cache write error: {exc}")

        return suggestions

    except Exception as exc:
        logger.warning(f"[Alternatives] LLM call failed: {exc}")
        return []
