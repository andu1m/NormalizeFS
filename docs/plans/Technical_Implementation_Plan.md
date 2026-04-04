# Technical Documentation and Implementation Plan: AI-Driven Supplier Risk Platform

## 1. System Architecture Overview

The proposed platform is designed to provide real-time, multi-dimensional supplier due diligence for global Fast-Moving Consumer Goods (FMCG) corporations. It addresses the challenge of data saturation by autonomously gathering, classifying, and reporting critical business signals.

The system is structured into four core phases:
1.  **Data Ingestion & Procurement:** Programmatically gathering structured and unstructured data from global APIs and public registries.
2.  **Processing & Intelligence:** Applying NLP and machine learning models to separate actual risks (signals) from irrelevant information (noise).
3.  **Agentic Memory & Temporal Change Detection:** Leveraging Agentic RAG to track supplier history and prevent repeating past mistakes by identifying patterns.
4.  **Dynamic Workspace Dashboard:** Presenting actionable intelligence and Risk KPIs to procurement buyers.

---

## 2. Technical Implementation Plan

### Phase 1: Data Ingestion Connectors (The Ingestion Layer)

This phase handles extracting ground-truth firmographic data, financial health metrics, news sentiment, and product quality reviews.

#### 1.1 Government & Regulatory Data (Ground Truth & Compliance)
The system leverages specific country registries (as outlined in the `CountrySourcePacks`) to anchor supplier risk to immutable legal entities.

*   **Romania (RO) Implementation (Primary Example):**
    *   **ANAF API:** Query using the Unique Identification Code (CUI) to verify active status, VAT registry, and absence from inactive taxpayer lists.
    *   **ONRC (National Trade Register Office):** Automate queries to the Recom online service for statutory financials (turnover, employees) and the Insolvency Proceedings Bulletin (BPI) for bankruptcy flags.
*   **Global Expansion Strategies:**
    *   **US:** Implement targeted scraping of state-level Secretary of State portals and SEC EDGAR for public companies.
    *   **EU:** Integrate with VIES for VAT validation and specific national registries like Germany's *Unternehmensregister* or France's *INSEE-SIRENE*.

#### 1.2 Global Corporate Financials (Corporate Solvency)
*   **Tool:** TwelveData API.
*   **Implementation:** 
    *   Target the `/fundamentals` endpoints (e.g., `/balance_sheet/consolidated`, `/income_statement/consolidated`).
    *   Implement batch processing (`symbol=MSFT,TSLA`) to optimize rate limits.
    *   Extract metrics to calculate solvency ratios.

#### 1.3 Unstructured Media Ingestion (Operational & Reputational Risk)
*   **Tool:** GNews API.
*   **Implementation:**
    *   Use the `/search` endpoint with strict Boolean queries combining the entity name with risk taxonomies (e.g., `"Supplier Legal Name" AND ("strike" OR "lawsuit" OR "shortage")`).
    *   Store resulting JSON payloads (titles, URLs, snippets) in a vector database for downstream NLP pipeline analysis.

#### 1.4 E-Commerce Product Quality (Unstructured Data Extraction)
*   **Target:** Marketplaces like eMAG.
*   **Implementation:**
    *   Develop Python-based extraction scripts using `requests` and custom headers to bypass HTML rendering by intercepting backend JSON review endpoints (e.g., `/reviews/list`).
    *   Implement proxy rotation (e.g., Bright Data) to ensure continuous data flow.
    *   Extract review text, rating, and date.

### Phase 2: AI Processing & Intelligence (The Analytical Layer)

This phase transforms raw data streams into actionable supplier risk scores across multiple dimensions.

#### 2.1 Signal vs. Noise Filter (NLP Pipeline)
*   **Process:**
    1.  **Preprocessing:** Tokenization and lemmatization of incoming GNews text.
    2.  **Named Entity Recognition (NER):** Ensure the article explicitly references the target supplier.
    3.  **TF-IDF Vectorization:** Mathematically score relevance against a predefined ontology of supply chain risks. Articles below a threshold are discarded.
    4.  **Epistemic Classification:** Use Bi-LSTM networks to classify text as *Fact*, *Opinion*, or *Inference* to gauge data reliability.

#### 2.2 Multi-Dimensional Supplier Risk Radar
Calculate an aggregate risk score based on weighted vectors:
1.  **Financial Risk (30%):** Calculate the Altman Z-score using TwelveData/ONRC data. A score < 1.8 triggers a high-severity alert.
2.  **Compliance Risk (25%):** Binary flags triggered by ANAF tax debts, ONRC Insolvency listings, or OFAC/EU sanctions database hits.
3.  **Operational/Quality Risk (25%):** Process scraped eMAG reviews through a sentiment analysis model (e.g., VADER or a fine-tuned BERT variant) to calculate polarity. Map "Pain Points" using K-means clustering.
4.  **Reputational Cyber Risk (20%):** Aggregate sentiment polarity from validated GNews articles.

### Phase 3: Agentic Memory & Temporal Change Detection

This phase ensures the system "remembers" past supplier failures and detects state changes over time using Agentic Retrieval-Augmented Generation (RAG).

#### 3.1 Architecture: LangGraph & Vector Database
*   **Historical Database:** Embed historical supplier failure cases (e.g., "fired for repeated quality defects in Q2") as dense numerical vectors in a database like FAISS or Chroma.
*   **Temporal Checkpointing:** Serialize the current evaluated risk profile of a supplier into a JSON state and store it.
*   **Comparator Agent:** During subsequent evaluation cycles, a LangGraph agent retrieves the baseline state $T_0$ and the new state $T_1$, performing a structural comparison to identify *New*, *Changed*, or *Resolved* risks.

#### 3.2 Semantic Pattern Matching Alerts
*   Calculate cosine similarity between a prospective supplier's current risk vectors (e.g., spiking 1-star reviews for defects) and the historical failure database.
*   Trigger automated warnings if similarity exceeds a threshold (e.g., "85% similar behavior to Supplier X, terminated in 2022").

### Phase 4: Dynamic Dashboard Workspace

The frontend interface translates complex analytics into Procurement KPIs.

*   **Technology:** Streamlit or Dash (Python), visualized with Plotly.
*   **Core UI Components:**
    1.  **Executive Summary:** Top-line weighted Risk Score, ANAF status, ONRC insolvency check.
    2.  **Agentic Memory Warning Panel:** High-visibility alerts triggered by Semantic Similarity to past failures.
    3.  **Quality Radar:** Plotly timeline of eMAG product sentiment analysis mapping defect reports.
    4.  **Drill-Down News Feed:** High-impact, verified GNews signals with LLM-generated one-sentence summaries of the business implication.

---

## 3. Recommended Tech Stack
*   **Backend/Orchestration:** Python (FastAPI or Flask), LangGraph for agent orchestration.
*   **AI/NLP:** HuggingFace `transformers` (BERT/RoBERTa), `nltk`/`spacy`, OpenAI API or local LLM for summaries.
*   **Data Ingestion:** `requests`, `BeautifulSoup`, `gnews` python client.
*   **Databases:** PostgreSQL (relational holding), ChromaDB or FAISS (vector holding for RAG).
*   **Frontend:** Streamlit.