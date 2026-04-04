# Pipeline 1: Raw Data → Risk Dimensions Implementation Plan

## Executive Summary

Pipeline 1 transforms raw API data (GNews, TwelveData, CRED-1, OpenSanctions) into the 6 risk dimensions the React frontend expects: **Financial, Operational, Reputational, Compliance, Geopolitical, Cyber**. This plan addresses what already works, what's missing, and what to build next — including supplier categorization, per-category data strategies, CityFalcon integration, and frontend wiring.

---

## 1. Current System Architecture (What Already Works)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                                │
│  GNews API ──→ src/connectors/gnews.py (CRED-1 enriched)          │
│  TwelveData ──→ src/connectors/twelvedata.py (Altman Z inputs)    │
│  CRED-1 CSV ──→ src/data/credibility.py (2674 domains)            │
│  OpenSanctions CSV ──→ src/data/sanctions.py (76,339 entities)    │
│  Supplier Excel ──→ src/data/loader.py (91 suppliers)             │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    PIPELINE (src/pipeline.py)                       │
│  For each of 91 suppliers:                                         │
│   1. GNews fetch (cached 24h, 1 call/supplier, 95/100 daily max)  │
│   2. Signal classification (keyword-based → Signal objects)        │
│   3. OpenSanctions check (fuzzy name match)                        │
│   4. TwelveData Altman Z (only 10 mapped tickers)                 │
│   5. Risk aggregation → RiskProfile (6 dimensions)                │
│   6. Change detection (>10% delta → ChangeEvent objects)           │
│   7. Snapshot save for next comparison                             │
│   └──→ SupplierReport (Pydantic model)                            │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   API LAYER (src/api.py)                            │
│  FastAPI on :8000                                                  │
│  GET  /api/suppliers         → list[SupplierReport] JSON           │
│  GET  /api/suppliers/{id}    → single SupplierReport               │
│  POST /api/suppliers/refresh → re-run pipeline                     │
│  GET  /api/signals           → all signals (date-sorted)           │
│  GET  /api/changes           → all change events                   │
│  GET  /api/health            → status check                        │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    REACT FRONTEND                                   │
│  frontend/src/data/api.ts → fetches from localhost:8000            │
│  Types: Supplier, RiskProfile, RiskDimension, Signal, ChangeEvent  │
│  Pages: Dashboard, Suppliers, SupplierDetail, RiskRadar, Signals,  │
│         Changes, Assistant                                         │
└─────────────────────────────────────────────────────────────────────┘
```

### What's Working End-to-End
- ✅ **Domain models** perfectly match frontend TypeScript types (Pydantic ↔ TS interfaces)
- ✅ **GNews connector** fetches + enriches with CRED-1 credibility scores
- ✅ **Signal classifier** converts articles → structured Signal objects (keyword-based)
- ✅ **Risk aggregator** produces all 6 dimensions with scores, confidence, trends, topFactors
- ✅ **Change detector** diffs snapshots and generates ChangeEvent objects
- ✅ **OpenSanctions** fuzzy matching → boosts Compliance dimension
- ✅ **Altman Z-Score** → feeds Financial dimension (for 10 tickers only)
- ✅ **FastAPI** serves all endpoints the frontend needs
- ✅ **Frontend API client** (`api.ts`) fetches from backend with 1-min cache
- ✅ **Disk caching** for GNews (24h TTL) to preserve API quota across restarts

### Data Contract (verified match)
The backend `SupplierReport` Pydantic model serializes to JSON that **exactly** matches the frontend's TypeScript `Supplier` interface. No adapter layer needed.

---

## 2. Supplier Categorization

### Why Categorize?
The ML training doc (`docs/Analiza Predictivă a Riscurilor în Lanțu.md`) emphasizes that risk indicators vary dramatically by supplier type. A raw materials supplier's risk signals (deforestation alerts, WRO orders) are completely different from an IT outsourcing supplier's (data breaches, client concentration).

### Proposed Categories (from analyzing all 91 suppliers)

| Category | Count | Examples | Primary Risk Signals |
|:---|:---:|:---|:---|
| **Security Services** | ~20 | Securitas (12 entities), Pinkerton, Fiducial, Funkwerk | Operational (staffing), Compliance (licensing), Reputational |
| **IT / Software / Outsourcing** | ~18 | Infosys (5), Accenture (6), Microsoft (3), Dell, Palantir, Cloudinary, Crazy Egg | Cyber (breaches), Financial (stock), Operational (SLA), Client concentration |
| **Staffing / HR Services** | ~10 | Adecco (8), XLC Personnel | Operational (labor supply), Compliance (employment law), Financial |
| **Professional Services** | ~8 | Ernst & Young (3), BDO India, Ryan LLC, EcoVadis, Mancera | Compliance (audit independence), Reputational, Financial |
| **Industrial / Engineering** | ~12 | Boeing MH, Corrosion Probe, Xylem, HPV Eng, Betonconsult, Daneker | Operational (production), Financial (contracts), Geopolitical (supply chain) |
| **Lab / Scientific Equipment** | ~5 | Fisher Scientific, Agilent, Carl Zeiss, Keyence, Medi Kauf | Operational (supply), Compliance (medical/lab regs), Financial |
| **Facility / Building Services** | ~6 | VINCI (3 entities), RS Components (2), Techtim Electric | Operational (project delivery), Compliance (safety), Financial |
| **Advertising / Media / Digital** | ~4 | Publicis, Spotify, Talent Garden, LinkedIn | Reputational (brand safety), Financial, Cyber (data) |
| **Energy / Utilities** | ~2 | Naturgy (gas distribution), Telefonica | Geopolitical, Compliance (energy regulation), Operational |
| **Other / Specialized** | ~6 | Edenred (3, employee benefits), Six Seconds (training), Euroeco, Bergami, IMARK | Varies by sub-type |

### Implementation: `src/data/supplier_categories.py`

```python
# Static mapping: parent_name → category
# This is a lookup table, not ML — it's hand-coded based on business knowledge.
SUPPLIER_CATEGORIES = {
    "Securitas AB": "security_services",
    "SECURITAS FRANCE SARL": "security_services",
    "SECURITAS GmbH B+L": "security_services",
    "FIDUCIAL": "security_services",
    "Hörmann Holding GmbH & Co. KG": "security_services",
    
    "INFOSYS LIMITED": "it_software",
    "ACCENTURE PUBLIC LIMITED COMPANY": "it_software",
    "Microsoft Corporation": "it_software",
    "Dell Technologies Inc.": "it_software",
    "Palantir Technologies Inc.": "it_software",
    "CLOUDINARY LTD": "it_software",
    "CRAZY EGG INC.": "it_software",
    "CLOUDFIDE SP Z O O": "it_software",
    "COSTRATEGIX LTD": "it_software",
    "SONATA SOFTWARE LIMITED": "it_software",
    "CYBER HUNTERS LTD": "it_software",
    "ANEXIA s.r.o.": "it_software",
    
    "Adecco Group AG": "staffing_hr",
    "XLC SERVICES OF CINCINNATI, OHIO, INC.": "staffing_hr",
    
    "Ernst & Young LLP": "professional_services",
    "BDO INDIA LLP": "professional_services",
    "Ryan, LLC": "professional_services",
    "ECOVADIS": "professional_services",
    
    "The Boeing Company": "industrial_engineering",
    "Corrosion Probe, Inc.": "industrial_engineering",
    "Xylem Inc.": "industrial_engineering",
    "HPV Engineering,s.r.o.": "industrial_engineering",
    "BETONCONSULT, s.r.o.": "industrial_engineering",
    "DANEKER, spol. s r.o.": "industrial_engineering",
    "GEMA SP Z O O": "industrial_engineering",
    "L D E SP Z O O": "industrial_engineering",
    "IMARK SISTEM SRL": "industrial_engineering",
    
    "Thermo Fisher Scientific Inc.": "lab_scientific",
    "AGILENT TECHNOLOGIES, INC.": "lab_scientific",
    "Carl-Zeiss-Stiftung": "lab_scientific",
    "KEYENCE CORPORATION": "lab_scientific",
    "Medi Kauf Braun GmbH & Co.KG": "lab_scientific",
    "BRADY CORPORATION": "lab_scientific",
    
    "VINCI": "facility_building",
    "RS GROUP PLC": "facility_building",
    "TECHTIM ELECTRIC SRL": "facility_building",
    
    "PUBLICIS GROUPE MEDIA BUCHAREST S.A.": "advertising_media",
    "SPOTIFY TECHNOLOGY S.A.": "advertising_media",
    "TALENT GARDEN SPA": "advertising_media",
    
    "NATURGY ENERGY GROUP SA.": "energy_utilities",
    "TELEFONICA, SA": "energy_utilities",
    
    "EDENRED": "employee_benefits",
    "EDENRED (UK GROUP) LIMITED": "employee_benefits",
    "BERGAMI SRL": "packaging",
    "EURO.ECO. SRL": "environmental_services",
    "Six Seconds": "training_consulting",
    "F.M INSTRUMENTATION": "instrumentation",
    "HLV LIMITED": "other",
}
```

### Per-Category Data Strategy

| Category | GNews Query Strategy | TwelveData | Extra Signals |
|:---|:---|:---|:---|
| **security_services** | `"supplier" AND (strike OR breach OR licensing OR incident)` | No (private) | Compliance (labor law violations) |
| **it_software** | `"supplier" AND (breach OR outage OR layoff OR acquisition)` | Yes (MSFT, DELL, INFY, PLTR, ACN) | Cyber (CVEs, breaches), client concentration |
| **staffing_hr** | `"supplier" AND (labor OR regulation OR strike OR lawsuit)` | No (private) | Compliance (employment law) |
| **professional_services** | `"supplier" AND (investigation OR fraud OR audit OR fine)` | No (private) | Compliance (regulatory), Reputational |
| **industrial_engineering** | `"supplier" AND (recall OR shutdown OR delay OR safety)` | BA ticker | Operational (production), safety incidents |
| **lab_scientific** | `"supplier" AND (recall OR contamination OR FDA OR shortage)` | No (private) | Compliance (FDA/medical regs) |
| **facility_building** | `"supplier" AND (delay OR safety OR accident OR contract)` | No (private) | Operational (project risk) |
| **advertising_media** | `"supplier" AND (controversy OR boycott OR data OR privacy)` | SPOT ticker | Reputational (brand safety) |
| **energy_utilities** | `"supplier" AND (sanctions OR spill OR regulation OR tariff)` | No | Geopolitical, Compliance (energy regs) |

---

## 3. Gap Analysis — What's Missing

### 3A. Gaps in Data Coverage

| Risk Dimension | Current Data Source | Coverage | Gap |
|:---|:---|:---|:---|
| **Financial** | TwelveData Altman Z + GNews signals | 10/91 suppliers have tickers (11%) | **80 suppliers have no financial hard data** — only news sentiment |
| **Operational** | GNews keyword matching | Depends on news coverage | **No structured operational data** (no supply chain databases) |
| **Reputational** | GNews keyword matching | Depends on news coverage | Works well — news IS the reputational signal |
| **Compliance** | OpenSanctions + GNews | 76K entity database | Good coverage. Could add regulatory filings |
| **Geopolitical** | Country baseline + GNews | Static country scores | **Country scores are hardcoded** — could use real-time index |
| **Cyber** | GNews keyword matching only | Poor — cyber incidents rarely in GNews | **Major gap** — need dedicated cyber threat feeds |

### 3B. Gaps in Signal Quality

1. **Keyword classifier is brittle** — "Apple stock" would match "stock" → financial, even for an article about Apple's app store policies
2. **No entity disambiguation** — GNews results for "ADECCO FRANCE" may return articles about Adecco globally, not the French subsidiary specifically
3. **No duplicate detection** — Same news story from 3 sources = 3 signals with different IDs
4. **topFactors are just article titles** — not actually explanatory, just truncated headlines
5. **epistemicConfidence is coarse** — fact/opinion/inference based on a small keyword list

### 3C. Gaps in Pipeline Resilience

1. **GNews rate limit** — 100 calls/day is tight for 91 suppliers. Currently stops at 95.
2. **No retry logic** — If GNews or TwelveData returns a transient error, supplier gets zero data
3. **No background refresh** — Pipeline runs on startup only; `POST /refresh` re-runs everything synchronously
4. **No partial refresh** — Can't refresh just one supplier from the frontend

---

## 4. Implementation Plan — Ordered by Impact

### Phase 1: Quick Wins (can ship today)

#### Task 1.1: Add Supplier Categories
**File:** `src/data/supplier_categories.py` (NEW)
- Create the `SUPPLIER_CATEGORIES` dict mapping parent_name → category
- Add `get_category(parent_name: str) -> str` function
- Add `get_category_risk_keywords(category: str) -> list[str]` for per-category GNews queries

**File:** `src/pipeline.py` (MODIFY)
- Import `get_category` and pass category to the classifier and aggregator
- Use category-specific GNews query when fetching articles

#### Task 1.2: Improve Signal Classifier with Category Context
**File:** `src/intelligence/signal_classifier.py` (MODIFY)
- Accept `category` parameter in `classify()`
- Weight keyword matches differently per supplier category:
  - IT supplier + "breach" → higher severity than industrial supplier + "breach"
  - Industrial supplier + "recall" → higher severity than IT supplier + "recall"
- Improve `_generate_why_it_matters()` to reference the supplier category

#### Task 1.3: Wire Frontend ↔ Backend (verify it works)
**Steps:**
1. Start backend: `python -m src.api` (runs pipeline, serves on :8000)
2. Start frontend: `cd frontend && npm run dev` (runs on :3001)
3. Verify `frontend/src/data/api.ts` connects to `http://localhost:8000`
4. Test: all pages should show real supplier data with clickable article URLs and real timestamps

