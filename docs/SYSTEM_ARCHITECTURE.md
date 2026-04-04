# NormalizeFS — System Architecture

## What This System Does

NormalizeFS is a **supplier risk intelligence platform** built for P&G procurement managers. Every morning, a manager opens the dashboard and sees which of P&G's 91 suppliers have new risk signals — financial distress, sanctions matches, cyber incidents, reputational crises — with clickable sources, confidence scores, and plain-English explanations of why each signal matters.

---

## Data Flow (End-to-End)

```
  External APIs                    Backend (Python)                    Frontend (React)
  ─────────────                    ────────────────                    ────────────────
                                   
  GNews API ─────┐                 src/pipeline.py                     
  (news articles) │                ┌──────────────────┐               
                  │   fetch        │                  │               
  TwelveData ────┤──────────────→ │  Pipeline Loop   │  JSON over    frontend/src/data/api.ts
  (stock data)    │                │  (91 suppliers)  │──HTTP────────→ fetchSuppliers()
                  │                │                  │               │
  CRED-1 CSV ────┤  local read    │  For each:       │               ▼
  (source trust)  │──────────────→ │  1. Fetch news   │  GET /api/    React Pages:
                  │                │  2. Classify      │  suppliers    - Dashboard (KPIs)
  OpenSanctions ──┤  local read    │  3. Sanctions     │               - Suppliers (directory)
  (sanctions list)│──────────────→ │  4. Financials    │               - SupplierDetail (drilldown)
                  │                │  5. Aggregate      │               - Signals (feed)
  Supplier Excel ─┘  local read    │  6. Detect changes│               - Changes (timeline)
                  ──────────────→ │  7. Save snapshot  │               - RiskRadar (heatmap)
                                   └──────┬───────────┘               - Assistant (chatbot)
                                          │                           
                                   src/api.py (FastAPI :8000)         
                                   ┌──────────────────┐               
                                   │ In-memory cache   │               
                                   │ of SupplierReport │               
                                   │ objects           │               
                                   └──────────────────┘               
```

---

## Backend Modules

### `src/data/loader.py`
Reads `Supplier Dataset/Sample supplier list.xlsx` → returns `list[dict]` with fields: `supplier_name`, `parent_name`, `country` (ISO-2), `country_name`, `city`, `street`. Also maps ISO-2 → ISO-3 for map visualizations.

### `src/connectors/gnews.py`
Calls the GNews API (`https://gnews.io/api/v4/search`) to fetch up to 10 English news articles per supplier. Each article is enriched with a **CRED-1 credibility score** looked up from the publisher's domain. Returns structured dicts with: title, description, content, url, publishedAt, sourceName, sourceCredibility.

### `src/connectors/twelvedata.py`
Calls TwelveData API for balance sheet and income statement data. Computes Altman Z-Score inputs (working capital, retained earnings, EBIT, market cap, revenue, total assets, total liabilities). Only works for suppliers with known stock tickers (~10 out of 91).

### `src/data/credibility.py`
Loads `cred1_current.csv` (2,674 domains rated for trustworthiness). Also has a curated whitelist of major publishers (Reuters=0.95, Bloomberg=0.92, BBC=0.92, SEC.gov=0.98). Lookup order: CSV → whitelist → default 0.5. Used to weight signal confidence.

### `src/data/sanctions.py`
Loads `targets.simple.csv` (76,339 entities from OpenSanctions). Filters to organizations only. Case-insensitive substring matching on name and aliases. Returns up to 10 matches per supplier. Matches boost the Compliance dimension by +0.3 each.

### `src/intelligence/signal_classifier.py`
Converts raw GNews articles into structured `Signal` objects. Uses keyword matching across 6 category dictionaries (financial, operational, reputational, compliance, geopolitical, cyber) and 3 severity levels (critical, high, medium). Also classifies:
- **Source type**: news_wire, official_filing, blog, social_media, industry_report
- **Epistemic status**: fact (confirmed/reported), opinion (analysts say/speculation), inference (default)
- **Why it matters**: Pre-written explanations per category×severity combination

Returns `None` for articles that don't match any risk category (noise filtering).

### `src/intelligence/risk_aggregator.py`
Combines all signals, sanctions data, and financial data into a `RiskProfile` with 6 dimensions:

| Dimension | Weight | Primary Data Sources |
|:---|:---:|:---|
| Financial | 25% | Altman Z-Score (60%) + news signals (40%). Falls back to news-only if no ticker. |
| Operational | 20% | News signals weighted by severity |
| Reputational | 15% | News signals weighted by severity |
| Compliance | 20% | News signals + OpenSanctions boost (+0.3 per match) |
| Geopolitical | 10% | max(country baseline, news signals). Country baselines: DE=0.10, CN=0.45, etc. |
| Cyber | 10% | News signals only (weakest dimension) |

Each dimension produces: `score` (0-1), `confidence` (0-1, weighted by CRED-1), `trend` (improving/stable/worsening from >10% delta), `topFactors` (top 3 signal titles).

Overall score = weighted sum of 6 dimensions. Label: <0.4=low, <0.6=medium, <0.8=high, ≥0.8=critical.

### `src/intelligence/change_detector.py`
Loads the previous run's snapshot from `src/data/snapshots/{supplier_id}.json`. Compares each of the 6 dimension scores. If delta > 10%, generates a `ChangeEvent` with type (new/changed/resolved), before/after values, and a plain-English explanation. First run marks all non-trivial scores (>0.3) as "new" findings.

