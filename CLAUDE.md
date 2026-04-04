# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NormalizeFS is an AI-driven supplier risk intelligence platform for FMCG procurement teams. It automates supplier evaluation by gathering data from government registries, financial APIs, and news sources to calculate multi-dimensional risk scores and detect state changes over time.

## Architecture

Two main codebases:

- **Python backend** (`src/`): Clean architecture with four layers — connectors (external APIs), data (loading/scoring), domain (models), intelligence (AI/NLP analysis)
- **React frontend** (`frontend/`): React 19 + TypeScript dashboard with mock data layer, 7 route pages, and reusable component library

Key patterns:
- Domain models use Python dataclasses (`src/domain/models.py`)
- Risk scoring is deterministic via MD5-seeded pseudo-random with country risk multipliers (`src/data/risk_profiles.py`)
- Frontend uses TypeScript interfaces first, mock data layer (`frontend/src/data/`) for development
- Risk is multi-dimensional: financial, operational, reputational, compliance, geopolitical, cyber

## Build & Run Commands

### Backend (Python)
```bash
pip install -r requirements.txt
pytest tests/ -v                    # run all tests
pytest tests/data/test_loader.py -v # run single test file
pytest tests/ -v -k "test_name"     # run single test by name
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

Country risk multipliers range from 0.10 (DE, FR, CH) to 0.45 (EG), defined in `src/data/risk_profiles.py`.

## External API Connectors

- `src/connectors/anaf.py` — Romanian ANAF VAT registry (company validation)
- `src/connectors/twelvedata.py` — Financial data for Altman Z-Score inputs
- `src/intelligence/gnews_fetcher.py` — GNews API for risk signal extraction
- Anthropic API for LLM summarization (in requirements, integration pending)

## Frontend Type System

All core interfaces are in `frontend/src/types/index.ts`: Supplier, RiskProfile, RiskDimension, Signal, ChangeEvent. The mock data layer in `frontend/src/data/` mirrors these types.

## Planning Documents

Implementation plans and domain context live in `docs/plans/` and `Supplier Dataset/` (including Procurement Business Context and country source packs).
