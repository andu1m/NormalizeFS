# Supplier Risk Platform Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an AI-driven supplier risk intelligence platform that programmatically extracts data from global registries (e.g., ANAF), financial APIs (TwelveData), and news aggregators (GNews) to calculate multi-dimensional risk scores and perform semantic change detection.

**Architecture:** A Python-based backend utilizing a clean architecture pattern with independent data ingestion connectors, an AI processing layer using LangGraph for agent control and HuggingFace for sentiment/NLP, and a Streamlit frontend for dynamic visualization.

**Tech Stack:** Python 3.11, FastAPI, `requests`, `pytest`, `gnews`, Scikit-learn (for Altman Z-Score calculation/TF-IDF), LangGraph, ChromaDB, Streamlit.

---

### Task 1: Core Domain Models

**Files:**
- Create: `src/domain/models.py`
- Modify: (None)
- Test: `tests/domain/test_models.py`

**Step 1: Write the failing test**

```python
# tests/domain/test_models.py
from src.domain.models import Supplier, RiskScore

def test_supplier_initialization():
    supplier = Supplier(id="123", name="Test Corp", cui="RO123456")
    assert supplier.name == "Test Corp"
    assert supplier.cui == "RO123456"

def test_risk_score_aggregation():
    score = RiskScore(financial=0.8, operational=0.5, reputational=0.2, compliance=0.1)
    assert score.aggregated == 1.6
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/domain/test_models.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'src'"

**Step 3: Write minimal implementation**

```python
# src/domain/models.py
from dataclasses import dataclass
from typing import Optional

@dataclass
class Supplier:
    id: str
    name: str
    cui: Optional[str] = None

@dataclass
class RiskScore:
    financial: float
    operational: float
    reputational: float
    compliance: float

    @property
    def aggregated(self) -> float:
        return self.financial + self.operational + self.reputational + self.compliance
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/domain/test_models.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/domain/test_models.py src/domain/models.py
git commit -m "feat(domain): add core Supplier and RiskScore domain models"
```

---

### Task 2: ANAF API Connector (Romanian Registry)

**Files:**
- Create: `src/connectors/anaf.py`
- Modify: (None)
- Test: `tests/connectors/test_anaf.py`

**Step 1: Write the failing test**

```python
# tests/connectors/test_anaf.py
import pytest
from unittest.mock import patch
from src.connectors.anaf import AnafConnector

@patch('src.connectors.anaf.requests.post')
def test_fetch_company_data(mock_post):
    mock_post.return_value.status_code = 200
    mock_post.return_value.json.return_value = {
        "found": [{"cui": 123456, "denumire": "TEST SRL", "stare_inregistrare": "INREGISTRAT"}]
    }
    
    connector = AnafConnector()
    result = connector.get_company_info("123456")
    
    assert result["name"] == "TEST SRL"
    assert result["is_active"] is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_anaf.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'src.connectors'"

**Step 3: Write minimal implementation**

```python
# src/connectors/anaf.py
import requests

class AnafConnector:
    BASE_URL = "https://webservicesp.anaf.ro/PlatitorTvaRest/api/v8/ws/tva"

    def get_company_info(self, cui: str) -> dict:
        payload = [{"cui": cui, "data": "2026-04-04"}]
        response = requests.post(self.BASE_URL, json=payload, headers={"Content-Type": "application/json"})
        response.raise_for_status()
        
        data = response.json()
        if not data.get("found"):
            return {"name": "Unknown", "is_active": False}
            
        company = data["found"][0]
        return {
            "name": company.get("denumire", "Unknown"),
            "is_active": company.get("stare_inregistrare", "") == "INREGISTRAT"
        }
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_anaf.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/connectors/test_anaf.py src/connectors/anaf.py
git commit -m "feat(connectors): add basic ANAF API connector for Romanian entities"
```

---

### Task 3: GNews Risk Signal Fetcher

**Files:**
- Create: `src/intelligence/gnews_fetcher.py`
- Modify: (None)
- Test: `tests/intelligence/test_gnews_fetcher.py`

**Step 1: Write the failing test**

```python
# tests/intelligence/test_gnews_fetcher.py
from unittest.mock import patch
from src.intelligence.gnews_fetcher import NewsSignalFetcher

@patch('src.intelligence.gnews_fetcher.requests.get')
def test_fetch_risk_signals(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {
        "articles": [{"title": "Supplier Strike Delays Output", "content": "Workers on strike..."}]
    }
    
    fetcher = NewsSignalFetcher(api_key="fake")
    signals = fetcher.fetch_signals(supplier_name="Acme Corp")
    
    assert len(signals) == 1
    assert "Strike" in signals[0]["title"]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/intelligence/test_gnews_fetcher.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/intelligence/gnews_fetcher.py
import requests

class NewsSignalFetcher:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://gnews.io/api/v4/search"

    def fetch_signals(self, supplier_name: str) -> list[dict]:
        query = f'"{supplier_name}" AND (strike OR lawsuit OR shortage OR scandal)'
        params = {
            "q": query,
            "lang": "en",
            "apikey": self.api_key
        }
        
        response = requests.get(self.base_url, params=params)
        response.raise_for_status()
        
        data = response.json()
        return data.get("articles", [])
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/intelligence/test_gnews_fetcher.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/intelligence/test_gnews_fetcher.py src/intelligence/gnews_fetcher.py
git commit -m "feat(intelligence): add GNews API integration for risk signal monitoring"
```

---

### Task 4: Financial Risk Calculator (Altman Z-Score)

**Files:**
- Create: `src/intelligence/financial_risk.py`
- Modify: (None)
- Test: `tests/intelligence/test_financial_risk.py`

**Step 1: Write the failing test**

```python
# tests/intelligence/test_financial_risk.py
from src.intelligence.financial_risk import calculate_altman_z

def test_high_distress_z_score():
    # A score clearly below 1.8 indicates distress
    z_score = calculate_altman_z(
        working_capital_to_assets=0.1,
        retained_earnings_to_assets=0.1,
        ebit_to_assets=0.05,
        market_equity_to_liabilities=0.5,
        sales_to_assets=0.8
    )
    assert z_score < 1.8

def test_safe_z_score():
    z_score = calculate_altman_z(
        working_capital_to_assets=0.5,
        retained_earnings_to_assets=0.5,
        ebit_to_assets=0.2,
        market_equity_to_liabilities=2.0,
        sales_to_assets=1.5
    )
    assert z_score > 3.0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/intelligence/test_financial_risk.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/intelligence/financial_risk.py

def calculate_altman_z(
    working_capital_to_assets: float,
    retained_earnings_to_assets: float,
    ebit_to_assets: float,
    market_equity_to_liabilities: float,
    sales_to_assets: float,
) -> float:
    """Calculates standard Altman Z-score predicting corporate bankruptcy."""
    return (
        1.2 * working_capital_to_assets +
        1.4 * retained_earnings_to_assets +
        3.3 * ebit_to_assets +
        0.6 * market_equity_to_liabilities +
        1.0 * sales_to_assets
    )
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/intelligence/test_financial_risk.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/intelligence/test_financial_risk.py src/intelligence/financial_risk.py
git commit -m "feat(intelligence): implement Altman Z-score calculator for financial risk"
```