### `src/intelligence/financial_risk.py`
Implements the Altman Z-Score formula: `Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5`. Z > 3.0 = safe, Z < 1.8 = distress zone. Used by the risk aggregator for the Financial dimension.

### `src/pipeline.py`
Orchestrates the full pipeline. For each of 91 suppliers:
1. Check GNews disk cache (24h TTL) → fetch if missing → cache to disk
2. Classify each article → `Signal[]` (drops noise)
3. Check OpenSanctions → `sanctions_hits[]`
4. Fetch TwelveData (if ticker mapped) → `altman_z` float
5. Load previous snapshot → `prev_profile`
6. Aggregate → `RiskProfile`
7. Detect changes → `ChangeEvent[]`
8. Save new snapshot
9. Assemble `SupplierReport`

Rate limiting: 1-second delay between GNews calls, stops at 95/100 daily quota. Disk cache prevents burning quota on restarts.

### `src/api.py`
FastAPI server on port 8000. Runs the pipeline once on startup, caches results in memory. Endpoints:
- `GET /api/suppliers` — all 91 reports
- `GET /api/suppliers/{id}` — single report
- `POST /api/suppliers/refresh` — re-run full pipeline
- `GET /api/signals` — all signals across all suppliers (date-sorted)
- `GET /api/changes` — all change events (date-sorted)
- `GET /api/health` — status + key availability

CORS configured for localhost:3000, :3001, and wildcard.

---

## Frontend Architecture

### Data Layer (`frontend/src/data/api.ts`)
Single API client that fetches from `http://localhost:8000`. 1-minute client-side cache. Functions: `fetchSuppliers()`, `fetchSupplierById(id)`, `fetchAllSignals()`, `fetchAllChanges()`, `refreshPipeline()`.

### TypeScript Types (`frontend/src/types/index.ts`)
Exact mirror of backend Pydantic models: `Supplier`, `RiskProfile`, `RiskDimension`, `Signal`, `ChangeEvent`.

### Pages
- **Dashboard** — KPI cards (total suppliers, critical/high counts, overall risk distribution), alert feed, risk distribution chart, supplier mini-cards
- **Suppliers** — Filterable directory of all 91 suppliers with risk badges, search, sort
- **SupplierDetail** — Full drilldown: risk radar chart, 6 dimension cards, signal timeline, change log
- **Signals** — Chronological feed of all signals with category/severity/epistemic filters
- **Changes** — Timeline of all change events across suppliers
- **RiskRadar** — Heatmap/overview across all risk dimensions
- **Assistant** — AI chatbot for natural language queries about supplier risk

---

## Domain Models (the JSON contract)

```typescript
// This is what flows from backend → frontend
interface Supplier {
  id: string;                    // "sup-1" through "sup-91"
  name: string;                  // "MICROSOFT CORP"
  parentName: string;            // "Microsoft Corporation"
  country: string;               // "US"
  countryName: string;           // "United States"
  city: string;                  // "Redmond"
  street: string;                // "1 Microsoft Way"
  riskProfile: RiskProfile;      // 6 dimensions + overall
  signals: Signal[];             // classified news articles
  changes: ChangeEvent[];        // delta from last snapshot
}

interface RiskProfile {
  overall: number;               // 0.0 - 1.0
  overallLabel: "low" | "medium" | "high" | "critical";
  financial: RiskDimension;
  operational: RiskDimension;
  reputational: RiskDimension;
  compliance: RiskDimension;
  geopolitical: RiskDimension;
  cyber: RiskDimension;
}

interface RiskDimension {
  score: number;                 // 0.0 - 1.0 (higher = worse)
  confidence: number;            // 0.0 - 1.0 (data quality)
  trend: "improving" | "stable" | "worsening";
  topFactors: string[];          // plain-English explanations
}

interface Signal {
  id: string;                    // "sig-a1b2c3d4e5f6"
  supplierId: string;            // "sup-9"
  title: string;                 // article headline
  summary: string;               // 1-2 sentence explanation
  source: string;                // "Reuters"
  sourceType: "official_filing" | "news_wire" | "industry_report" | "blog" | "social_media";
  url: string;                   // clickable link to original article
  sourceCredibility: number;     // CRED-1 score 0-1
  date: string;                  // "2026-04-03T14:30:00Z"
  relevanceScore: number;        // 0-1 signal strength
  category: "financial" | "operational" | "reputational" | "compliance" | "geopolitical" | "cyber";
  severity: "low" | "medium" | "high" | "critical";
  epistemic: "fact" | "opinion" | "inference";
  epistemicConfidence: number;   // 0-1
  whyItMatters: string;          // "Severe financial distress — evaluate alternatives immediately."
}

interface ChangeEvent {
  id: string;                    // "chg-a1b2c3d4e5f6"
  supplierId: string;
  type: "new" | "changed" | "resolved";
  dimension: string;             // "Financial", "Cyber", etc.
  before: string | null;         // null if type="new"
  after: string;                 // "Financial score: 72% (high)"
  detectedAt: string;            // ISO timestamp
  explanation: string;           // "Financial risk increased from 30% to 72%..."
  severity: "low" | "medium" | "high" | "critical";
}
```

---

## How to Run

```bash
# Backend
cd NormalizeFS
cp .env.example .env        # Add your GNEWS_API_KEY and TWELVEDATA_API_KEY
python -m src.api            # Starts FastAPI on :8000, runs pipeline on startup

# Frontend
cd frontend
npm install
npm run dev                  # Starts React on :3001
```

Open `http://localhost:3001` — the dashboard will pull real data from the backend.
