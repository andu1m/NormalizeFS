# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NormalizeFS is an AI-driven supplier risk intelligence platform for FMCG procurement teams. It automates supplier evaluation by gathering data from government registries, financial APIs, and news sources to calculate multi-dimensional risk scores and detect state changes over time.

## Architecture

Two main codebases:

- **Python backend** (`src/`): Clean architecture with four layers — connectors (external APIs), data (loading/scoring), domain (models), intelligence (AI/NLP analysis)
- **React frontend** (`frontend/`): React 19 + TypeScript dashboard, 8 route pages, and reusable component library. All data comes from the FastAPI backend via `frontend/src/data/api.ts`.

Key patterns:
- Domain models use Pydantic (`src/domain/models.py`)
- Risk scoring uses real data: Altman Z-Score (yfinance), Google News RSS + LLM classification (OpenRouter), OpenSanctions, CRED-1 source credibility, and country risk baselines
- Frontend consumes all data from `http://localhost:8000/api/` — no mock data
- Risk is multi-dimensional: financial, operational, reputational, compliance, geopolitical, cyber

### Pipeline Execution

`src/pipeline.py` orchestrates the full per-supplier flow. `run_pipeline()` processes all 91 Excel suppliers in parallel via `ThreadPoolExecutor`. A shared helper `_process_supplier()` handles a single supplier end-to-end (news fetch → classify → sanctions → financial → aggregate → snapshot → report).

`run_single_supplier()` reuses `_process_supplier()` for ad-hoc and watchlist companies, accepting arbitrary IDs (`adhoc-*`, `watched-*`).

Ticker resolution: known public companies are mapped in `_TICKER_MAP`; for unknown companies, `resolve_ticker()` in `twelvedata.py` auto-searches via `yfinance.Search()`.

### Ad-hoc Analysis & Watchlist

Users can analyze any company from the `/analyze` page. The flow:
1. `POST /api/analyze` — runs the pipeline on-demand with a temp `adhoc-{uuid}` ID, returns a `SupplierReport` without persisting
2. `POST /api/watchlist` — saves the company to `src/data/watchlist.json`, runs the pipeline, and adds the report to the in-memory cache
3. On startup/refresh, watchlist companies are processed alongside the 91 Excel suppliers

Watchlist store: `src/data/watchlist.py` manages a JSON array in `src/data/watchlist.json` with duplicate-safe inserts (case-insensitive name match). IDs use the `watched-N` scheme.

### API Endpoints

`src/api.py` — FastAPI on port 8000. Runs pipeline on startup, caches results in memory.

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/suppliers` | All reports (Excel + watchlist) |
| GET | `/api/suppliers/{id}` | Single report |
| POST | `/api/suppliers/refresh` | Re-run full pipeline |
| POST | `/api/analyze` | Ad-hoc analysis (body: `{name, country?}`) |
| POST | `/api/watchlist` | Persist + analyze (body: `{name, country?, country_name?}`) |
| GET | `/api/signals` | All signals (date-sorted) |
| GET | `/api/changes` | All change events (date-sorted) |
| GET | `/api/health` | Status check |

### Frontend Pages (8 routes)

Dashboard (`/`), Suppliers (`/suppliers`), SupplierDetail (`/suppliers/:id`), Analyze Company (`/analyze`), Risk Radar (`/risk-radar`), Signals (`/signals`), Changes (`/changes`), Assistant (`/assistant`)

Components organized by concern: `layout/`, `common/`, `dashboard/`, `suppliers/`, `supplier-detail/`, `signals/`, `changes/`, `theme/`. Watched suppliers show a "Watched" badge in the suppliers list (keyed on `id.startsWith('watched-')`).

## Build & Run Commands

### Backend (Python)
```bash
pip install -r requirements.txt
python -m src.api              # Starts FastAPI on :8000, runs pipeline on startup
pytest tests/ -v                # run all tests
pytest tests/data/test_loader.py -v # run single test file
```

### Frontend (React)
```bash
cd frontend
npm install
npm start          # dev server on localhost:3000
npm run build      # production build
npm test           # Jest test runner
```

## Data

Supplier dataset lives in `Supplier Dataset/Sample supplier list.xlsx` (91 suppliers, 18+ countries). The loader (`src/data/loader.py`) normalizes columns and maps ISO-2 to ISO-3 country codes.

Country risk baselines range from 0.10 (DE, FR, CH) to 0.45 (CN), defined in `src/data/risk_profiles.py`.

## External Data Sources

- `src/connectors/gnews.py` — Google News RSS scraper (100% free, no API key)
- `src/connectors/twelvedata.py` — Financial data via yfinance (100% free, no API key)
- `src/data/sanctions.py` — OpenSanctions CSV (local targets.simple.csv)
- `src/data/credibility.py` — CRED-1 source credibility scores (local cred1_current.csv)
- `src/intelligence/llm_classifier.py` — LLM classification via OpenRouter (requires OPENROUTER_API_KEY in .env)

## Risk Scoring

See `src/intelligence/risk_aggregator.py` for the full documented scoring methodology. Key formulas:
- **Score**: `min(1.0, Σ(severity_weight × sourceCredibility) / N × 0.85 + N × 0.03)`
- **Confidence**: `signal_volume_factor × 0.4 + source_quality × 0.6`
- **Overall**: weighted sum of 6 dimensions (weights are category-aware)
- **Overall Confidence**: same weighted sum applied to dimension confidences

## Frontend Type System

All core interfaces are in `frontend/src/types/index.ts`: Supplier, RiskProfile, RiskDimension, Signal, ChangeEvent. The API client in `frontend/src/data/api.ts` handles all backend communication including `analyzeCompany()` and `addToWatchlist()`.

## Planning Documents

Implementation plans and domain context live in `docs/plans/` and `Supplier Dataset/` (including Procurement Business Context and country source packs).