#### Task 1.4: Improve topFactors quality
**File:** `src/intelligence/risk_aggregator.py` (MODIFY)
- Instead of using truncated article titles as topFactors, use `whyItMatters` from the highest-severity signals
- For dimensions with no signals, provide category-aware defaults:
  - Financial + no data: "No public financial filings available for this private company"
  - Cyber + no signals: "No cyber incidents detected in recent news coverage"

### Phase 2: Fill Data Gaps (1-2 days)

#### Task 2.1: LLM-based Signal Classifier (replace keyword engine)
**File:** `src/intelligence/llm_classifier.py` (NEW)
- Use OpenRouter (Claude Sonnet) to classify signals instead of keyword matching
- System prompt from `docs/plans/ml_schema.md` (already written)
- Structured output: category, severity, epistemic, whyItMatters, relevanceScore
- **Rate-limit aware**: only call LLM for articles that the keyword classifier can't confidently categorize (hybrid approach)
- Fallback to keyword classifier if LLM is unavailable
- Temperature: 0.1 for categorical outputs

#### Task 2.2: CityFalcon Integration
**Investigation:** CityFalcon (cityfalcon.com) is a financial news aggregation API that:
- Provides pre-scored news sentiment (positive/negative/neutral)
- Has entity disambiguation (resolves "Apple" to AAPL, not the fruit)
- Offers real-time financial news with relevance scoring
- Has a free tier (100 API calls/day)

