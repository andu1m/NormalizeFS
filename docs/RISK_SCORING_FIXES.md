# Risk Scoring — Bug Analysis & Implementation Plan

## Background

During a review of BDO India LLP (a `professional_services` supplier with active fraud allegations
against leadership), the system returned an overall risk label of **LOW** despite multiple HIGH-severity
news signals from credible outlets (Indian Express, Deccan Herald, Hindustan Times) reporting bank fraud,
frozen accounts, and judicial proceedings.

This document records each root cause, its fix, and the execution order.

---

## How Risk Is Currently Computed

### Signal scoring (per dimension)

```
raw   = Σ(severity_weight × sourceCredibility) / N
score = min(1.0, raw × 0.85 + N × 0.03)
```

Severity weights: `critical=1.0, high=0.7, medium=0.4, low=0.15`

### Overall score

```
overall = Σ(dimension_score × category_weight)
```

Category weights for `professional_services`:
| Dimension | Weight |
|---|---|
| Financial | 20% |
| Operational | 10% |
| Reputational | 25% |
| Compliance | 30% |
| Geopolitical | 5% |
| Cyber | 10% |

### Risk label thresholds

| Range | Label |
|---|---|
| [0.00, 0.40) | low |
| [0.40, 0.60) | medium |
| [0.60, 0.80) | high |
| [0.80, 1.00] | critical |

---

## Root Causes & Fixes

### Fix 0 — LLM never fires: `load_dotenv()` called after module imports

**Files**: `src/api.py`, `src/intelligence/llm_classifier.py`

**Problem A — import ordering**:  
`api.py` imports `src.pipeline` on line 21, which transitively imports `llm_classifier.py`.
At module load time, line 16 of `llm_classifier.py` runs:
```python
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
```
`load_dotenv()` is called on line 25 of `api.py` — **after** the import. The env var is captured
as `""` and the LLM path is never taken for any supplier.

**Problem B — stale model identifier**:  
The default model is `"anthropic/claude-3-haiku"` which lacks the required date suffix on
OpenRouter. The correct identifier is `"anthropic/claude-3-haiku-20240307"`.

**Problem C — wrong cache directory**:  
`_CACHE_DIR = Path(__file__).parent.parent.parent / "data" / "llm_cache"` resolves to
`NormalizeFS/data/llm_cache/` (project root) while all other caches live in `src/data/`.
The correct path is `Path(__file__).parent.parent / "data" / "llm_cache"` → `src/data/llm_cache/`.

**Fix**:
- Move `load_dotenv()` + its import to the very top of `api.py`, before all `src.*` imports.
- In `llm_classifier.py`, read `OPENROUTER_API_KEY` lazily inside `llm_classify()` instead of at
  module level, so it always reads the post-dotenv value regardless of import order.
- Change default model to `"anthropic/claude-3-haiku-20240307"`.
- Fix the cache path to `src/data/llm_cache/`.

---

### Fix 1 — GNews passes title as both description and content

**File**: `src/connectors/gnews.py`

**Problem**:  
The RSS connector sets both `description` and `content` to `title`:
```python
"description": title,   # should be item.findtext("description", title)
"content": title,       # should be the RSS description text
```
The signal classifier builds `full_text = f"{title} {description} {content}"` which is just the
headline repeated three times. A title like *"HC quashes stay on fraud tag against bank accounts"*
only matches 1 keyword → `category_strength = 0.33` → low relevance → LLM fallback
(which was broken until Fix 0).

**Fix**:  
Parse the `<description>` element from each RSS `<item>` and use it for both fields.
Fall back to `title` only if the element is absent. Strip HTML if present (RSS descriptions
sometimes contain `<p>` tags).

---

### Fix 2 — Each article produces exactly one signal (wrong category)

**Files**: `src/intelligence/signal_classifier.py`, `src/pipeline.py`

**Problem**:  
`classify()` returns `Signal | None` — one signal, one category. The function picks the category
with the highest keyword count and discards all others. A bank fraud article simultaneously
signals **compliance** (fraud, indictment), **financial** (bank accounts, irregularities), and
**reputational** (leadership accused). Currently only one dimension receives the signal; the other
two stay at 0.

**Fix — `signal_classifier.py`**:  
Change `classify()` to return `list[Signal]`, one per category that exceeds a minimum match
threshold (category_strength ≥ 0.15). Each signal in the list carries the same severity and
date but is tagged with its own category. Relevance is proportionally discounted for secondary
categories.

**Fix — `pipeline.py`**:  
Update the article processing loop to call `signals.extend()` instead of `signals.append()`,
and gate the LLM fallback on whether *any* keyword signal reached the relevance threshold.

---

### Fix 3 — "fraud" and financial crime terms missing from financial keywords

**File**: `src/intelligence/signal_classifier.py`

