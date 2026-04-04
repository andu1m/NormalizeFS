# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NormalizeFS is an AI-driven supplier risk intelligence platform for FMCG procurement teams. It automates supplier evaluation by gathering data from government registries, financial APIs, and news sources to calculate multi-dimensional risk scores and detect state changes over time.

## Architecture

Two main codebases:

- **Python backend** (`src/`): Clean architecture with four layers — connectors (external APIs), data (loading/scoring), domain (models), intelligence (AI/NLP analysis)
- **React frontend** (`frontend/`): React 19 + TypeScript dashboard, 7 route pages, and reusable component library. All data comes from the FastAPI backend via `frontend/src/data/api.ts`.

Key patterns:
- Domain models use Pydantic (`src/domain/models.py`)
- Risk scoring uses real data: Altman Z-Score (yfinance), Google News RSS + LLM classification (OpenRouter), OpenSanctions, CRED-1 source credibility, and country risk baselines
- Frontend consumes all data from `http://localhost:8000/api/` — no mock data
- Risk is multi-dimensional: financial, operational, reputational, compliance, geopolitical, cyber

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

All core interfaces are in `frontend/src/types/index.ts`: Supplier, RiskProfile, RiskDimension, Signal, ChangeEvent. The API client in `frontend/src/data/api.ts` handles all backend communication.

## Planning Documents

Implementation plans and domain context live in `docs/plans/` and `Supplier Dataset/` (including Procurement Business Context and country source packs).