**File:** `src/connectors/cityfalcon.py` (NEW)
- `fetch_stories(entity_name: str, min_score: int = 50) -> list[dict]`
- Returns stories with CityFalcon's relevance score + sentiment
- Map CityFalcon sentiment → our severity levels
- Use CityFalcon **alongside** GNews (not replacing it):
  - GNews: broad coverage, 10 articles/supplier
  - CityFalcon: financial-focused, pre-scored sentiment

**API endpoint:** `GET https://api.cityfalcon.com/v0.2/stories`
**Key parameters:** `identifiers` (company name), `min_score`, `time_filter` (last 7 days)

#### Task 2.3: Improve Financial Dimension for Non-Ticker Suppliers
For the ~80 suppliers without stock tickers, financial risk currently defaults to 0.1 (low) plus whatever GNews picks up. Improvements:
- **Parent company fallback**: If `ADECCO FRANCE` has no ticker, use parent `Adecco Group AG` → ticker `ADCI` on SIX
- **Expanded ticker map**: Add more tickers:
  ```python
  "Securitas AB": "SECU-B.ST",  # Stockholm
  "VINCI": "DG.PA",             # Paris
  "Thermo Fisher Scientific Inc.": "TMO",
  "AGILENT TECHNOLOGIES, INC.": "A",
  "Ernst & Young LLP": None,    # Private — no ticker
  "Adecco Group AG": "ADEN.SW", # Swiss
  "RS GROUP PLC": "RS1.L",      # London
  ```
