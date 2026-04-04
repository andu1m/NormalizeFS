# Backend Data Pipeline Integration

Build a production-ready Python backend that ingests real data from GNews, TwelveData, OpenSanctions, and CRED-1, then serves it to the React frontend via a FastAPI REST endpoint in the exact JSON schema the dashboard expects.

## What Already Exists

| Layer | File | Status |
|:---|:---|:---|
| Supplier loader | `src/data/loader.py` | ✅ Reads from Excel, returns `list[dict]` |
| TwelveData connector | `src/connectors/twelvedata.py` | ✅ Altman Z-Score inputs + batch quotes |
| GNews fetcher | `src/intelligence/gnews_fetcher.py` | ⚠️ Bare-bones — returns raw articles, no classification |
| Financial risk | `src/intelligence/financial_risk.py` | ✅ Altman Z-Score formula |
| Domain models | `src/domain/models.py` | ⚠️ Minimal dataclasses (Supplier, RiskScore) — missing 6-dimension risk, signals, changes |
| Risk profiles | `src/data/risk_profiles.py` | ⚠️ Hash-based mock — needs to be replaced with real data |
| CRED-1 CSV | `Supplier Dataset/cred1_current.csv` | ✅ On disk (cols: `domain`, `credibility_score`) |
| OpenSanctions CSV | `Supplier Dataset/targets.simple.csv` | ✅ On disk (cols: `name`, `countries`, `sanctions`, `dataset`) |

## Proposed Changes

### 1. Domain Models (`src/domain/models.py`)

#### [MODIFY] [models.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/domain/models.py)

Rewrite with Pydantic `BaseModel` classes matching the exact frontend JSON contract:
- `Signal` — all 13 fields (id, supplierId, title, summary, source, sourceType, date, relevanceScore, category, severity, epistemic, epistemicConfidence, whyItMatters)
- `RiskDimension` — score, confidence, trend, topFactors
- `RiskProfile` — overall, overallLabel, 6 × RiskDimension
- `ChangeEvent` — id, supplierId, type, dimension, before, after, detectedAt, explanation, severity
- `SupplierReport` — the full supplier payload with riskProfile, signals[], changes[]

---

### 2. CRED-1 Credibility Lookup (`src/data/credibility.py`)

#### [NEW] [credibility.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/data/credibility.py)

- Load `cred1_current.csv` into a `dict[str, float]` keyed by domain
- Expose `get_credibility(url: str) -> float` that extracts the domain from a URL and returns the CRED-1 `credibility_score` (default 0.5 if unknown)

---

### 3. OpenSanctions Lookup (`src/data/sanctions.py`)

#### [NEW] [sanctions.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/data/sanctions.py)

- Load `targets.simple.csv` into a pandas DataFrame at module init (one-time ~60MB load)
- Expose `check_sanctions(company_name: str) -> list[dict]` that does fuzzy substring matching on the `name` column and returns matching sanctions entries (name, countries, sanctions, dataset)

---

### 4. Enhanced GNews Connector (`src/connectors/gnews.py`)

#### [NEW] [gnews.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/connectors/gnews.py)

Replace the bare-bones fetcher with a richer connector:
- `fetch_articles(supplier_name: str, max_results: int = 10) -> list[dict]` — calls GNews API, enriches each article with its CRED-1 credibility score
- Maps GNews `source.url` to CRED-1 domain → attaches `sourceCredibility: float`
- Returns structured dicts ready for ML classification

---

### 5. Signal Classifier (`src/intelligence/signal_classifier.py`)

#### [NEW] [signal_classifier.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/intelligence/signal_classifier.py)

This is the core ML/LLM integration point:
- Takes a raw GNews article dict + supplier context
- Uses a rule-based classifier (keyword matching on title/description) to produce the Signal JSON fields: `category`, `severity`, `epistemic`, `relevanceScore`, `whyItMatters`, `sourceType`
- Falls back to sensible defaults if keywords aren't matched
- Can be swapped out later for an LLM call (OpenRouter/GPT) by changing just this one file

---

### 6. Risk Aggregator (`src/intelligence/risk_aggregator.py`)

#### [NEW] [risk_aggregator.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/intelligence/risk_aggregator.py)

Combines all data sources into the 6-dimension RiskProfile:
- **Financial**: TwelveData Altman Z-Score → normalized 0-1
- **Compliance**: OpenSanctions match count → normalized 0-1
- **Reputational / Operational / Geopolitical / Cyber**: Derived from GNews signal counts + severities per category
- Confidence is weighted by source credibility (CRED-1 scores)
- `aggregate(supplier, signals, sanctions_hits, financial_data) -> RiskProfile`

---

### 7. Change Detector (`src/intelligence/change_detector.py`)

#### [NEW] [change_detector.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/intelligence/change_detector.py)

- Loads previous state from `src/data/snapshots/{supplier_id}.json` (or creates empty baseline)
- Compares old RiskProfile vs. new RiskProfile
- Generates `ChangeEvent[]` for any dimension that shifted by >10%
- Saves the new state as the updated snapshot

---

### 8. Pipeline Orchestrator (`src/pipeline.py`)

#### [NEW] [pipeline.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/pipeline.py)

Single entry point that chains everything:
```
load_suppliers() 
  → for each supplier:
      → fetch GNews articles + enrich with CRED-1
      → classify each article → Signal[]
      → check OpenSanctions → sanctions_hits
      → fetch TwelveData (if ticker available) → financial_data
      → aggregate into RiskProfile
      → detect changes vs. last snapshot → ChangeEvent[]
      → assemble SupplierReport
  → return list[SupplierReport]
```

---

### 9. FastAPI Server (`src/api.py`)

#### [NEW] [api.py](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/src/api.py)

- `GET /api/suppliers` → returns the full `list[SupplierReport]` as JSON
- `GET /api/suppliers/{id}` → returns a single supplier
- `POST /api/suppliers/refresh` → re-runs the pipeline for all suppliers
- CORS enabled for `localhost:3001`
- Reads API keys from environment variables (`GNEWS_API_KEY`, `TWELVEDATA_API_KEY`)

---

### 10. Configuration & Dependencies

#### [MODIFY] [requirements.txt](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/requirements.txt)

Add: `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`

#### [NEW] [.env.example](file:///c:/Users/matei/Desktop/Hackitall/NormalizeFS/.env.example)

Template for API keys

---

## Open Questions

> [!IMPORTANT]
> **Ticker Mapping**: TwelveData requires stock ticker symbols (e.g. `AAPL`). The supplier Excel file has company names but no tickers. Options:
> 1. Manually map tickers for the ~15 demo suppliers
> 2. Skip TwelveData for suppliers without tickers and use a default "unknown" financial score
> 3. Use TwelveData's symbol search endpoint to auto-resolve
>
> Which approach do you prefer?

> [!IMPORTANT]  
> **LLM for Signal Classification**: The plan uses a rule-based keyword classifier as a first pass. Do you want me to also wire up an LLM call (e.g., OpenRouter) as an alternative classifier, or keep it rule-based for now and swap in later?

## Verification Plan

### Automated Tests
- `python -m pytest tests/` — unit tests for credibility lookup, sanctions matching, signal classification
- `python src/api.py` → hit `http://localhost:8000/api/suppliers` and verify JSON matches the frontend schema exactly

### Manual Verification
- Connect the React frontend to `localhost:8000` instead of mock data
- Verify supplier cards populate with real GNews articles and CRED-1 scores
