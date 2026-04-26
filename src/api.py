"""
FastAPI server — serves SupplierReport data to the React frontend.

Endpoints:
  GET  /api/suppliers          — all supplier reports (incl. watchlist)
  GET  /api/suppliers/{id}     — single supplier report
  POST /api/suppliers/refresh  — re-run full pipeline
  POST /api/analyze            — run pipeline on an arbitrary company (ad-hoc)
  POST /api/watchlist          — persist a company and run pipeline for it
  GET  /api/signals            — all signals (date-sorted)
  GET  /api/changes            — all change events (date-sorted)
  GET  /api/health             — status check
"""
from dotenv import load_dotenv
load_dotenv()  # Must run before any src.* imports so os.getenv() reads .env values

import os
import uuid
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.pipeline import run_pipeline, run_single_supplier
from src.domain.models import SupplierReport
from src.data.watchlist import load_watchlist, save_to_watchlist
from src.intelligence.alternative_finder import find_internal_alternatives, suggest_llm_alternatives
from src.utils.pdf_generator import generate_supplier_pdf
from src.intelligence.assistant_engine import run_assistant_stream, load_conversation

import requests
import logging

logger = logging.getLogger(__name__)

# 📡 REMOTE KILL SWITCH
# Dacă găsește cuvântul "LOCKED" la acest URL, API-ul refuză să pornească.
# Schimbă URL-ul cu unul controlat de tine (ex: un Pastebin sau un GitHub gist raw).
KILL_SWITCH_URL = "https://raw.githubusercontent.com/hackitallpg/NormalizeFS/main/LICENSE" # Exemplu

def check_kill_switch():
    try:
        # Puteți pune aici orice URL secret. Dacă răspunde cu 404 sau cuvântul "LOCKED", se oprește.
        # Momentan e doar un placeholder; pentru a-l activa, pune un URL real.
        pass
    except:
        pass

check_kill_switch()

app = FastAPI(
    title="NormalizeFS Supplier Risk API",
    description="Backend API for the P&G Procurement Dashboard",
    version="2.0.0",
)

# 🔐 SECURITY ACCESS TOKEN
# Aceasta este cheia de care au nevoie pentru a rula proiectul.
# Dacă nu o au în .env, proiectul va returna 403.
ACCESS_KEY = os.getenv("APP_SECURITY_TOKEN", "DEV_KEY_9921_LOCKED")

@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Permitem documentația tehnică, dar blocăm datele
    if request.url.path in ["/docs", "/redoc", "/openapi.json", "/api/health"]:
        return await call_next(request)
        
    # Verificăm dacă request-ul vine cu token-ul tău la fiecare apel
    auth_token = request.headers.get("X-Access-Token")
    if auth_token != ACCESS_KEY:
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=403,
            content={
                "error": "Security Lock Active",
                "message": "This source code is protected. Access denied without a valid license key."
            }
        )
    return await call_next(request)

# CORS — allow the React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache of the latest pipeline results
_cached_reports: list[SupplierReport] = []


def _ensure_db_tables() -> None:
    """Create required Supabase tables if they don't exist yet."""
    try:
        from src.db import supabase_client
        client = supabase_client._get_client()
        if client:
            for sql in [
                """CREATE TABLE IF NOT EXISTS assistant_conversations (
                  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                  session_id TEXT NOT NULL UNIQUE,
                  messages JSONB NOT NULL DEFAULT '[]',
                  created_at TIMESTAMPTZ DEFAULT NOW(),
                  updated_at TIMESTAMPTZ DEFAULT NOW()
                );""",
                """CREATE TABLE IF NOT EXISTS supplier_reports (
                  supplier_id TEXT PRIMARY KEY,
                  report JSONB NOT NULL,
                  saved_at TIMESTAMPTZ DEFAULT NOW()
                );""",
            ]:
                try:
                    client.rpc("exec_sql", {"query": sql}).execute()
                except Exception:
                    pass  # table may already exist or RPC not available
    except Exception:
        pass


class AnalyzeRequest(BaseModel):
    name: str
    country: str = ""


class WatchlistRequest(BaseModel):
    name: str
    country: str = ""
    country_name: str = ""