- **CityFalcon financial stories**: Use financial sentiment as a proxy for companies without balance sheet data

#### Task 2.4: Cyber Dimension Enhancement
Current gap: GNews rarely covers cyber incidents with enough detail.
- Add keyword expansion for cyber signals: "CVE", "zero-day", "patch", "exploit", "CISA advisory"
- For IT/software suppliers: query GNews specifically for `"supplier_name" AND (CVE OR breach OR vulnerability OR ransomware)`
- Future: integrate Have I Been Pwned API or CISA KEV catalog

### Phase 3: Advanced Features (stretch goals)

#### Task 3.1: Duplicate Signal Detection
- Before adding a signal, check if another signal with >80% title similarity already exists for the same supplier
- Use simple Jaccard similarity on tokenized titles (no ML needed)
- Keep the signal from the most credible source (highest CRED-1 score)

#### Task 3.2: Background Pipeline Refresh
**File:** `src/api.py` (MODIFY)
- Add `BackgroundTasks` to FastAPI for async pipeline refresh
- Add `GET /api/pipeline/status` endpoint for frontend to poll refresh progress
- Add `POST /api/suppliers/{id}/refresh` for single-supplier refresh (already exists as `run_single_supplier()`)

#### Task 3.3: ML Training Doc Feature Integration
From `docs/Analiza Predictivă a Riscurilor în Lanțu.md`:
- **Client concentration risk**: Flag if news mentions supplier relies on P&G for >40% revenue
- **Litigation index**: Count legal-related signals per supplier over time
- **Contract churn rate**: Track how frequently signals change from "resolved" back to "new"
- These are calculated features that improve over time as we accumulate more snapshots

