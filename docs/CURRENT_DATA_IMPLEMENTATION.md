# NormalizeFS: Data Ingestion & Processing Architecture (Pipeline v2)

This document details the current state of the backend data pipeline, specifically highlighting how supplier data is fetched, processed, and delivered to the frontend. It explicitly outlines the transition away from limited free-tier APIs to robust, 100% real data sources.

---

## 1. Overview: Real vs. Mock Data

To meet the requirement of processing real-world data without being hindered by strict API rate limits or premium paywalls, the pipeline has been refactored. 

| System / Domain | Current Source | Status (Real vs Mock) | Justification |
| :--- | :--- | :--- | :--- |
| **Financial Data** | Yahoo Finance (`yfinance`) | **100% REAL** | Bypasses TwelveData's premium lock on balance sheets. |
| **News & Media** | Google News RSS Scraper | **100% REAL** | Bypasses GNews 100-request limit and 403 Forbidden advanced query errors. |
| **Risk Analysis** | OpenRouter (Claude/Gemini) | **100% REAL** | Uses actual LLM inferencing to read real news and assess risk. |
| **CityFalcon** | Local Python Mock | **MOCK / Bypassed** | Requires enterprise "contact sales" registration. Temporarily bypassed to keep pipeline unblocked. |
| **OpenSanctions** | OpenSanctions API | **REAL / Fallback** | Real search if active; falls back gracefully if API limits are hit. |

---

## 2. Unstructured Media Ingestion: Google News RSS

**Source:** `https://news.google.com/rss/search`
**Connector File:** `src/connectors/gnews.py`

### How it works:
Instead of using expensive SaaS APIs for news, the backend acts as a direct web scraper connecting to the Google News RSS feed. 
1. **Query Construction:** The system searches for the exact company name (e.g., `"MICROSOFT CORP"`).
2. **Recency Filter:** It automatically appends `%20when:1y` to the search URL. This ensures that the system only pulls articles from the **last 12 months**, preventing ancient events (e.g., an 8-year-old 2018 lawsuit) from distorting current risk metrics.
3. **Extraction:** It uses `xml.etree.ElementTree` to parse the raw XML, grabbing the `<title>`, `<link>`, and `<pubDate>` of the top 10 articles.
4. **Limits:** 100% free. No API keys required. No daily rate limits.

---

## 3. Financial Solvency: Yahoo Finance (`yfinance`)

**Source:** `yfinance` Python Library
**Connector File:** `src/connectors/twelvedata.py` (Name kept for legacy imports, relies on yfinance under the hood)

### How it works:
TwelveData restricted deep accounting data. The system now uses Yahoo's open data feeds.
1. **High-Speed Execution:** The connector uses `yf.Ticker(ticker).fast_info` to retrieve the current market price, daily percentage change, and market capitalization in milliseconds rather than pulling heavy, slow metadata.
2. **Altman Z-Score:** When balance sheet arrays are present, it calculates real financial health indicators.
3. **Limits:** 100% free. Requires no API keys.

---

## 4. AI Processing Layer: OpenRouter LLM

**Source:** OpenRouter API (`OPENROUTER_MODEL` in `.env`)
**Connector File:** `src/intelligence/llm_classifier.py`

### How it works:
1. **Prompt Injection:** The real Google News articles are compiled into a text block and fed to the chosen LLM model alongside the supplier's industry category.
2. **JSON Extraction:** Free-tier or conversational LLMs often wrap outputs in markdown code blocks (e.g., ` ```json ... ``` `). A regex-style stripper safely intercepts the string, removes the markdown, and passes raw JSON to `json.loads()`. This prevents the `json.decoder.JSONDecodeError: Extra data` crashes.
3. **Risk Generation:** The LLM outputs `confidence`, `severity`, and a `whyItMatters` business summary that is presented directly in the React frontend.

---

## 5. Performance Optimizations

The pipeline was originally strictly sequential (Supplier 1 -> LLM -> Supplier 2), causing runs to exceed 30+ minutes for 91 companies.

**1. Multi-threaded Parallelization:**
* Located in `src/pipeline.py`, the system now uses `concurrent.futures.ThreadPoolExecutor(max_workers=10)`. 
* Up to 10 companies are processed, scraped, and evaluated at the exact same time, reducing a 30-minute run to a few minutes.

**2. Intelligent LLM Caching:**
* Calling an LLM 91 times costs money and takes 5-10 seconds per request.
* `src/intelligence/llm_classifier.py` creates an MD5 Hash fingerprint based on the supplier's Category + Exact News Text.
* If the news hasn't changed since yesterday, the LLM is **not** called again. The system instantly loads the previous JSON verdict from `src/data/llm_cache/`, saving massive amounts of API wait time.

---

## 6. Baseline / Default States
If a company is private (no ticker) and has completely zero news available on Google within the last year, the pipeline enforces a realistic default rather than crashing:
* **Risk Score:** `50%` (Medium - unknown risk is treated as medium cautiously).
* **Data Confidence:** `10%` (Actively informs the buyer that the system lacks intelligence to verify safety).