**Problem**:  
`_CATEGORY_KEYWORDS["financial"]` contains accounting/market terms but not fraud-related ones.
`"fraud"` only appears under `"compliance"`. An article about bank fraud → frozen accounts →
financial instability is classified exclusively as a compliance signal; the financial dimension
receives nothing.

**Fix**:  
Add `"fraud"`, `"embezzlement"`, `"misappropriation"`, `"asset freeze"`, `"frozen accounts"`,
`"accounting irregularity"`, `"insolvency"`, `"financial crime"` to the financial keyword list.
These terms appear verbatim in bank-fraud and financial-distress articles and belong in the
financial dimension in addition to compliance.

---

### Fix 4 — Weighted average masks single-dimension existential risks

**File**: `src/intelligence/risk_aggregator.py`

**Problem**:  
```python
overall = Σ(dimension_score × weight)
```
Even if compliance reaches 0.80 (serious fraud), its maximum contribution is `0.80 × 0.30 = 0.24`.
With 4 zero-scored dimensions the overall stays below 0.30 → **LOW** — regardless of how
severe the signal in one dimension is.

This is the most dangerous design flaw: the weighted average inherently normalises away
single-dimension crises.

**Fix**:  
Blend the weighted sum with the worst single-dimension score:
```
overall = 0.75 × weighted_sum + 0.25 × max(dimension_scores)
```
This ensures that any dimension at 0.80 floors the overall at ≥ 0.20, and combined with
elevated signals across 2–3 related dimensions (which Fix 2 + 3 enable) pushes the overall
into the correct label band.

---

### Fix 5 — Flat 0.85 dampening and weak volume bonus underweight critical signals

**File**: `src/intelligence/risk_aggregator.py`

**Problem**:  
```python
score = min(1.0, raw × 0.85 + N × 0.03)
```
The 0.85 factor and 0.03 volume bonus are uniform across all severity levels. Three HIGH
signals from regional outlets (credibility ~0.5) produce:
```
raw   = 0.7 × 0.5 = 0.35
score = 0.35 × 0.85 + 3 × 0.03 = 0.3875
```
That's still **LOW** despite three independent fraud reports. Critical signals deserve
proportionally less dampening; low signals deserve more.

**Fix**:  
- Replace the flat 0.85 with a severity-aware dampening factor determined by the dominant
  (highest-weighted) signal in the batch: `critical → 0.95, high → 0.90, medium → 0.85, low → 0.75`.
- Increase the volume bonus from `0.03` to `0.05` per signal so that independent corroborating
  signals compound more meaningfully.

---

### Fix 6 — Article fetch volume too low; risk-targeted query unused

**File**: `src/pipeline.py`, `src/connectors/gnews.py`

**Problem**:  
`max_results=10` caps article intake per supplier. For suppliers with heavy news coverage,
many relevant signals are missed. `GNewsConnector.fetch_risk_articles()` (which adds
`lawsuit OR bankruptcy OR fraud OR breach` to the query) already exists but is never called
from the pipeline.

**Fix**:  
Run two queries per supplier — the existing general-name query (15 results) and the
risk-targeted query (10 results) — then merge and deduplicate by URL before classification.
This adds breadth without changing the scoring logic.

---

## Execution Order

| # | Fix | Files | Nature |
|---|---|---|---|
| 0 | `load_dotenv` ordering + LLM model + cache path | `api.py`, `llm_classifier.py` | Bug fix |
| 1 | GNews description parsing | `gnews.py` | Bug fix |
| 2 | Multi-category signal classification | `signal_classifier.py`, `pipeline.py` | Logic change |
| 3 | Fraud terms in financial keywords | `signal_classifier.py` | Data fix |
| 4 | Max-dimension component in overall | `risk_aggregator.py` | Formula change |
| 5 | Severity-aware dampening + volume bonus | `risk_aggregator.py` | Formula change |
| 6 | Dual-query fetch with dedup | `pipeline.py`, `gnews.py` | Data change |
| 7 | Clear stale gnews + LLM caches | `src/data/gnews_cache/`, `src/data/llm_cache/` | Operational |

---

## Expected Outcome After All Fixes

For a supplier like BDO India with 3+ HIGH fraud signals from credible sources:

**Before fixes**:
- Compliance: 0.40, Financial: 0.39 (single-category, title-only text, LLM inactive)
- Overall: 0.267 → **LOW**

**After fixes**:
- Compliance: ~0.65 (3 signals, severity-aware dampening, full article text)
- Financial: ~0.55 (fraud terms now route here too via multi-category)
- Reputational: ~0.45 (same signals, leadership accusations)
- Overall: `0.75 × (0.65×0.30 + 0.55×0.20 + 0.45×0.25 + 0.38×0.05) + 0.25 × 0.65`
         ≈ `0.75 × 0.42 + 0.25 × 0.65` ≈ **0.475 → MEDIUM** ✓

Suppliers with no adverse signals are unaffected — zero-signal dimensions remain at 0.0.