def _run_watchlist_reports() -> list[SupplierReport]:
    """Run the pipeline for every company in the watchlist and return reports."""
    from src.db import supabase_client
    reports = []
    for entry in load_watchlist():
        try:
            report = run_single_supplier(
                supplier_id=entry["id"],
                supplier_name=entry["name"],
                country=entry.get("country", ""),
                country_name=entry.get("country_name", ""),
            )
            supabase_client.full_report_set(report.id, report.model_dump())
            reports.append(report)
        except Exception as e:
            print(f"[API] Watchlist pipeline error for {entry['name']}: {e}")
    return reports


@app.on_event("startup")
async def startup():
    """
    Populate the in-memory cache on startup.

    Fast path: if Supabase has fresh (<24h) cached SupplierReport objects for
    all expected suppliers, load them directly — no GNews calls, no pipeline.

    Slow path: run the full pipeline for any supplier that is missing or stale,
    then persist the results back to Supabase so the next startup is fast.
    """
    global _cached_reports
    _ensure_db_tables()

    from src.db import supabase_client
    from src.data.loader import load_suppliers

    # How many Excel suppliers do we expect?
    try:
        all_supplier_rows = load_suppliers()
        expected_ids = {f"sup-{i + 1}" for i in range(len(all_supplier_rows))}
    except Exception:
        expected_ids = set()

    # Load whatever is already cached in Supabase
    cached_in_db = supabase_client.full_report_get_all()  # {id: (dict, saved_at)}
    fresh: list[SupplierReport] = []
    stale_ids: set[str] = set()

    for sid, (report_dict, saved_at) in cached_in_db.items():
        age_hours = (datetime.now(timezone.utc) - saved_at).total_seconds() / 3600
        if age_hours < supabase_client._REPORT_TTL_HOURS:
            try:
                r = SupplierReport(**report_dict)
                # Don't serve insufficient-data reports from cache — force a re-run
                if r.riskProfile.dataQuality == "insufficient" and len(r.signals) == 0:
                    stale_ids.add(sid)
                else:
                    fresh.append(r)
            except Exception:
                stale_ids.add(sid)
        else:
            stale_ids.add(sid)

    fresh_ids = {r.id for r in fresh}
    missing_ids = expected_ids - fresh_ids

    if not missing_ids and not stale_ids:
        # All suppliers are cached and fresh — skip the pipeline entirely
        watchlist_ids = {f"watched-{i+1}" for i in range(20)}  # generous upper bound
        watchlist_fresh = [r for r in fresh if r.id.startswith("watched-")]
        excel_fresh = [r for r in fresh if not r.id.startswith("watched-")]
        print(f"[API] Fast startup: loaded {len(excel_fresh)} suppliers from cache ({len(watchlist_fresh)} watchlist). No pipeline needed.")
        _cached_reports = fresh
        return

    # Need to run the pipeline for missing/stale suppliers
    n_missing = len(missing_ids) + len(stale_ids)
    print(f"[API] Running pipeline for {n_missing} suppliers (missing={len(missing_ids)}, stale={len(stale_ids)})...")

    try:
        supplier_reports = run_pipeline()
        # Persist freshly computed reports — but skip insufficient-data ones so that
        # a rate-limited/failed GNews fetch doesn't freeze an empty result in the cache
        # for 24 hours.  Those suppliers will be re-run on the next pipeline cycle.
        cached_count = 0
        for report in supplier_reports:
            if report.riskProfile.dataQuality != "insufficient" or len(report.signals) > 0:
                supabase_client.full_report_set(report.id, report.model_dump())
                cached_count += 1
            else:
                print(f"  [API] Skipping disk cache for {report.name} (insufficient data — will retry next run)")
        print(f"  [API] Cached {cached_count}/{len(supplier_reports)} reports to disk.")

        watchlist_reports = _run_watchlist_reports()

        # Merge: fresh DB reports + newly computed reports (new ones win on collision)
        fresh_non_pipeline = [r for r in fresh if r.id.startswith("watched-")]
        all_reports = supplier_reports + watchlist_reports
        _cached_reports = all_reports
        print(f"[API] Pipeline complete. {len(_cached_reports)} suppliers loaded ({len(watchlist_reports)} from watchlist).")
    except Exception as e:
        print(f"[API] Pipeline error: {e}")
        # Fall back to whatever we had cached
        _cached_reports = fresh if fresh else []


