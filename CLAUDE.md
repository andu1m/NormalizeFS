# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NormalizeFS is an AI-driven supplier risk intelligence platform for FMCG procurement teams. It automates supplier evaluation by gathering data from government registries, financial APIs, and news sources to calculate multi-dimensional risk scores and detect state changes over time.

## Architecture

Two main codebases:

- **Python backend** (`src/`): Clean architecture with four layers — connectors (external APIs), data (loading/scoring), domain (models), intelligence (AI/NLP analysis)
- **React frontend** (`frontend/`): React 19 + TypeScript SPA with 7 route pages and a reusable component library

### Backend Layers (`src/`)

| Layer | Path | Purpose |
|---|---|---|
| Connectors | `src/connectors/` | External API clients (ANAF, TwelveData/yfinance, GNews, CityFalcon stub) |
| Data | `src/data/` | Excel loading, country risk multipliers, CRED-1 credibility, OpenSanctions lookup |
| Domain | `src/domain/models.py` | Pydantic dataclasses — the JSON contract shared with the frontend |
| Intelligence | `src/intelligence/` | Signal classification, Altman Z-Score, risk aggregation, change detection |

**Orchestrator:** `src/pipeline.py` runs the full per-supplier pipeline (GNews cache → classify → sanctions → financial → aggregate → diff → snapshot → report).

**API server:** `src/api.py` — FastAPI on port 8000. Runs the pipeline once on startup and caches results in memory. Routes: `GET /api/suppliers`, `GET /api/suppliers/{id}`, `POST /api/suppliers/refresh`, `GET /api/signals`, `GET /api/changes`, `GET /api/health`.

### Risk Scoring

Six orthogonal dimensions aggregated with fixed weights:
- Financial 25% = Altman Z-Score (60%) + news signals (40%), falls back to news-only
- Operational 20%, Reputational 15%, Compliance 20% (+ OpenSanctions boost +0.3 per hit)
- Geopolitical 10% = max(country baseline, news signals), Cyber 10%

Each dimension returns `{score, confidence, trend, topFactors}`. `risk_label()` in `models.py`: <0.4=low, <0.6=medium, <0.8=high, ≥0.8=critical.

Signal classification uses a two-stage pipeline:
1. **Rule-based** (`src/intelligence/signal_classifier.py`) — keyword matching across 6 categories × 3 severity tiers × 3 epistemic statuses
2. **LLM fallback** (`src/intelligence/llm_classifier.py`) — called when the rule classifier returns `None` or `relevanceScore < 0.6`. Uses Claude via OpenRouter (`OPENROUTER_API_KEY`, default model `anthropic/claude-3-haiku`). Falls back to a mock classifier if no key is set.

### Caching Strategy

- **GNews disk cache:** 24h TTL under `src/data/cache/`, prevents quota burn on restarts
- **FastAPI in-memory:** repopulated on startup or `POST /api/suppliers/refresh`
- **Frontend API client (`frontend/src/data/api.ts`):** 1-minute client-side cache, falls back to stale on network errors

### Change Detection

`src/intelligence/change_detector.py` loads per-supplier snapshots from `src/data/snapshots/{supplier_id}.json`. A delta >10% on any dimension emits a `ChangeEvent`. First run treats all scores >0.3 as "new" findings.

### Frontend Structure (`frontend/src/`)

- `types/index.ts` — TypeScript interfaces mirroring backend Pydantic models exactly (Supplier, RiskProfile, RiskDimension, Signal, ChangeEvent)
- `data/` — Mock data layer (offline dev) + `api.ts` API client
- `pages/` — 7 route pages: Dashboard (`/`), Suppliers (`/suppliers`), SupplierDetail (`/suppliers/:id`), Signals, Changes, RiskRadar, Assistant (UI shell, backend pending)
- `components/` — Organized by concern: `layout/`, `common/`, `dashboard/`, `suppliers/`, `supplier-detail/`, `signals/`, `changes/`, `theme/`
- `theme/ThemeContext.tsx` — Light/dark toggle via React Context, persisted to localStorage

State management is local hooks + Context API only (no Redux). CSS modules per component, no CSS-in-JS.

## Build & Run Commands

### Backend (Python)
```bash
pip install -r requirements.txt
cp .env.example .env          # add GNEWS_API_KEY, TWELVEDATA_API_KEY, OPENROUTER_API_KEY
uvicorn src.api:app --reload  # API server on localhost:8000
pytest tests/ -v              # run all tests
pytest tests/data/test_loader.py -v  # single test file
pytest tests/ -k "test_name" -v      # single test by name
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

Supplier dataset: `Supplier Dataset/Sample supplier list.xlsx` (91 suppliers, 18+ countries). `src/data/loader.py` normalizes columns and maps ISO-2 to ISO-3 country codes.

Supporting data files (not in git by default): `cred1_current.csv` (2,674 domains for CRED-1 scoring), `targets.simple.csv` (76,339 OpenSanctions entities).

Country risk multipliers: 0.10 (DE, FR, CH) to 0.45 (EG), defined in `src/data/risk_profiles.py`. Scoring is deterministic via MD5-seeded pseudo-random given the same inputs.

## Planning Documents

Implementation plans and domain context live in `docs/plans/` and `Supplier Dataset/` (including Procurement Business Context and country source packs).