#### Task 3.4: Real-time Geopolitical Index
Replace hardcoded `_COUNTRY_GEO_RISK` with a dynamic source:
- Option A: Use GNews to fetch country-level political news, score sentiment
- Option B: Use ACLED (Armed Conflict Location & Event Data) API for real conflict data
- Option C: Use EIU/World Bank governance indicators (updated quarterly)

---

## 5. How Each Risk Dimension Gets Filled

### Financial (weight: 25%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| TwelveData Altman Z-Score | 10 suppliers (public tickers) | Z < 1.8 → high risk, Z > 3 → low risk |
| GNews financial keywords | All 91 suppliers | "revenue", "bankruptcy", "debt", "earnings" signals |
| CityFalcon financial sentiment | All 91 (after Task 2.2) | Negative financial stories → higher score |
| **Confidence** | High if Altman Z available; Low if news-only | Altman Z = 0.85 confidence; news-only = 0.3-0.5 |

### Operational (weight: 20%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| GNews operational keywords | All 91 suppliers | "shutdown", "strike", "recall", "delay" signals |
| Category-specific queries | After Task 1.1 | Security: "incident"; Industrial: "production delay" |
| **Confidence** | Based on CRED-1 source credibility | Reuters story = high conf; blog post = low conf |

### Reputational (weight: 15%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| GNews reputational keywords | All 91 suppliers | "scandal", "boycott", "lawsuit", "controversy" |
| CityFalcon sentiment | After Task 2.2 | Strongly negative sentiment → reputation signal |
| **Confidence** | Based on CRED-1 + epistemic classification | Facts from news wires = high; opinions from blogs = low |

