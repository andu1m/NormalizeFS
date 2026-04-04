# NormalizeFS — Full System Documentation

> Last updated: 2026-04-05  
> Covers: backend pipeline, risk scoring, data sources, API, known flaws

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Data Sources](#2-data-sources)
3. [Pipeline — Step by Step](#3-pipeline--step-by-step)
4. [Signal Classification](#4-signal-classification)
5. [Risk Aggregation](#5-risk-aggregation)
6. [Change Detection](#6-change-detection)
7. [API Endpoints](#7-api-endpoints)
8. [Caching Strategy](#8-caching-strategy)
9. [Known Flaws & Prioritised Fix List](#9-known-flaws--prioritised-fix-list)

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI  :8000                           │
│  api.py — startup runs pipeline; endpoints serve cached results │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                    pipeline.py (ThreadPoolExecutor, 10 workers)
                            │
          ┌─────────────────┼──────────────────┐
          ▼                 ▼                  ▼
    gnews.py           twelvedata.py      sanctions.py
  (Google News       (yfinance Altman    (OpenSanctions
   RSS + CRED-1)       Z-Score)           CSV lookup)
          │                 │                  │
          └────────────┬────┘                  │
                       ▼                       │
             signal_classifier.py              │
             (keyword multi-category)          │
                       │                       │
             llm_classifier.py                 │
             (OpenRouter fallback)             │
                       │                       │
                       └───────────┬───────────┘
                                   ▼
                          risk_aggregator.py
                          (6-dimension scores,
                           overall = 0.75×weighted + 0.25×max)
                                   │
                          change_detector.py
                          (snapshot diff, ChangeEvents)
                                   │
                          SupplierReport → API cache
                                   │
                          React Frontend :3000
```

**Key design principles:**
- All scores are 0–1 floats; the frontend multiplies by 100 for display
- No mock data anywhere; if a data source is unavailable its contribution is 0.0
- Results are cached in memory (API) and on disk (GNews 24 h, LLM indefinitely, snapshots)
- The same pipeline runs on startup, on refresh, and on per-supplier ad-hoc calls

---

## 2. Data Sources

### 2.1 Google News RSS (`src/connectors/gnews.py`)

**What it does:** Fetches recent news articles about a supplier via the Google News RSS feed.

**Two query strategies per supplier** (merged and deduped by URL):
| Query | Max results | Purpose |
|---|---|---|
| `"<supplier name>" when:1y` | 15 | General coverage |
| `"<supplier name>" AND (lawsuit OR bankruptcy OR shortage OR strike OR breach)` | 10 | Risk-targeted |

**Article enrichment:** Each article gets a `sourceCredibility` score (0–1) from `credibility.py`.  
**Caching:** Results saved to `src/data/gnews_cache/<supplier_id>.json`; reused for 24 hours.

**Credibility lookup order** (`src/data/credibility.py`):
1. CRED-1 CSV (`Supplier Dataset/cred1_current.csv`) — primarily a blocklist of unreliable/fake domains
2. Curated trusted-source whitelist (Reuters=0.95, FT=0.93, Bloomberg=0.92, etc.)
3. Default: 0.5 (unknown domain)

---

### 2.2 Financial Data — Altman Z-Score (`src/connectors/twelvedata.py`)

**What it does:** Fetches balance sheet and income statement data via `yfinance` and computes the Altman Z-Score for public companies.

**Ticker resolution chain** (`src/pipeline.py` lines 142–144):
1. Hardcoded `_TICKER_MAP` (19 companies: Microsoft, Boeing, Dell, Infosys, etc.)
2. `resolve_ticker(supplier_name)` via `yfinance.Search` — returns first EQUITY match

**Altman Z-Score formula:**
```
x1 = (current_assets - current_liabilities) / total_assets     # Working capital ratio
x2 = retained_earnings / total_assets                           # Profitability
x3 = EBIT / total_assets                                        # Return on assets
x4 = market_cap / total_liabilities                             # Leverage
x5 = total_revenue / total_assets                               # Asset turnover

Z = 1.2×x1 + 1.4×x2 + 3.3×x3 + 0.6×x4 + 1.0×x5
```

**Z-Score → risk score mapping** (`src/intelligence/risk_aggregator.py`):
| Z range | Zone | Risk score |
|---|---|---|
| > 2.99 | Safe | 0.05 – 0.20 |
| 1.81 – 2.99 | Grey | 0.20 – 0.40 |
| 1.0 – 1.81 | Lower distress | 0.40 – 0.65 |
| < 1.0 | Deep distress | 0.65 – 0.90 |

---

### 2.3 OpenSanctions (`src/data/sanctions.py`)

**What it does:** Checks if a supplier name appears in the OpenSanctions database (loaded once from `Supplier Dataset/targets.simple.csv`).

**Matching logic:**
- Filters to `Organization`, `Company`, `LegalEntity` schema types (skips `Person`)
- Forward match: is `supplier_name` a substring of the sanction entry's name or aliases?
- Reverse match: is the sanction entry's name (> 5 chars) a substring of `supplier_name`?
- Capped at 10 results

**Score impact:** Each sanctions match adds `+0.25` to the compliance score (max 1.0). Compliance confidence is floored at 0.90 if any match exists.

---

### 2.4 Country Risk Baselines (`src/data/risk_profiles.py`)

Static hardcoded scores for 32 countries, used as a floor for the geopolitical dimension:

| Risk level | Countries | Score |
|---|---|---|
| Low | DE, FR, CH, CA | 0.10 – 0.12 |
| Moderate | US, GB, AU | 0.15 – 0.18 |
| Medium | IT, ES, PL, MX, BR | 0.20 – 0.35 |
| High | CN, IN, PH, SA | 0.38 – 0.45 |
| Default (unknown) | — | 0.30 |

---

### 2.5 LLM Classifier (`src/intelligence/llm_classifier.py`)

**What it does:** Fallback classifier that sends low-confidence articles to Claude via OpenRouter when the keyword classifier fails to produce a reliable signal.

**Trigger condition** (`src/pipeline.py`): Called when the keyword classifier produces no signals OR the best-relevance signal is < 0.5.

**Model:** `anthropic/claude-3-haiku` by default; override with `OPENROUTER_MODEL` in `.env`.  
**Caching:** MD5(category + article_text) → `src/data/llm_cache/<hash>.json`. Empty `{}` is cached to avoid re-querying noise articles.

**Output JSON schema:**
```json
{
  "relevanceScore": 0.85,
  "category": "compliance|financial|operational|reputational|geopolitical|cyber",
  "severity": "low|medium|high|critical",
  "epistemic": "fact|opinion|inference",
  "epistemicConfidence": 0.9,
  "whyItMatters": "one sentence for supply chain manager"
}
```

---

## 3. Pipeline — Step by Step

**Entry:** `src/pipeline.py` → `_process_supplier()`

| Step | What happens | Key file |
|---|---|---|
| 1 | Load 24 h GNews cache or fetch fresh (general + risk query, dedup by URL) | `gnews.py` |
| 2 | Classify each article into signals (keyword classifier first) | `signal_classifier.py` |
| 3 | If no signal or best relevance < 0.5, call LLM classifier | `llm_classifier.py` |
| 4 | Check OpenSanctions database | `sanctions.py` |
| 5 | Resolve ticker, fetch yfinance financials, compute Altman Z | `twelvedata.py`, `pipeline.py` |
| 6 | Load previous snapshot | `change_detector.py` |
| 7 | Aggregate signals + sanctions + Z-score + country → RiskProfile | `risk_aggregator.py` |
| 8 | Compare old vs. new profile, emit ChangeEvents | `change_detector.py` |
| 9 | Save new snapshot | `change_detector.py` |
| 10 | Return SupplierReport | `pipeline.py` |

**Parallelism:** Steps 1–10 run concurrently for all 91 suppliers via `ThreadPoolExecutor(max_workers=10)`.

---

## 4. Signal Classification

### 4.1 Keyword classifier (`src/intelligence/signal_classifier.py`)

**Input:** Enriched article dict with `title`, `description`, `content` (description = content since RSS fix).

**Step 1 — Category scoring:**  
Each category is scored as `min(keyword_count / 3, 1.0)` against the full article text.

| Category | Sample keywords |
|---|---|
| financial | revenue, fraud, bankruptcy, asset freeze, insolvency, embezzlement |
| operational | factory, strike, supply chain, recall, shutdown, disruption |
| reputational | scandal, lawsuit, misconduct, whistleblower, accused |
| compliance | sanction, fine, indictment, money laundering, fraud, bribery |
| geopolitical | war, tariff, coup, instability, export control |
| cyber | breach, ransomware, hack, CVE, zero-day, phishing |

**Multi-category signals (post-fix):**
- The **primary** category (highest score) always generates a signal
- Any **secondary** category scoring ≥ 0.15 also generates a signal (with ×0.75 relevance discount)
- No duplicate categories per article
- A bank-fraud article can simultaneously produce signals for `compliance`, `financial`, and `reputational`

**Step 2 — Severity:**
Base severity from keyword match (`critical > high > medium > low`), then boosted by category-specific rules:

| Category | Boost examples |
|---|---|
| it_software | breach → critical, ransomware → critical, outage → high |
| industrial_engineering | recall → critical, shutdown → critical, explosion → critical |
| professional_services | fraud → critical, SEC → critical, malpractice → critical |
| lab_scientific | contamination → critical, FDA warning → critical |

**Step 3 — Epistemic classification:**
- `fact`: ≥ 2 fact indicators (confirmed, filed, announced, court document, …) AND fact > opinion hits
- `opinion`: opinion indicators dominate
- `inference`: default

**Step 4 — Relevance score:**
- Primary: `min(1.0, category_strength × 0.6 + sourceCredibility × 0.4)`
- Secondary: primary relevance × 0.75

### 4.2 LLM fallback

If the keyword classifier produces nothing useful, the article is sent to Claude. The LLM produces a single signal with its own category/severity assessment. This is a single-category output (the LLM picks one).

---

## 5. Risk Aggregation

### 5.1 Signal score formula (`risk_aggregator.py`)

```
severity_weight: critical=1.0, high=0.7, medium=0.4, low=0.15
damping:         critical=0.95, high=0.90, medium=0.85, low=0.75

raw   = Σ(severity_weight × sourceCredibility) / N
score = min(1.0, raw × damping + N × 0.05)
```

Where `damping` is selected by the **dominant** (highest-weight) signal in the batch, and `N × 0.05` is a volume bonus rewarding corroborating evidence.

### 5.2 Confidence formula

```
volume_factor = min(1.0, N / 5.0)      # reaches max at 5+ signals
source_quality = avg(epistemicConfidence × sourceCredibility)
confidence = volume_factor × 0.4 + source_quality × 0.6
```

### 5.3 Dimension-specific logic

| Dimension | Special logic |
|---|---|
| Financial | 60% Altman Z-Score + 40% news signals (when ticker found); confidence floor 0.85 with Altman data |
| Compliance | `comp_score + 0.25 × sanctions_hits` (capped 1.0); confidence floor 0.90 with any sanctions hit |
| Geopolitical | `max(country_baseline, signal_score)`; confidence floor 0.45 |
| Operational, Reputational, Cyber | Pure signal-based |

### 5.4 Overall score formula

```
weighted_sum = Σ(dimension_score × category_weight)
max_dim      = max(dimension_scores)
overall      = 0.75 × weighted_sum + 0.25 × max_dim
```

The max-dimension component ensures a single severe dimension cannot be diluted to zero by empty dimensions.

### 5.5 Category dimension weights

| Category | Fin | Ops | Rep | Comp | Geo | Cyber |
|---|---|---|---|---|---|---|
| it_software | 20% | 15% | 10% | 15% | 5% | **35%** |
| professional_services | 20% | 10% | **25%** | **30%** | 5% | 10% |
| industrial_engineering | **25%** | **30%** | 10% | 15% | 15% | 5% |
| security_services | 15% | **30%** | 20% | 20% | 5% | 10% |
| staffing_hr | 20% | **25%** | 15% | **25%** | 5% | 10% |
| lab_scientific | 20% | **25%** | 10% | **30%** | 5% | 10% |
| energy_utilities | 20% | 20% | 10% | 20% | **25%** | 5% |
| *all other categories* | 25% | 20% | 15% | 20% | 10% | 10% |

### 5.6 Risk labels

| Score range | Label |
|---|---|
| [0.00, 0.40) | low |
| [0.40, 0.60) | medium |
| [0.60, 0.80) | high |
| [0.80, 1.00] | critical |

---

## 6. Change Detection (`src/intelligence/change_detector.py`)

Snapshots are saved to `src/data/snapshots/<supplier_id>.json` after every pipeline run.

**On first run** (no previous snapshot): all dimensions with `score > 0.30` are emitted as `type="new"` ChangeEvents.

**On subsequent runs:** any dimension where `|new_score - old_score| ≥ 0.10` generates a ChangeEvent:
- `delta > 0` → `type="changed"` (worsening)
- `delta < 0` AND `new_score < 0.30` → `type="resolved"`
- `delta < 0` AND `new_score ≥ 0.30` → `type="changed"` (improving but elevated)

---

## 7. API Endpoints (`src/api.py`)

| Method | Path | Description |
|---|---|---|
| GET | `/api/suppliers` | All SupplierReport objects (in-memory cache) |
| GET | `/api/suppliers/{id}` | Single supplier by ID |
| POST | `/api/suppliers/refresh` | Re-run full pipeline, replace cache |
| POST | `/api/analyze` | Ad-hoc analysis (not persisted to main cache) |
| POST | `/api/watchlist` | Add company to watchlist + run pipeline |
| GET | `/api/signals` | All signals from all suppliers, date-sorted |
| GET | `/api/changes` | All ChangeEvents from all suppliers, date-sorted |
| GET | `/api/health` | Status + supplier count + LLM key presence |

**In-memory cache (`_cached_reports`):** Populated on startup, replaced atomically on refresh. Watchlist companies are processed separately and appended.

---

## 8. Caching Strategy

| Cache | Location | TTL | Key |
|---|---|---|---|
| GNews articles | `src/data/gnews_cache/<supplier_id>.json` | 24 hours (file mtime) | supplier_id |
| LLM classifications | `src/data/llm_cache/<md5>.json` | Forever (manual clear) | MD5(category + article_text) |
| Risk snapshots | `src/data/snapshots/<supplier_id>.json` | Forever (overwritten each run) | supplier_id |
| API results | In-memory `_cached_reports` | Until restart or `/refresh` | — |

---

## 9. Known Flaws & Prioritised Fix List

The following issues were identified during the documentation review. They are ordered by impact severity.

---

### CRITICAL

#### F-1 — Sanctions matching produces false positives via reverse substring logic
**File:** `sanctions.py:58`  
```python
elif len(name_lower) > 5 and name_lower in needle:
```
The reverse check asks: *is the sanctioned entity's name a substring of the supplier's name?* A sanctioned entity named `"National Bank"` would match any supplier containing those words: `"First National Bank of Commerce"`, `"National Bank of Romania"`, etc. Since sanctions typically cover obscure shell companies with common-word names, this creates widespread false positives that inflate every matched supplier's compliance score by +0.25 per hit.

**Fix:** Remove the reverse substring check entirely, or require a much higher similarity threshold (e.g. edit distance ≤ 2 after normalization). Only the forward check (`needle in name_lower`) is directionally correct.

---

#### F-2 — `CATEGORY_RISK_KEYWORDS` is defined but never called — dead code
**File:** `supplier_categories.py:104–164`, `pipeline.py` (import only)  
`get_category_risk_keywords()` is imported in `pipeline.py` but never called. The risk-targeted query in `gnews.py:79` hardcodes `(lawsuit OR bankruptcy OR shortage OR strike OR breach)` for every supplier regardless of category. A lab supplier should be queried for `FDA warning OR contamination`; an IT supplier for `CVE OR data breach`. The entire `CATEGORY_RISK_KEYWORDS` data structure contributes nothing.

**Fix:** In `pipeline.py`, build the risk query using `get_category_risk_keywords(category)` instead of the hardcoded keyword string.

---

#### F-3 — Multi-category signals inflate volume bonus unjustly
**File:** `pipeline.py:125–136`, `risk_aggregator.py:138`  
After the multi-category fix, a single article can spawn signals in 3 categories. Each dimension's `_compute_signal_score()` counts N signals and applies `N × 0.05` volume bonus. But all N signals came from the same article — they are not independent. One article that hits compliance, financial, and reputational treats itself as 3 independent corroborating sources in each dimension, each with its own `+0.05` volume bonus.

**Fix:** Track the source article URL on each Signal and deduplicate by URL within a dimension's signal list before applying the volume formula, OR reduce the volume bonus only when multiple signals share the same article URL.

---

#### F-4 — Altman Z-Score uses parent market cap for subsidiaries
**File:** `pipeline.py:157–166`, `twelvedata.py:70`  
`x4 = market_cap / total_liabilities` uses the parent company's market cap (e.g. Microsoft's $3T cap) against what may be a small subsidiary's liabilities. This massively over-inflates x4 and pushes Z-Score into the safe zone (> 2.99), assigning near-zero financial risk to a subsidiary that may be financially troubled. The same problem applies to any ticker resolved from a subsidiary name that returns the parent's public market data.

**Fix:** Either (a) remove x4 from the Z-Score computation for subsidiaries (use the 4-variable non-market-cap model: `x1×6.56 + x2×3.26 + x3×6.72 + x5×1.05`), or (b) mark Altman data as unreliable when the resolved ticker is a large-cap public company and the supplier is clearly a subsidiary.

---

### HIGH

#### F-5 — Refresh endpoint is synchronous and will time out
**File:** `api.py:104–113`  
`POST /api/suppliers/refresh` calls `run_pipeline()` inline, which takes several minutes for 91 suppliers. This blocks the HTTP response indefinitely and will cause client-side timeouts. FastAPI runs async handlers in a thread pool but the pipeline itself is CPU/IO-bound and will exhaust it.

**Fix:** Run the pipeline in a background task (`fastapi.BackgroundTasks`) or return `202 Accepted` immediately and let the client poll `/api/health` for completion status.

---

#### F-6 — Ad-hoc analysis saves orphaned snapshots
**File:** `api.py:125–137`, `change_detector.py:32–37`  
Every `/api/analyze` call generates a `temp_id = f"adhoc-{uuid.uuid4().hex[:8]}"`. The pipeline internally calls `save_profile(temp_id, ...)`, writing a snapshot to disk for an ID that is never reused. Repeated ad-hoc analyses of the same company create a different ID each time, so change detection never fires. The snapshots directory accumulates orphaned files indefinitely.

**Fix:** Derive the ad-hoc supplier ID deterministically from the company name (e.g. `f"adhoc-{hashlib.md5(name.encode()).hexdigest()[:8]}"`) so the same company always gets the same ID and change detection works across calls.

---

#### F-7 — GNews deduplication misses redirect URL collisions
**File:** `pipeline.py:129–136`  
Google News wraps article URLs as `https://news.google.com/rss/articles/...?oc=5`. The same underlying article from the same publisher can appear with different redirect URLs in the general query and the risk query. The dedup `{a["url"] for a in general_articles}` does exact URL matching and will not catch these.

**Fix:** Deduplicate on article title (normalized: lowercase, strip punctuation) in addition to URL. Two articles with identical normalized titles within the same supplier run are almost certainly duplicates.

---

#### F-8 — Volume bonus can dominate the signal score for low-quality high-volume coverage
**File:** `risk_aggregator.py:138`  
`N × 0.05` grows unbounded. 10 low-severity signals (raw ≈ 0.056 after damping):  
`score = 0.056 × 0.75 + 10 × 0.05 = 0.042 + 0.50 = 0.542` → **medium risk**.  
Ten noise-level mentions of a supplier (e.g. minor press releases) should not constitute medium risk. The volume bonus was designed to reward independent corroborating adverse signals, not high-volume neutral coverage.

**Fix:** Weight the volume bonus by signal severity — only count signals above a minimum severity threshold toward the volume bonus, or cap the volume bonus at `min(N, 5) × 0.05`.

---

#### F-9 — Credibility lookup can be overridden by low-quality CRED-1 entries
**File:** `credibility.py:68–73`  
The CRED-1 CSV is checked before the trusted whitelist. If a major outlet (e.g. `reuters.com`) appears in CRED-1 with a low score (data quality error or edge case), its signal credibility is permanently suppressed. The curated whitelist should take precedence over CRED-1 for known trustworthy outlets.

**Fix:** Reverse the lookup order: check the trusted whitelist first, fall back to CRED-1, then default to 0.5.

---

### MEDIUM

#### F-10 — 8 of 15 supplier categories use default dimension weights
**File:** `supplier_categories.py:203–207`  
`facility_building`, `advertising_media`, `employee_benefits`, `packaging`, `environmental_services`, `training_consulting`, `instrumentation`, and `other` all fall through to:  
`{"financial": 0.25, "operational": 0.20, "reputational": 0.15, "compliance": 0.20, "geopolitical": 0.10, "cyber": 0.10}`  
A facility/building supplier's dominant risk is operational; a packaging supplier's is environmental compliance. Using generic weights produces inaccurate overall scores.

**Fix:** Define category-specific weights for all 15 categories in `CATEGORY_DIMENSION_WEIGHTS`.

---

#### F-11 — `loader.py` ISO-2 map is missing common countries
**File:** `loader.py:7–13`  
Only 27 of 195 countries are mapped. Suppliers from Turkey (TR), Netherlands (NL), Sweden (SE), Japan (JP), South Korea (KR), etc. will have an empty `country_iso3`. The Plotly choropleth will silently drop these suppliers. More critically, if `country` is an unmapped ISO-2 code, the risk profiles will use it literally in `COUNTRY_RISK.get(country, 0.30)`, which will always miss and default to 0.30.

**Fix:** Use Python's built-in `pycountry` library for exhaustive ISO-2 → ISO-3 conversion, or extend the map to cover all countries present in the dataset.

---

#### F-12 — Sanctions entries have no expiry/date filtering
**File:** `sanctions.py:15–33`  
The OpenSanctions CSV is loaded as-is with no date filtering. Sanctions that have been lifted, expired, or are in dispute are treated identically to active ones. Each match unconditionally adds +0.25 to the compliance score.

**Fix:** Filter to entries where the `sanctions` field indicates current/active status, or reduce the boost factor for entries without a confirmed active date.

---

#### F-13 — Trend calculation is duplicated between two modules
**File:** `risk_aggregator.py:172–184`, `change_detector.py:77`  
`_determine_trend()` in the aggregator compares `score` vs `previous_profile.dimension.score` (same snapshot). `detect_changes()` in the detector also compares the same two profiles and emits ChangeEvents with the same > 10% threshold. Both use the same comparison logic but produce different output structures and serve different UI components. Any change to the threshold must be applied in two places.

**Fix:** Have `_determine_trend()` in the aggregator call the same delta logic as the change detector, or consolidate to a shared utility function.

---

#### F-14 — `resolve_ticker()` returns first EQUITY match without name validation
**File:** `twelvedata.py:14–17`  
`yfinance.Search("FISHER SCIENTIFIC SAS")` may return Thermo Fisher Scientific (TMO) as the first EQUITY hit. The pipeline then fetches TMO's financials and uses them for a French subsidiary, giving it a blue-chip Altman Z-Score. There is no check that the returned ticker's company name bears reasonable similarity to the queried supplier.

**Fix:** Add a name-similarity check (e.g. token overlap ≥ 50%) between the query and the returned `shortName` before accepting the ticker. Return `None` if the match is too weak.

---

### LOW

#### F-15 — LLM produces single-category signals while the keyword classifier is multi-category
**File:** `llm_classifier.py:65–79`, `pipeline.py:126–135`  
When the LLM fallback fires, it returns one signal in one category. The keyword multi-category fix doesn't apply to LLM results. A fraud article that falls through to LLM only gets classified into one dimension, missing the cross-dimension propagation that the keyword classifier now provides.

**Fix:** After receiving the LLM signal, pass the article back through the keyword classifier's secondary-category detection and append any additional dimension signals if the article meets the threshold — using the LLM's assessed severity rather than the keyword-derived one.

---

#### F-16 — `_cached_reports` has no thread safety for concurrent refresh + read
**File:** `api.py:43`, `api.py:107–112`  
`_cached_reports` is a module-level list. Atomic Python assignment (`_cached_reports = [...]`) is GIL-protected, but iterating the list in `/api/signals` while a refresh replaces it can cause inconsistent results in theory. Not currently causing errors due to FastAPI's async model but worth noting for production hardening.

**Fix:** Use a `threading.Lock` or `asyncio.Lock` around reads and writes to `_cached_reports`.

---

#### F-17 — `on_event("startup")` is deprecated
**File:** `api.py:74`  
FastAPI emits a `DeprecationWarning` on every startup. The modern pattern is the `lifespan` context manager.

**Fix:** Replace `@app.on_event("startup")` with a `@asynccontextmanager lifespan` handler.

---

## Summary Table

| ID | Severity | File | Issue |
|---|---|---|---|
| F-1 | CRITICAL | `sanctions.py:58` | Reverse substring match creates false positive sanctions hits |
| F-2 | CRITICAL | `supplier_categories.py`, `pipeline.py` | `CATEGORY_RISK_KEYWORDS` is dead code; risk query uses hardcoded keywords |
| F-3 | CRITICAL | `pipeline.py`, `risk_aggregator.py` | Multi-category signals count same article 3× in volume bonus |
| F-4 | CRITICAL | `pipeline.py`, `twelvedata.py` | Parent market cap used in subsidiary Altman Z-Score (inflates x4) |
| F-5 | HIGH | `api.py:104` | Refresh endpoint blocks synchronously; will time out |
| F-6 | HIGH | `api.py:125` | Ad-hoc analysis saves orphaned snapshots; change detection never fires |
| F-7 | HIGH | `pipeline.py:129` | URL-only dedup misses Google News redirect URL collisions |
| F-8 | HIGH | `risk_aggregator.py:138` | Volume bonus unbounded; 10 low-quality mentions → medium risk |
| F-9 | HIGH | `credibility.py:68` | CRED-1 checked before trusted whitelist; can suppress major outlets |
| F-10 | MEDIUM | `supplier_categories.py:203` | 8 of 15 categories use generic default weights |
| F-11 | MEDIUM | `loader.py:7` | ISO-2 map missing ~168 countries |
| F-12 | MEDIUM | `sanctions.py:15` | No expiry filtering on sanctions entries |
| F-13 | MEDIUM | `risk_aggregator.py:172`, `change_detector.py:77` | Trend logic duplicated in two modules |
| F-14 | MEDIUM | `twelvedata.py:14` | Ticker resolution returns first EQUITY match without name validation |
| F-15 | LOW | `llm_classifier.py`, `pipeline.py` | LLM produces single-category signals, misses multi-category propagation |
| F-16 | LOW | `api.py:43` | No thread safety on `_cached_reports` during concurrent refresh |
| F-17 | LOW | `api.py:74` | `on_event("startup")` is deprecated in FastAPI |
