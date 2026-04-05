"""
AI Assistant tool functions.

These are the Python functions executed when the LLM issues a tool_call.
They all receive `cached_reports` injected by the API layer so they remain
stateless and independently testable.

Each function returns a JSON-serializable dict.  Never raises — errors are
returned as {"error": "..."} so the LLM can handle them gracefully.
"""
import json
import hashlib
import logging
from typing import Optional

from src.domain.models import SupplierReport
from src.data.supplier_categories import CATEGORY_LABELS

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _fuzzy_find(name: str, reports: list[SupplierReport]) -> Optional[SupplierReport]:
    """
    Case-insensitive supplier name match — three tiers:
      1. Exact match on name or parentName
      2. Whole-word match (regex \\b boundaries) — prevents "HP" matching "HPV Engineering"
      3. Proportional substring — needle must cover ≥ 40 % of the candidate string
         length to avoid short abbreviations matching long unrelated names.
    """
    import re
    needle = name.lower().strip()

    # Tier 1 — exact
    for r in reports:
        if r.name.lower() == needle or (r.parentName and r.parentName.lower() == needle):
            return r

    # Tier 2 — whole-word boundary (e.g. "HP" must be a standalone word)
    pattern = re.compile(r'\b' + re.escape(needle) + r'\b', re.IGNORECASE)
    for r in reports:
        if pattern.search(r.name) or (r.parentName and pattern.search(r.parentName)):
            return r

    # Tier 3 — proportional substring (guards against "HP" ⊂ "HPV Engineering")
    MIN_RATIO = 0.40   # needle must be ≥ 40 % of the candidate field's length
    for r in reports:
        candidates = [r.name.lower(), (r.parentName or '').lower()]
        for c in candidates:
            if c and needle in c and len(needle) / len(c) >= MIN_RATIO:
                return r

    return None



def _dim_dict(d) -> dict:
    return {
        "score": round(d.score * 100, 1),
        "confidence": round(d.confidence * 100, 1),
        "trend": d.trend,
        "topFactors": d.topFactors,
    }


def _summary(r: SupplierReport) -> dict:
    p = r.riskProfile
    return {
        "id": r.id,
        "name": r.name,
        "parentName": r.parentName,
        "category": r.category,
        "categoryLabel": CATEGORY_LABELS.get(r.category, r.category),
        "country": r.country,
        "countryName": r.countryName,
        "overallScore": round(p.overall * 100, 1),
        "overallLabel": p.overallLabel,
        "overallConfidence": round(p.overallConfidence * 100, 1),
        "signalCount": len(r.signals),
        "changeCount": len(r.changes),
        "financialScore": round(p.financial.score * 100, 1),
        "operationalScore": round(p.operational.score * 100, 1),
        "reputationalScore": round(p.reputational.score * 100, 1),
        "complianceScore": round(p.compliance.score * 100, 1),
        "geopoliticalScore": round(p.geopolitical.score * 100, 1),
        "cyberScore": round(p.cyber.score * 100, 1),
    }


