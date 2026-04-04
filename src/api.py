"""
FastAPI server — serves SupplierReport data to the React frontend.
"""
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from src.pipeline import run_pipeline
from src.domain.models import SupplierReport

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


@app.on_event("startup")
async def startup():
    """Run the pipeline once on startup to populate the cache."""
    global _cached_reports
    gnews_key = os.getenv("GNEWS_API_KEY")
    td_key = os.getenv("TWELVEDATA_API_KEY")

    print("[API] Running initial pipeline...")
    try:
        _cached_reports = run_pipeline(gnews_api_key=gnews_key, twelvedata_api_key=td_key)
        print(f"[API] Pipeline complete. {len(_cached_reports)} suppliers loaded.")
    except Exception as e:
        print(f"[API] Pipeline error: {e}")
        _cached_reports = []


@app.get("/api/suppliers", response_model=list[SupplierReport])
async def get_suppliers():
    """Get all supplier reports."""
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
    _cached_reports = run_pipeline(gnews_api_key=gnews_key, twelvedata_api_key=td_key)
    print(f"[API] Refresh complete. {len(_cached_reports)} suppliers loaded.")
    return _cached_reports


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
