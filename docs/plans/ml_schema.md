# AI & Data Pipeline Integration Spec

This document outlines the exact data structures the machine learning model (or LLM tool) needs to output to drive the React Frontend, as well as recommendations on which external APIs to use for raw data collection.

## 1. Architectural Overview

To bridge the gap between "Public Internet Data" and our "React Dashboard", we need a backend pipeline that follows these steps:
1. **Ingest**: Connect to public APIs to fetch raw unstructured data (news articles, financial filings, registry details).
2. **Process & Extract (LLM/ML)**: Parse the raw text, determine what the signal represents, classify it, and extract structured JSON matching our frontend schema.
3. **Compare (Memory)**: Query a database mapping the *last known state* of a supplier against the new data to generate "Change Events".
4. **Serve**: Deliver the structured JSONs to the React app.

---

## 2. API Recommendations (Input Data)

The ML model will need a steady stream of text to analyze. Here are recommended APIs to source data without hitting scrapers manually:

| Data Type | Recommended APIs | Purpose |
| :--- | :--- | :--- |
| **Firmographics** | OpenCorporates, Clearbit, Crunchbase | Baseline data (Name, Country, Parent Company, City) |
| **Financials** | AlphaVantage, Yahoo Finance, SEC EDGAR | Quarterly filings, stock dips, revenue changes |
| **News / Sentiment** | GDELT, NewsAPI, Bing News Search | Breaking news, operational disruptions (strikes, fires) |
| **Sanctions / Legal** | OpenSanctions API | Compliance, geopolitical sanctions, embargos |
| **Cybersecurity** | Shodan (optional), Dark Web OSINT feeds | Ransomware leaks, leaked credentials |

---

## 3. Required ML Output Schemas

Below is the strict JSON schema you must enforce on your LLM/ML layer (using tools like `gpt-4o` with JSON Mode or structured output). The ML must convert raw API strings into these exact JSON shapes.

### A. The Signal Object (Signal vs Noise API)
When an article or data point comes in, the ML model should evaluate if it is a "Signal" or "Noise". If it matters, the ML must output the following JSON:

```json
{
  "id": "uuid",
  "supplierId": "sup-x", // Must match our internal supplier ID
  "title": "Short exact title",
  "summary": "1-2 sentence plain-English summary of the raw text",
  "source": "Name of the publisher (e.g. 'Reuters')",
  "sourceType": "Strictly ONE OF: official_filing, news_wire, industry_report, blog, social_media",
  "date": "YYYY-MM-DD",
  
  // The ML Reasoning Fields:
  "relevanceScore": 0.85, // 0.0 to 1.0 (How directly it impacts the business)
  "category": "Strictly ONE OF: financial, operational, reputational, compliance, geopolitical, cyber",
  "severity": "Strictly ONE OF: low, medium, high, critical",
  
  // Facts vs Opinions Output:
  "epistemic": "Strictly ONE OF: fact, opinion, inference",
  "epistemicConfidence": 0.9, // 0.0 to 1.0 (How sure is the ML of the epistemic classification?)
  
  "whyItMatters": "Actionable explanation for the procurement buyer."
}
```

### B. The Risk Dimension Aggregation
After all signals are processed, the ML model needs to generate an aggregated score for the 6 risk dimensions. It essentially needs to produce 6 of these objects per supplier:

```json
{
  "score": 0.7, // 0.0 to 1.0 (0 = perfectly safe, 1 = critical crisis)
  "confidence": 0.85, // 0.0 to 1.0 (High if based on 'official_filings', Low if based on 'blogs')
  "trend": "Strictly ONE OF: improving, stable, worsening",
  "topFactors": [
    "String explanation 1 (e.g. 'Dropping working capital')",
    "String explanation 2"
  ]
}
```
*Note: The frontend expects this structure mapped to `financial`, `operational`, `reputational`, `compliance`, `geopolitical`, and `cyber` keys in the Risk Profile.*

### C. Change Event Generation (Memory & Diffing)
Your backend must maintain the supplier's previous state. When generating a new report, the ML should compare the *Old State* against the *New Signals* and output any actionable drift:

```json
{
  "id": "uuid",
  "supplierId": "sup-x",
  "type": "Strictly ONE OF: new, changed, resolved",
  "dimension": "e.g. Financial, Operational",
  "before": "State before this analysis run (can be null if type is 'new')",
  "after": "The new state or new metric",
  "detectedAt": "YYYY-MM-DD",
  "explanation": "Why this change is meaningful to the buyer.",
  "severity": "Strictly ONE OF: low, medium, high, critical"
}
```

---

## 4. Prompting Strategy for the LLM

To guarantee the ML outputs conform to these fields, use prompts structured like this:

> **System Prompt:**
> "You are an AI Procurement Risk Analyst. I will provide you with a raw news article about Supplier X. 
> 
> TASKS:
> 1. Determine if this article is noise or a valid risk signal. If noise, return an empty object.
> 2. Classify the epistemic validity (Is it a verified `fact`, subjective `opinion`, or a logical `inference`?).
> 3. Provide a `severity` classification, where 'low' means routine updates and 'critical' means operations are halted.
> 4. Summarize `whyItMatters` in one sentence tailored to a supply chain manager deciding whether to drop the vendor.
> 
> OUTPUT FORMAT: You must strictly reply in valid JSON adhering to our internal schema rules."

**Important:** Ensure model temperature is set low (e.g. `0.0` or `0.1`) when generating categorical strings (`severity`, `epistemic`, `category`) to avoid hallucinations that would fail to map gracefully to the React frontend UI elements.