def _full_report(r: SupplierReport) -> dict:
    p = r.riskProfile
    return {
        **_summary(r),
        "riskProfile": {
            "financial": _dim_dict(p.financial),
            "operational": _dim_dict(p.operational),
            "reputational": _dim_dict(p.reputational),
            "compliance": _dim_dict(p.compliance),
            "geopolitical": _dim_dict(p.geopolitical),
            "cyber": _dim_dict(p.cyber),
        },
        "topSignals": [
            {
                "title": s.title,
                "category": s.category,
                "severity": s.severity,
                "date": s.date,
                "whyItMatters": s.whyItMatters,
                "source": s.source,
                "url": s.url,
            }
            for s in sorted(r.signals, key=lambda x: x.relevanceScore, reverse=True)[:5]
        ],
        "recentChanges": [
            {
                "dimension": c.dimension,
                "type": c.type,
                "before": c.before,
                "after": c.after,
                "severity": c.severity,
                "explanation": c.explanation,
                "detectedAt": c.detectedAt,
            }
            for c in r.changes[:4]
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# 1. get_supplier_summary
# ─────────────────────────────────────────────────────────────────────────────

def get_supplier_summary(
    cached_reports: list[SupplierReport],
    supplier_id: str = "",
    supplier_name: str = "",
) -> dict:
    """Return a supplier's full risk profile, signals, and recent changes."""
    if supplier_id:
        report = next((r for r in cached_reports if r.id == supplier_id), None)
    elif supplier_name:
        report = _fuzzy_find(supplier_name, cached_reports)
    else:
        return {"error": "Provide supplier_id or supplier_name"}
    if not report:
        return {"error": f"Supplier not found: '{supplier_id or supplier_name}'"}
    return _full_report(report)


# ─────────────────────────────────────────────────────────────────────────────
# 2. search_suppliers
# ─────────────────────────────────────────────────────────────────────────────

def search_suppliers(
    cached_reports: list[SupplierReport],
    query: str = "",
    category: str = "",
    country: str = "",
    risk_label: str = "",
    limit: int = 10,
    sort_by: str = "risk_desc",
) -> dict:
    """Search/filter the supplier portfolio and return ranked matches."""
    results = list(cached_reports)
    if query:
        q = query.lower()
        results = [
            r for r in results
            if q in r.name.lower()
            or q in (r.parentName or "").lower()
            or q in (r.category or "").lower()
            or q in (r.countryName or "").lower()
        ]
    if category:
        results = [r for r in results if r.category == category]
    if country:
        results = [
            r for r in results
            if r.country.upper() == country.upper()
            or r.countryName.lower() == country.lower()
        ]
    if risk_label:
        results = [r for r in results if r.riskProfile.overallLabel == risk_label]

    reverse = sort_by != "risk_asc" and sort_by != "name"
    if sort_by == "name":
        results.sort(key=lambda r: r.name)
    elif sort_by == "risk_asc":
        results.sort(key=lambda r: r.riskProfile.overall)
    else:
        results.sort(key=lambda r: r.riskProfile.overall, reverse=True)

    return {"total": len(results), "suppliers": [_summary(r) for r in results[:limit]]}


# ─────────────────────────────────────────────────────────────────────────────
# 3. get_portfolio_stats
# ─────────────────────────────────────────────────────────────────────────────

def get_portfolio_stats(cached_reports: list[SupplierReport]) -> dict:
    """Return dashboard-level KPIs: counts, averages, distribution, categories."""
    if not cached_reports:
        return {"error": "No supplier data available yet — pipeline may still be loading."}

    total = len(cached_reports)
    scores = [r.riskProfile.overall for r in cached_reports]
    avg = sum(scores) / total

    dist = {l: sum(1 for r in cached_reports if r.riskProfile.overallLabel == l)
            for l in ("low", "medium", "high", "critical")}

    by_cat: dict[str, dict] = {}
    for r in cached_reports:
        label = CATEGORY_LABELS.get(r.category, r.category)
        entry = by_cat.setdefault(label, {"count": 0, "totalRisk": 0.0, "highRiskCount": 0})
        entry["count"] += 1
        entry["totalRisk"] += r.riskProfile.overall
        if r.riskProfile.overallLabel in ("high", "critical"):
            entry["highRiskCount"] += 1
    for v in by_cat.values():
        v["avgRisk"] = round(v["totalRisk"] / v["count"] * 100, 1)
        del v["totalRisk"]

    top5 = sorted(cached_reports, key=lambda r: r.riskProfile.overall, reverse=True)[:5]
    all_sigs = [s for r in cached_reports for s in r.signals]

    return {
        "totalSuppliers": total,
        "averageRiskScore": round(avg * 100, 1),
        "portfolioHealthScore": round((1 - avg) * 100, 1),
        "countriesSpanned": len(set(r.country for r in cached_reports if r.country)),
        "riskDistribution": dist,
        "byCategory": by_cat,
        "topAtRisk": [_summary(r) for r in top5],
        "totalActiveSignals": len(all_sigs),
        "criticalSignals": sum(1 for s in all_sigs if s.severity == "critical"),
        "highSignals": sum(1 for s in all_sigs if s.severity == "high"),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. get_signals_feed
# ─────────────────────────────────────────────────────────────────────────────

def get_signals_feed(
    cached_reports: list[SupplierReport],
    supplier_id: str = "",
    supplier_name: str = "",
    category: str = "",
    severity: str = "",
    limit: int = 10,
) -> dict:
    """Return recent risk signals with optional filters."""
    id_to_name = {r.id: r.name for r in cached_reports}
    reports = cached_reports

    if supplier_id:
        reports = [r for r in reports if r.id == supplier_id]
    elif supplier_name:
        m = _fuzzy_find(supplier_name, cached_reports)
        reports = [m] if m else []

    all_signals = []
    for r in reports:
        for s in r.signals:
            all_signals.append({
                "supplierId": s.supplierId,
                "supplierName": id_to_name.get(s.supplierId, ""),
                "title": s.title,
                "category": s.category,
                "severity": s.severity,
                "date": s.date,
                "source": s.source,
                "url": s.url,
                "whyItMatters": s.whyItMatters,
                "relevanceScore": round(s.relevanceScore * 100, 1),
                "sourceCredibility": round(s.sourceCredibility * 100, 1),
                "epistemic": s.epistemic,
            })

    if category:
        all_signals = [s for s in all_signals if s["category"] == category]
    if severity:
        all_signals = [s for s in all_signals if s["severity"] == severity]

    all_signals.sort(key=lambda s: s["date"], reverse=True)
    return {"total": len(all_signals), "signals": all_signals[:limit]}


# ─────────────────────────────────────────────────────────────────────────────
# 5. get_changes_feed
# ─────────────────────────────────────────────────────────────────────────────

def get_changes_feed(
    cached_reports: list[SupplierReport],
    supplier_id: str = "",
    supplier_name: str = "",
    dimension: str = "",
    limit: int = 10,
) -> dict:
    """Return recent change events detected by the pipeline."""
    id_to_name = {r.id: r.name for r in cached_reports}
    reports = cached_reports

    if supplier_id:
        reports = [r for r in reports if r.id == supplier_id]
    elif supplier_name:
        m = _fuzzy_find(supplier_name, cached_reports)
        reports = [m] if m else []

    all_changes = []
    for r in reports:
        for c in r.changes:
            all_changes.append({
                "supplierId": c.supplierId,
                "supplierName": id_to_name.get(c.supplierId, ""),
                "type": c.type,
                "dimension": c.dimension,
                "before": c.before,
                "after": c.after,
                "severity": c.severity,
                "explanation": c.explanation,
                "detectedAt": c.detectedAt,
            })

    if dimension:
        all_changes = [c for c in all_changes if c["dimension"] == dimension]

    all_changes.sort(key=lambda c: c["detectedAt"], reverse=True)
    return {"total": len(all_changes), "changes": all_changes[:limit]}


# ─────────────────────────────────────────────────────────────────────────────
# 6. get_dimension_detail
# ─────────────────────────────────────────────────────────────────────────────

def get_dimension_detail(
    cached_reports: list[SupplierReport],
    supplier_id: str = "",
    supplier_name: str = "",
    dimension: str = "financial",
) -> dict:
    """Return detailed breakdown of one risk dimension for a supplier."""
    if supplier_id:
        report = next((r for r in cached_reports if r.id == supplier_id), None)
    elif supplier_name:
        report = _fuzzy_find(supplier_name, cached_reports)
    else:
        return {"error": "Provide supplier_id or supplier_name"}
    if not report:
        return {"error": f"Supplier not found"}

    p = report.riskProfile
    dim_map = {
        "financial": p.financial, "operational": p.operational,
        "reputational": p.reputational, "compliance": p.compliance,
        "geopolitical": p.geopolitical, "cyber": p.cyber,
    }
    if dimension not in dim_map:
        return {"error": f"Unknown dimension '{dimension}'. Valid: {', '.join(dim_map)}"}

    dim = dim_map[dimension]
    dim_signals = [s for s in report.signals if s.category == dimension]
    dim_changes = [c for c in report.changes if c.dimension == dimension]

    return {
        "supplierId": report.id,
        "supplierName": report.name,
        "parentName": report.parentName,
        "category": report.category,
        "dimension": dimension,
        "score": round(dim.score * 100, 1),
        "confidence": round(dim.confidence * 100, 1),
        "trend": dim.trend,
        "topFactors": dim.topFactors,
        "signals": [
            {
                "title": s.title,
                "severity": s.severity,
                "date": s.date,
                "whyItMatters": s.whyItMatters,
                "source": s.source,
                "url": s.url,
            }
            for s in sorted(dim_signals, key=lambda x: x.relevanceScore, reverse=True)[:5]
        ],
        "recentChanges": [
            {"type": c.type, "before": c.before, "after": c.after, "explanation": c.explanation}
            for c in dim_changes[:3]
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# 7. find_alternatives
# ─────────────────────────────────────────────────────────────────────────────

def find_alternatives(
    cached_reports: list[SupplierReport],
    supplier_id: str = "",
    supplier_name: str = "",
    product_hint: str = "",
) -> dict:
    """
    Find lower-risk alternative suppliers.

    Works in two modes:
      A) Supplier IS in portfolio → internal (same-category) + LLM-suggested external
      B) Supplier NOT in portfolio → internal is empty, LLM-suggested based on product_hint

    Always returns an alternatives_panel shape — never raises an error for "not found".
    The product_hint drives LLM suggestions so they match the user's actual intent.
    """
    from src.intelligence.alternative_finder import find_internal_alternatives, suggest_llm_alternatives

    # Try to resolve supplier from portfolio
    target = None
    if supplier_id:
        target = next((r for r in cached_reports if r.id == supplier_id), None)
    elif supplier_name:
        m = _fuzzy_find(supplier_name, cached_reports)
        if m:
            supplier_id = m.id
            target = m

    effective_label = product_hint.strip() if product_hint else None

    if target:
        # Mode A — supplier found in portfolio
        internal = find_internal_alternatives(supplier_id, target.category, cached_reports)
        # Use a stable cache key even when product_hint overrides category
        cache_key = f"{supplier_id}-{effective_label or target.category}"
        suggestions = suggest_llm_alternatives(
            supplier_id=cache_key,
            supplier_name=target.parentName or target.name,
            category=target.category,
            risk_label=target.riskProfile.overallLabel,
            existing_names=[r.parentName or r.name for r in cached_reports],
            product_hint=effective_label,
        )
        compare_ids = [supplier_id] + [a["id"] for a in internal[:3]]
        return {
            "targetSupplier": _summary(target),
            "internalAlternatives": internal,
            "suggestedAlternatives": suggestions,
            "compareUrl": f"/compare?ids={','.join(compare_ids)}",
            "note": f"Alternatives scoped to: '{effective_label or CATEGORY_LABELS.get(target.category, target.category)}'",
        }
    else:
        # Mode B — supplier NOT in portfolio, derive suggestions purely from product_hint
        if not effective_label:
            effective_label = supplier_name or "the requested product"

        # Stable cache key based on product hint
        import hashlib
        cache_key = f"noportfolio-{hashlib.md5(effective_label.lower().encode()).hexdigest()[:8]}"

        suggestions = suggest_llm_alternatives(
            supplier_id=cache_key,
            supplier_name=supplier_name or effective_label,
            category="",   # no database category — use product_hint
            risk_label="unknown",
            existing_names=[r.parentName or r.name for r in cached_reports],
            product_hint=effective_label,
        )
        return {
            "targetSupplier": None,
            "notInPortfolio": True,
            "searchedFor": supplier_name or effective_label,
            "internalAlternatives": [],
            "suggestedAlternatives": suggestions,
            "compareUrl": "",
            "note": f"'{supplier_name or effective_label}' is not in your portfolio. Showing external alternatives for: {effective_label}",
        }



# ─────────────────────────────────────────────────────────────────────────────
# 8. compare_suppliers
# ─────────────────────────────────────────────────────────────────────────────

def compare_suppliers(
    cached_reports: list[SupplierReport],
    supplier_ids: list = None,
    supplier_names: list = None,
) -> dict:
    """Compare 2–6 suppliers side-by-side across all risk dimensions."""
    supplier_ids = supplier_ids or []
    supplier_names = supplier_names or []

    reports: list[SupplierReport] = []
    for sid in supplier_ids:
        r = next((r for r in cached_reports if r.id == sid), None)
        if r and r not in reports:
            reports.append(r)
    for name in supplier_names:
        r = _fuzzy_find(name, cached_reports)
        if r and r not in reports:
            reports.append(r)

    if len(reports) < 2:
        return {"error": "Need at least 2 valid suppliers to compare. Please check the names/IDs."}

    dims = ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]
    comparison = []
    for dim in dims:
        row: dict = {"dimension": dim, "suppliers": {}}
        for r in reports:
            d = getattr(r.riskProfile, dim)
            row["suppliers"][r.name] = {
                "score": round(d.score * 100, 1),
                "confidence": round(d.confidence * 100, 1),
                "trend": d.trend,
            }
        comparison.append(row)

    safest = min(reports, key=lambda r: r.riskProfile.overall)
    ids_csv = ",".join(r.id for r in reports)

    return {
        "suppliers": [_summary(r) for r in reports],
        "dimensionComparison": comparison,
        "recommendation": f"**{safest.name}** has the lowest overall risk at {round(safest.riskProfile.overall * 100, 1)}%.",
        "compareUrl": f"/compare?ids={ids_csv}",
    }


# ─────────────────────────────────────────────────────────────────────────────
# 9. check_sanctions_status
# ─────────────────────────────────────────────────────────────────────────────

def check_sanctions_status(
    cached_reports: list[SupplierReport],
    company_name: str = "",
) -> dict:
    """Check if a company name appears in the OpenSanctions database."""
    from src.data.sanctions import check_sanctions
    if not company_name:
        return {"error": "Provide company_name"}
    hits = check_sanctions(company_name)
    return {
        "companyName": company_name,
        "isSanctioned": len(hits) > 0,
        "matchCount": len(hits),
        "matches": [
            {
                "name": h["name"],
                "dataset": h["dataset"],
                "countries": h["countries"],
                "sanctions": (h.get("sanctions") or "")[:200],
            }
            for h in hits[:5]
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# 10. analyze_company
# ─────────────────────────────────────────────────────────────────────────────

def analyze_company(
    cached_reports: list[SupplierReport],
    company_name: str = "",
    country: str = "",
) -> dict:
    """Run the full risk pipeline on any company by name (does not persist to watchlist)."""
    from src.pipeline import run_single_supplier
    if not company_name:
        return {"error": "Provide company_name"}

    existing = _fuzzy_find(company_name, cached_reports)
    if existing:
        return {
            "alreadyInPortfolio": True,
            "message": f"'{company_name}' is already tracked as **{existing.name}**.",
            "report": _full_report(existing),
        }

    stable_id = f"adhoc-{hashlib.md5(company_name.lower().strip().encode()).hexdigest()[:8]}"
    try:
        report = run_single_supplier(
            supplier_id=stable_id,
            supplier_name=company_name.strip(),
            country=country,
        )
        return {"alreadyInPortfolio": False, "report": _full_report(report), "supplierId": stable_id}
    except Exception as e:
        return {"error": str(e)}


# ─────────────────────────────────────────────────────────────────────────────
# 11. add_to_watchlist
# ─────────────────────────────────────────────────────────────────────────────

def add_to_watchlist(
    cached_reports: list[SupplierReport],
    company_name: str = "",
    country: str = "",
) -> dict:
    """Add a company to the persistent watchlist and run the pipeline for it."""
    from src.data.watchlist import save_to_watchlist
    from src.pipeline import run_single_supplier
    if not company_name:
        return {"error": "Provide company_name"}

    company_id = save_to_watchlist(name=company_name.strip(), country=country)
    try:
        report = run_single_supplier(
            supplier_id=company_id,
            supplier_name=company_name.strip(),
            country=country,
        )
        return {
            "success": True,
            "message": f"**{company_name}** has been added to your watchlist and analyzed.",
            "supplierId": company_id,
            "report": _summary(report),
            "_new_report_obj": report,  # consumed by the API layer to update _cached_reports
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


# ─────────────────────────────────────────────────────────────────────────────
# Tool schema registry (OpenRouter / OpenAI function-calling format)
# ─────────────────────────────────────────────────────────────────────────────

def _prop(t: str, desc: str, enum: list = None) -> dict:
    p: dict = {"type": t, "description": desc}
    if enum:
        p["enum"] = enum
    return p


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_supplier_summary",
            "description": "Get a supplier's full risk profile with all 6 dimensions, top signals, and recent changes. Use this whenever asked about a specific company.",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_id": _prop("string", "Supplier ID (e.g. 'sup-5'). Use if known."),
                    "supplier_name": _prop("string", "Supplier name or partial name for fuzzy match."),
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_suppliers",
            "description": "Search, filter, and rank suppliers by name, category, country, or risk level. Use for 'find all X suppliers' or 'who is high risk?' questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": _prop("string", "Free-text search across name, parent, category, country."),
                    "category": _prop("string", "Category slug e.g. 'it_software', 'lab_scientific'."),
                    "country": _prop("string", "ISO-2 country code or country name."),
                    "risk_label": _prop("string", "Filter by risk level.", ["low", "medium", "high", "critical"]),
                    "limit": _prop("integer", "Max results to return (default 10)."),
                    "sort_by": _prop("string", "Sort order.", ["risk_desc", "risk_asc", "name"]),
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_portfolio_stats",
            "description": "Get dashboard-level KPIs: total suppliers, average risk, distribution by label, by category, top-at-risk, signal counts. Use for overall portfolio health questions.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_signals_feed",
            "description": "Get recent risk signals (news events) with optional filters on supplier, category, severity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_id": _prop("string", "Filter to a specific supplier by ID."),
                    "supplier_name": _prop("string", "Filter to a specific supplier by name (fuzzy)."),
                    "category": _prop("string", "Filter by signal category.", ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]),
                    "severity": _prop("string", "Filter by severity.", ["low", "medium", "high", "critical"]),
                    "limit": _prop("integer", "Max results (default 10)."),
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_changes_feed",
            "description": "Get change events detected by the pipeline (score movements ≥10%). Use for 'what changed recently?' questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_id": _prop("string", "Filter by supplier ID."),
                    "supplier_name": _prop("string", "Filter by supplier name."),
                    "dimension": _prop("string", "Filter by risk dimension.", ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]),
                    "limit": _prop("integer", "Max results (default 10)."),
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dimension_detail",
            "description": "Get deep detail on ONE risk dimension for a supplier: score, confidence, trend, top factors, and dimension-specific signals. Use when asked 'why is X's financial risk high?' or when a user clicks Ask AI on a dimension card.",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_id": _prop("string", "Supplier ID."),
                    "supplier_name": _prop("string", "Supplier name (fuzzy match)."),
                    "dimension": _prop("string", "Which dimension to analyze.", ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]),
                },
                "required": ["dimension"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_alternatives",
            "description": (
                "Find lower-risk replacement suppliers for a supplier that IS in the portfolio. "
                "IMPORTANT: always supply 'product_hint' describing what the user actually wants to "
                "replace (e.g. 'HP laptops', 'cleaning services'). "
                "If this returns {\"error\": \"Supplier not found\"}, the supplier is NOT in the "
                "portfolio — do NOT retry with a different name. Instead, call search_suppliers "
                "with the relevant category slug (e.g. category='it_software' for laptops) to show "
                "what equivalent suppliers we DO have, then suggest real external manufacturers "
                "by name for the user to analyze."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_id": _prop("string", "ID of the supplier to replace."),
                    "supplier_name": _prop("string", "Name of the supplier to replace (exact or close match only — do not abbreviate)."),
                    "product_hint": _prop("string", "What the user wants to replace, e.g. 'HP laptops', 'office cleaning contracts'. Always include this."),
                },
            },
        },
    },

    {
        "type": "function",
        "function": {
            "name": "compare_suppliers",
            "description": "Side-by-side comparison of 2–6 suppliers across all 6 risk dimensions. Includes a recommendation and a link to the Compare page.",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier_ids": {"type": "array", "items": {"type": "string"}, "description": "List of supplier IDs."},
                    "supplier_names": {"type": "array", "items": {"type": "string"}, "description": "List of supplier names (fuzzy matched)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_sanctions_status",
            "description": "Check if a company appears in the OpenSanctions database. Returns match count and match details.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": _prop("string", "Name of the company to check."),
                },
                "required": ["company_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_company",
            "description": "Run the full supplier risk pipeline on ANY company by name — even ones not in the portfolio. This may take 10-30 seconds. Does NOT persist to watchlist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": _prop("string", "Full legal or trading name of the company."),
                    "country": _prop("string", "ISO-2 country code (optional, improves geopolitical scoring)."),
                },
                "required": ["company_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_watchlist",
            "description": "Add a company to the persistent watchlist for ongoing monitoring. Runs the full pipeline and the report will appear in the suppliers list. Use when user says 'monitor X', 'add X to watchlist', 'track X'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": _prop("string", "Company name."),
                    "country": _prop("string", "ISO-2 country code (optional)."),
                },
                "required": ["company_name"],
            },
        },
    },
]

# Dispatch map: tool name → function
TOOL_DISPATCH = {
    "get_supplier_summary": get_supplier_summary,
    "search_suppliers": search_suppliers,
    "get_portfolio_stats": get_portfolio_stats,
    "get_signals_feed": get_signals_feed,
    "get_changes_feed": get_changes_feed,
    "get_dimension_detail": get_dimension_detail,
    "find_alternatives": find_alternatives,
    "compare_suppliers": compare_suppliers,
    "check_sanctions_status": check_sanctions_status,
    "analyze_company": analyze_company,
    "add_to_watchlist": add_to_watchlist,
}