### Compliance (weight: 20%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| OpenSanctions matches | All 91 suppliers | Each match adds +0.3 to score (capped at 1.0) |
| GNews compliance keywords | All 91 suppliers | "sanction", "fine", "violation", "fraud" signals |
| **Confidence** | Very high (0.95) if sanctions match | Sanctions data is authoritative |

### Geopolitical (weight: 10%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| Country baseline risk | All 91 suppliers | DE=0.10, CN=0.45, MX=0.35, etc. |
| GNews geopolitical keywords | All 91 suppliers | "war", "tariff", "election", "instability" |
| **Confidence** | Moderate (0.5 baseline) | Country data is stable; news signals add precision |

### Cyber (weight: 10%)
| Data Source | Availability | How It Maps |
|:---|:---|:---|
| GNews cyber keywords | All 91 suppliers | "ransomware", "breach", "data leak", "CVE" |
| Category-boosted queries | IT suppliers only (Task 1.1) | IT/software suppliers get targeted cyber queries |
| **Confidence** | Low if news-only (0.3) | Cyber is our weakest dimension — need better sources |

---

## 6. Frontend Wiring Checklist

The React frontend is already built to consume the exact JSON shape the backend produces. Here's what to verify:

- [ ] `frontend/.env` or `.env.local` has `REACT_APP_API_URL=http://localhost:8000`
- [ ] Backend CORS allows frontend origin (already configured for :3000 and :3001)
- [ ] Signal cards render `url` as clickable links → **already in the Signal type** (`url?: string`)
- [ ] Signal dates use `date: string` in ISO format → **backend already outputs** `YYYY-MM-DDTHH:MM:SSZ`
- [ ] Source credibility badge shows CRED-1 score → `sourceCredibility?: number` is in the type
- [ ] Epistemic badge (fact/opinion/inference) renders → `epistemic` field exists
- [ ] RiskRadarChart reads all 6 dimensions → `riskProfile` has all 6 as `RiskDimension` objects
- [ ] ChangeLog shows change events with before/after → `changes: ChangeEvent[]` is populated
- [ ] Dashboard KPI cards pull from `riskProfile.overall` and `riskProfile.overallLabel`

**No schema changes needed** — the backend and frontend are already aligned.

---

## 7. Execution Order

```
TODAY (Phase 1 — ship working demo):
  ├── 1.1 Supplier categories mapping
  ├── 1.2 Category-aware signal classification
  ├── 1.3 Verify frontend ↔ backend wiring
  └── 1.4 Improve topFactors quality

NEXT (Phase 2 — fill data gaps):
  ├── 2.1 LLM classifier (OpenRouter Claude)
  ├── 2.2 CityFalcon integration
  ├── 2.3 Expanded ticker map for Financial dimension
  └── 2.4 Cyber dimension enhancement

STRETCH (Phase 3 — advanced):
  ├── 3.1 Duplicate signal detection
  ├── 3.2 Background pipeline refresh
  ├── 3.3 ML training doc features (concentration, litigation index)
  └── 3.4 Dynamic geopolitical index
```

---

## 8. Files to Create/Modify

| Action | File | Description |
|:---|:---|:---|
| **NEW** | `src/data/supplier_categories.py` | Category mapping + per-category keywords |
| **NEW** | `src/connectors/cityfalcon.py` | CityFalcon API connector (Phase 2) |
| **NEW** | `src/intelligence/llm_classifier.py` | LLM-based signal classifier (Phase 2) |
| **MODIFY** | `src/intelligence/signal_classifier.py` | Accept category param, adjust weights |
| **MODIFY** | `src/intelligence/risk_aggregator.py` | Better topFactors, category-aware defaults |
| **MODIFY** | `src/pipeline.py` | Add category lookup, pass to classifier/aggregator |
| **MODIFY** | `src/pipeline.py` | Expand `_TICKER_MAP` with more parent tickers |
| **MODIFY** | `.env.example` | Add `CITYFALCON_API_KEY`, `OPENROUTER_API_KEY` |