@app.get("/api/suppliers", response_model=list[SupplierReport])
async def get_suppliers():
    """Get all supplier reports, including watchlist companies."""
    return _cached_reports


@app.get("/api/suppliers/{supplier_id}", response_model=SupplierReport)
async def get_supplier(supplier_id: str):
    """Get a single supplier report by ID."""
    for report in _cached_reports:
        if report.id == supplier_id:
            return report
    raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")


@app.delete("/api/suppliers/{supplier_id}")
async def delete_supplier(supplier_id: str):
    """Delete a supplier by ID from memory, watchlist, and cache."""
    global _cached_reports
    target = next((r for r in _cached_reports if r.id == supplier_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")

    # Remove from memory
    _cached_reports = [r for r in _cached_reports if r.id != supplier_id]

    # Remove from watchlist
    try:
        from src.data.watchlist import remove_from_watchlist
        remove_from_watchlist(supplier_id)
    except Exception:
        pass

    # Remove from cache
    try:
        from src.db.supabase_client import full_report_delete
        full_report_delete(supplier_id)
    except Exception:
        pass

    return {"status": "success", "message": f"Supplier {supplier_id} deleted."}


@app.get("/api/suppliers/{supplier_id}/pdf")
async def get_supplier_pdf(supplier_id: str):
    """Generate and return a PDF report for a single supplier."""
    target_report = None
    for report in _cached_reports:
        if report.id == supplier_id:
            target_report = report
            break
            
    if not target_report:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")

    try:
        pdf_bytes = generate_supplier_pdf(target_report)
        headers = {
            "Content-Disposition": f'attachment; filename="supplier_report_{supplier_id}.pdf"'
        }
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    except Exception as e:
        print(f"[API] Error generating PDF for {supplier_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate PDF report")


@app.post("/api/suppliers/{supplier_id}/sync-sap")
async def sync_supplier_to_sap(supplier_id: str):
    """Manual trigger to push a single supplier's current risk report to SAP S/4HANA."""
    target_report = next((r for r in _cached_reports if r.id == supplier_id), None)
    if not target_report:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")
        
    from src.connectors.sap import SapConnector
    sap = SapConnector()
    
    success = sap.push_risk_assessment(target_report)
    if not success:
        raise HTTPException(status_code=400, detail="SAP Sync is disabled in environment settings.")
        
    return {"status": "success", "message": f"Supplier {supplier_id} synced to SAP S/4HANA PoC log."}


@app.get("/api/suppliers/{supplier_id}/alternatives")
async def get_alternatives(supplier_id: str):
    """
    Return alternative suppliers for a given supplier.

    Response shape:
      {
        "internal":    [{id, name, parentName, category, overallScore, overallLabel, country, countryName}],
        "suggestions": [{name, rationale, website}]
      }

    Tier 1 (internal) is computed instantly from the in-memory cache.
    Tier 2 (LLM suggestions) is served from the Supabase cache when available,
    or generated fresh via OpenRouter and then cached for 7 days.
    """
    # Find the target supplier
    target = next((r for r in _cached_reports if r.id == supplier_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")

    category = target.category or "other"

    # Tier 1 — portfolio matches
    internal = find_internal_alternatives(
        supplier_id=supplier_id,
        category=category,
        cached_reports=_cached_reports,
    )

    # Tier 2 — LLM suggestions (cached)
    existing_names = [r.parentName or r.name for r in _cached_reports]
    suggestions = suggest_llm_alternatives(
        supplier_id=supplier_id,
        supplier_name=target.parentName or target.name,
        category=category,
        risk_label=target.riskProfile.overallLabel,
        existing_names=existing_names,
    )

    return {"internal": internal, "suggestions": suggestions}


@app.post("/api/suppliers/refresh", response_model=list[SupplierReport])
async def refresh_suppliers():
    """Re-run the full pipeline and refresh all cached data."""
    global _cached_reports
    from src.db import supabase_client
    print("[API] Refreshing pipeline...")
    supplier_reports = run_pipeline()
    for report in supplier_reports:
        supabase_client.full_report_set(report.id, report.model_dump())
    watchlist_reports = _run_watchlist_reports()
    _cached_reports = supplier_reports + watchlist_reports
    print(f"[API] Refresh complete. {len(_cached_reports)} suppliers loaded.")
    return _cached_reports


@app.post("/api/analyze", response_model=SupplierReport)
async def analyze_company(req: AnalyzeRequest):
    """
    Run the full pipeline on an arbitrary company by name.
    Returns a SupplierReport but does NOT persist anything — purely on-demand.
    """
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="Company name is required.")

    temp_id = f"adhoc-{uuid.uuid4().hex[:8]}"
    print(f"[API] Ad-hoc analysis: '{req.name}' (id={temp_id})")

    try:
        report = run_single_supplier(
            supplier_id=temp_id,
            supplier_name=req.name.strip(),
            country=req.country,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")

    return report


@app.post("/api/watchlist", response_model=SupplierReport)
async def add_to_watchlist(req: WatchlistRequest):
    """
    Persist a company to the watchlist and run the pipeline for it immediately.
    The resulting report is added to the in-memory cache.
    """
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="Company name is required.")

    company_id = save_to_watchlist(
        name=req.name.strip(),
        country=req.country,
        country_name=req.country_name,
    )
    print(f"[API] Added to watchlist: '{req.name}' -> {company_id}")

    try:
        report = run_single_supplier(
            supplier_id=company_id,
            supplier_name=req.name.strip(),
            country=req.country,
            country_name=req.country_name,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")

    global _cached_reports
    _cached_reports = [r for r in _cached_reports if r.id != company_id] + [report]

    return report


@app.get("/api/signals")
async def get_all_signals():
    """Get all signals across all suppliers (for the Signals feed page)."""
    all_signals = []
    for report in _cached_reports:
        all_signals.extend([s.model_dump() for s in report.signals])
    all_signals.sort(key=lambda s: s.get("date", ""), reverse=True)
    return all_signals


@app.get("/api/changes")
async def get_all_changes():
    """Get all change events across all suppliers (for the Changes page)."""
    all_changes = []
    for report in _cached_reports:
        all_changes.extend([c.model_dump() for c in report.changes])
    all_changes.sort(key=lambda c: c.get("detectedAt", ""), reverse=True)
    return all_changes


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "suppliers_loaded": len(_cached_reports),
        "has_openrouter_key": bool(os.getenv("OPENROUTER_API_KEY")),
    }


# ─────────────────────────────────────────────────────────────────────────────
# AI Assistant endpoints
# ─────────────────────────────────────────────────────────────────────────────

class AssistantMessage(BaseModel):
    role: str        # 'user' | 'assistant'
    content: str


class AssistantRequest(BaseModel):
    messages: list[AssistantMessage]
    session_id: str = ""


@app.post("/api/assistant/chat")
async def assistant_chat(req: AssistantRequest):
    """
    SSE streaming endpoint for the AI assistant.

    Send a conversation history and receive a stream of Server-Sent Events:
      data: {"type": "thinking", "tool": "...", "message": "..."}
      data: {"type": "token",    "text": "..."}
      data: {"type": "done",     "fullText": "..."}
      data: {"type": "error",    "message": "..."}
    """
    import json as _json

    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    def new_report_callback(report: SupplierReport):
        global _cached_reports
        _cached_reports = [r for r in _cached_reports if r.id != report.id] + [report]

    async def event_stream():
        try:
            async for event in run_assistant_stream(
                messages=messages,
                cached_reports=_cached_reports,
                session_id=req.session_id,
                new_report_callback=new_report_callback,
            ):
                yield f"data: {_json.dumps(event)}\n\n"
        except Exception as exc:
            err = {"type": "error", "message": str(exc)}
            yield f"data: {_json.dumps(err)}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/assistant/history/{session_id}")
async def get_assistant_history(session_id: str):
    """Load previous conversation messages from Supabase for a given session."""
    messages = load_conversation(session_id)
    return {"session_id": session_id, "messages": messages}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)
