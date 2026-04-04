"""
FastAPI server — serves SupplierReport data to the React frontend.
"""
import os
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from src.pipeline import run_pipeline, run_single_supplier
from src.domain.models import SupplierReport
from src.data.watchlist import load_watchlist, save_to_watchlist

load_dotenv()

app = FastAPI(
    title="NormalizeFS Supplier Risk API",
    description="Backend API for the P&G Procurement Dashboard",
    version="1.0.0",
)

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


class AnalyzeRequest(BaseModel):
    name: str
    country: str = ""


class WatchlistRequest(BaseModel):
    name: str
    country: str = ""
    country_name: str = ""


def _run_watchlist_reports(
    gnews_key: str | None, td_key: str | None
) -> list[SupplierReport]:
    """Run the pipeline for every company in the watchlist and return reports."""
    reports = []
    for entry in load_watchlist():
        try:
            report = run_single_supplier(
                supplier_id=entry["id"],
                supplier_name=entry["name"],
                country=entry.get("country", ""),
                country_name=entry.get("country_name", ""),
                gnews_api_key=gnews_key,
                twelvedata_api_key=td_key,
            )
            reports.append(report)
        except Exception as e:
            print(f"[API] Watchlist pipeline error for {entry['name']}: {e}")
    return reports


@app.on_event("startup")
async def startup():
    """Run the pipeline once on startup to populate the cache."""
    global _cached_reports
    gnews_key = os.getenv("GNEWS_API_KEY")
    td_key = os.getenv("TWELVEDATA_API_KEY")

    print("[API] Running initial pipeline...")
    try:
        supplier_reports = run_pipeline(gnews_api_key=gnews_key, twelvedata_api_key=td_key)
        watchlist_reports = _run_watchlist_reports(gnews_key, td_key)
        _cached_reports = supplier_reports + watchlist_reports
        print(f"[API] Pipeline complete. {len(_cached_reports)} suppliers loaded ({len(watchlist_reports)} from watchlist).")
    except Exception as e:
        print(f"[API] Pipeline error: {e}")
        _cached_reports = []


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


@app.post("/api/suppliers/refresh", response_model=list[SupplierReport])
async def refresh_suppliers():
    """Re-run the full pipeline and refresh all cached data."""
    global _cached_reports
    gnews_key = os.getenv("GNEWS_API_KEY")
    td_key = os.getenv("TWELVEDATA_API_KEY")

    print("[API] Refreshing pipeline...")
    supplier_reports = run_pipeline(gnews_api_key=gnews_key, twelvedata_api_key=td_key)
    watchlist_reports = _run_watchlist_reports(gnews_key, td_key)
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

    gnews_key = os.getenv("GNEWS_API_KEY")
    td_key = os.getenv("TWELVEDATA_API_KEY")

    # Use a stable but temporary ID (not saved to watchlist or snapshots)
    temp_id = f"adhoc-{uuid.uuid4().hex[:8]}"
    print(f"[API] Ad-hoc analysis: '{req.name}' (id={temp_id})")

    try:
        report = run_single_supplier(
            supplier_id=temp_id,
            supplier_name=req.name.strip(),
            country=req.country,
            gnews_api_key=gnews_key,
            twelvedata_api_key=td_key,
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

    gnews_key = os.getenv("GNEWS_API_KEY")
    td_key = os.getenv("TWELVEDATA_API_KEY")

    # Persist and get the stable ID (handles duplicates gracefully)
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
            gnews_api_key=gnews_key,
            twelvedata_api_key=td_key,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")

    # Merge into cache — replace if already present, otherwise append
    global _cached_reports
    _cached_reports = [r for r in _cached_reports if r.id != company_id] + [report]

    return report


@app.get("/api/signals")
async def get_all_signals():
    """Get all signals across all suppliers (for the Signals feed page)."""
    all_signals = []
    for report in _cached_reports:
        all_signals.extend([s.model_dump() for s in report.signals])
    # Sort by date descending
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
        "has_gnews_key": bool(os.getenv("GNEWS_API_KEY")),
        "has_twelvedata_key": bool(os.getenv("TWELVEDATA_API_KEY")),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)
