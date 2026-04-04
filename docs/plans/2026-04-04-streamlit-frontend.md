# Streamlit Frontend Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a two-section Streamlit app — an AI-powered chatbot and a KPI analytics dashboard — that loads all 91 suppliers from the Excel sheet and presents multi-dimensional risk intelligence to a non-technical procurement buyer.

**Architecture:** Multi-page Streamlit app. A shared data layer parses the Excel and generates risk profiles. The dashboard visualises these as KPI cards, a world map, radar charts, and a filterable supplier table. The chatbot uses the Claude API to answer natural-language questions about any supplier.

**Tech Stack:** `streamlit`, `pandas`, `openpyxl`, `plotly`, `anthropic`, `streamlit` built-in `st.chat_message`.

---

### Task 1: Supplier Data Loader

**Files:**
- Create: `src/data/loader.py`
- Test: `tests/data/test_loader.py`

**Step 1: Write the failing test**

```python
# tests/data/test_loader.py
import pytest
from src.data.loader import load_suppliers

def test_loads_all_suppliers():
    suppliers = load_suppliers()
    assert len(suppliers) == 91

def test_supplier_has_required_fields():
    suppliers = load_suppliers()
    first = suppliers[0]
    assert "supplier_name" in first
    assert "country" in first
    assert "parent_name" in first
    assert "city" in first

def test_no_null_supplier_names():
    suppliers = load_suppliers()
    assert all(s["supplier_name"] for s in suppliers)
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/data/test_loader.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.data'`

**Step 3: Write minimal implementation**

```python
# src/data/loader.py
import pandas as pd
from pathlib import Path

_EXCEL_PATH = Path(__file__).parent.parent.parent / "Supplier Dataset" / "Sample supplier list.xlsx"

def load_suppliers() -> list[dict]:
    df = pd.read_excel(_EXCEL_PATH, engine="openpyxl")
    df.columns = ["parent_name", "supplier_name", "street", "city", "country", "country_code"]
    df = df.dropna(subset=["supplier_name"])
    return df.to_dict(orient="records")
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/data/test_loader.py -v`
Expected: PASS

> **Note:** If column count differs, adjust the column rename list to match actual headers. Run `pd.read_excel(...).columns.tolist()` to inspect.

**Step 5: Install deps and confirm**

```bash
pip install pandas openpyxl
```

---

### Task 2: Risk Profile Generator

**Files:**
- Create: `src/data/risk_profiles.py`
- Test: `tests/data/test_risk_profiles.py`

**Step 1: Write the failing test**

```python
# tests/data/test_risk_profiles.py
from src.data.risk_profiles import generate_risk_profile

def test_profile_has_all_dimensions():
    profile = generate_risk_profile({"supplier_name": "Acme", "country": "DE"})
    for key in ("financial", "operational", "reputational", "compliance", "aggregated"):
        assert key in profile

def test_scores_in_valid_range():
    profile = generate_risk_profile({"supplier_name": "Acme", "country": "US"})
    for key in ("financial", "operational", "reputational", "compliance"):
        assert 0.0 <= profile[key] <= 1.0

def test_high_risk_countries_score_higher():
    low_risk = generate_risk_profile({"supplier_name": "X", "country": "DE"})
    high_risk = generate_risk_profile({"supplier_name": "X", "country": "CN"})
    assert high_risk["aggregated"] >= low_risk["aggregated"]
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/data/test_risk_profiles.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/data/risk_profiles.py
import hashlib

# Country-level base risk multipliers (geo/compliance risk proxy)
_COUNTRY_RISK = {
    "DE": 0.10, "FR": 0.12, "CH": 0.10, "AT": 0.11, "BE": 0.11,
    "US": 0.15, "CA": 0.14, "GB": 0.13,
    "IT": 0.20, "ES": 0.20, "GR": 0.25, "PL": 0.22, "CZ": 0.21,
    "RO": 0.28, "HU": 0.26,
    "CN": 0.45, "IN": 0.38, "PH": 0.40,
    "MX": 0.35, "BR": 0.36, "AR": 0.38, "CL": 0.30, "CO": 0.37,
    "SA": 0.42, "EG": 0.44, "PA": 0.39,
    "SG": 0.12,
}
_DEFAULT_RISK = 0.30


def _deterministic_float(seed: str, lo: float, hi: float) -> float:
    """Reproducible pseudo-random float in [lo, hi] derived from a string seed."""
    digest = int(hashlib.md5(seed.encode()).hexdigest(), 16)
    return lo + (digest % 10000) / 10000 * (hi - lo)


def generate_risk_profile(supplier: dict) -> dict:
    name = supplier.get("supplier_name", "")
    country = supplier.get("country", "")
    base = _COUNTRY_RISK.get(country, _DEFAULT_RISK)

    financial = round(min(1.0, _deterministic_float(name + "fin", base * 0.5, base * 1.8)), 3)
    operational = round(min(1.0, _deterministic_float(name + "ops", base * 0.4, base * 1.6)), 3)
    reputational = round(min(1.0, _deterministic_float(name + "rep", base * 0.3, base * 1.5)), 3)
    compliance = round(min(1.0, _deterministic_float(name + "cmp", base * 0.2, base * 1.4)), 3)
    aggregated = round((financial * 0.30 + operational * 0.25 + reputational * 0.20 + compliance * 0.25), 3)

    return {
        "financial": financial,
        "operational": operational,
        "reputational": reputational,
        "compliance": compliance,
        "aggregated": aggregated,
    }
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/data/test_risk_profiles.py -v`
Expected: PASS

---

### Task 3: Streamlit App Skeleton + Shared State

**Files:**
- Create: `app.py` (entry point)
- Create: `pages/1_Dashboard.py`
- Create: `pages/2_Suppliers.py`
- Create: `pages/3_Chatbot.py`
- Create: `src/data/cache.py` (cached loader shared across pages)
- Test: (manual — run `streamlit run app.py` and confirm three pages load)

**Step 3: Write implementation**

```python
# src/data/cache.py
import streamlit as st
from src.data.loader import load_suppliers
from src.data.risk_profiles import generate_risk_profile

@st.cache_data
def get_enriched_suppliers() -> list[dict]:
    suppliers = load_suppliers()
    for s in suppliers:
        s["risk"] = generate_risk_profile(s)
    return suppliers
```

```python
# app.py
import streamlit as st

st.set_page_config(
    page_title="Supplier Risk Intelligence",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🔍 Supplier Risk Intelligence Platform")
st.markdown(
    """
    Welcome! Use the sidebar to navigate:

    - **Dashboard** — Executive KPI summary across all suppliers
    - **Suppliers** — Browse, filter, and drill into any supplier
    - **Chatbot** — Ask plain-English questions about any supplier
    """
)
```

**Step 4: Verify manually**

Run: `streamlit run app.py`
Expected: Home page loads with sidebar showing three pages.

---

### Task 4: KPI Dashboard Page

**Files:**
- Modify: `pages/1_Dashboard.py`
- Test: (manual visual verification + `python -m pytest tests/data/` still green)

**Step 3: Write implementation**

```python
# pages/1_Dashboard.py
import streamlit as st
import plotly.express as px
import pandas as pd
from src.data.cache import get_enriched_suppliers

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
st.title("📊 Supplier Risk Dashboard")

suppliers = get_enriched_suppliers()
df = pd.DataFrame([
    {
        "Supplier": s["supplier_name"],
        "Parent": s["parent_name"],
        "Country": s["country"],
        "City": s["city"],
        "Financial Risk": s["risk"]["financial"],
        "Operational Risk": s["risk"]["operational"],
        "Reputational Risk": s["risk"]["reputational"],
        "Compliance Risk": s["risk"]["compliance"],
        "Overall Risk": s["risk"]["aggregated"],
    }
    for s in suppliers
])

# ── KPI Cards ──────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
avg = df["Overall Risk"].mean()
high_risk_count = (df["Overall Risk"] > 0.4).sum()
countries = df["Country"].nunique()
total = len(df)

col1.metric("Total Suppliers", total)
col2.metric("Countries", countries)
col3.metric("Avg Risk Score", f"{avg:.2f}")
col4.metric("High-Risk Suppliers", int(high_risk_count),
            delta=f"{high_risk_count/total*100:.0f}% of portfolio",
            delta_color="inverse")

st.divider()

# ── World Map ───────────────────────────────────────────────
st.subheader("Geographic Risk Exposure")
country_df = df.groupby("Country").agg(
    count=("Supplier", "count"),
    avg_risk=("Overall Risk", "mean")
).reset_index()
fig_map = px.choropleth(
    country_df,
    locations="Country",
    locationmode="ISO-3166-1 alpha-2" if False else "ISO-3",
    color="avg_risk",
    hover_name="Country",
    hover_data={"count": True, "avg_risk": ":.2f"},
    color_continuous_scale=["#2ecc71", "#f39c12", "#e74c3c"],
    range_color=(0, 0.6),
    labels={"avg_risk": "Avg Risk", "count": "# Suppliers"},
    title="Average Risk Score by Country",
)
# Use alpha-2 codes directly with country_map scope
fig_map2 = px.choropleth(
    country_df,
    locations="Country",
    locationmode="ISO-3166-1 alpha-2",
    color="avg_risk",
    hover_name="Country",
    hover_data={"count": True, "avg_risk": ":.2f"},
    color_continuous_scale=["#2ecc71", "#f39c12", "#e74c3c"],
    range_color=(0, 0.6),
    labels={"avg_risk": "Avg Risk Score", "count": "Suppliers"},
)
fig_map2.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
st.plotly_chart(fig_map2, use_container_width=True)

st.divider()

# ── Risk Distribution + Top 10 ───────────────────────────────
left, right = st.columns(2)

with left:
    st.subheader("Risk Score Distribution")
    fig_hist = px.histogram(
        df, x="Overall Risk", nbins=20,
        color_discrete_sequence=["#3498db"],
        labels={"Overall Risk": "Overall Risk Score", "count": "Suppliers"},
    )
    fig_hist.add_vline(x=0.4, line_dash="dash", line_color="#e74c3c",
                       annotation_text="High-Risk Threshold")
    st.plotly_chart(fig_hist, use_container_width=True)

with right:
    st.subheader("Top 10 Highest-Risk Suppliers")
    top10 = df.nlargest(10, "Overall Risk")[["Supplier", "Country", "Overall Risk"]]
    fig_bar = px.bar(
        top10.sort_values("Overall Risk"),
        x="Overall Risk", y="Supplier",
        orientation="h",
        color="Overall Risk",
        color_continuous_scale=["#f39c12", "#e74c3c"],
        labels={"Overall Risk": "Risk Score"},
    )
    fig_bar.update_layout(showlegend=False)
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# ── Dimension Breakdown ──────────────────────────────────────
st.subheader("Risk Dimension Breakdown Across Portfolio")
dim_means = {
    "Financial (30%)": df["Financial Risk"].mean(),
    "Compliance (25%)": df["Compliance Risk"].mean(),
    "Operational (25%)": df["Operational Risk"].mean(),
    "Reputational (20%)": df["Reputational Risk"].mean(),
}
fig_radar = px.bar(
    x=list(dim_means.keys()),
    y=list(dim_means.values()),
    color=list(dim_means.values()),
    color_continuous_scale=["#2ecc71", "#e74c3c"],
    labels={"x": "Dimension", "y": "Average Score"},
    range_y=[0, 1],
)
st.plotly_chart(fig_radar, use_container_width=True)
```

**Step 4: Verify manually**

Run: `streamlit run app.py`, navigate to Dashboard.
Expected: 4 KPI cards, world map, histogram, top-10 bar chart, dimension breakdown all render without errors.

---

### Task 5: Supplier Directory Page

**Files:**
- Modify: `pages/2_Suppliers.py`

**Step 3: Write implementation**

```python
# pages/2_Suppliers.py
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from src.data.cache import get_enriched_suppliers

st.set_page_config(page_title="Suppliers", page_icon="🏭", layout="wide")
st.title("🏭 Supplier Directory")

suppliers = get_enriched_suppliers()
df = pd.DataFrame([
    {
        "Supplier": s["supplier_name"],
        "Parent": s["parent_name"],
        "City": s["city"],
        "Country": s["country"],
        "Financial": s["risk"]["financial"],
        "Operational": s["risk"]["operational"],
        "Reputational": s["risk"]["reputational"],
        "Compliance": s["risk"]["compliance"],
        "Overall Risk": s["risk"]["aggregated"],
    }
    for s in suppliers
])

# ── Filters ─────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")
    countries = ["All"] + sorted(df["Country"].unique().tolist())
    sel_country = st.selectbox("Country", countries)
    risk_range = st.slider("Overall Risk Range", 0.0, 1.0, (0.0, 1.0), 0.01)
    search = st.text_input("Search supplier name")

filtered = df.copy()
if sel_country != "All":
    filtered = filtered[filtered["Country"] == sel_country]
filtered = filtered[
    (filtered["Overall Risk"] >= risk_range[0]) &
    (filtered["Overall Risk"] <= risk_range[1])
]
if search:
    filtered = filtered[filtered["Supplier"].str.contains(search, case=False)]

st.caption(f"Showing {len(filtered)} of {len(df)} suppliers")

# ── Table with colour-coded risk ────────────────────────────
def _risk_colour(val: float) -> str:
    if val < 0.25:
        return "background-color: #d4efdf"    # green
    elif val < 0.40:
        return "background-color: #fef9e7"    # amber
    return "background-color: #fadbd8"        # red

styled = (
    filtered.style
    .applymap(_risk_colour, subset=["Financial", "Operational", "Reputational", "Compliance", "Overall Risk"])
    .format({"Financial": "{:.2f}", "Operational": "{:.2f}",
             "Reputational": "{:.2f}", "Compliance": "{:.2f}", "Overall Risk": "{:.2f}"})
)
st.dataframe(styled, use_container_width=True, height=420)

st.divider()

# ── Supplier Detail Drill-Down ───────────────────────────────
st.subheader("Supplier Detail")
sel_name = st.selectbox("Select a supplier to inspect", filtered["Supplier"].tolist())
row = filtered[filtered["Supplier"] == sel_name].iloc[0]

dcol1, dcol2 = st.columns([1, 2])
with dcol1:
    st.markdown(f"**{row['Supplier']}**")
    st.markdown(f"Parent: {row['Parent']}")
    st.markdown(f"Location: {row['City']}, {row['Country']}")

    overall = row["Overall Risk"]
    colour = "🟢" if overall < 0.25 else "🟡" if overall < 0.40 else "🔴"
    label = "Low" if overall < 0.25 else "Medium" if overall < 0.40 else "High"
    st.markdown(f"**Overall Risk:** {colour} **{label}** ({overall:.2f})")

with dcol2:
    # Radar chart
    dims = ["Financial", "Operational", "Reputational", "Compliance"]
    vals = [row[d] for d in dims] + [row["Financial"]]  # close loop
    cats = dims + [dims[0]]

    fig = go.Figure(go.Scatterpolar(
        r=vals, theta=cats,
        fill="toself",
        line_color="#3498db",
        fillcolor="rgba(52, 152, 219, 0.25)",
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
        showlegend=False,
        height=320,
        margin=dict(t=20, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)
```

**Step 4: Verify manually**

Navigate to Suppliers page. Confirm: filter sidebar works, table rows are colour-coded green/amber/red, selecting a supplier shows the radar chart and detail card.

---

### Task 6: AI Chatbot Page

**Files:**
- Modify: `pages/3_Chatbot.py`
- Install: `pip install anthropic`

The chatbot receives user questions, builds a context string from the enriched supplier list, and calls Claude to answer in plain English.

**Step 3: Write implementation**

```python
# pages/3_Chatbot.py
import os
import streamlit as st
from anthropic import Anthropic
from src.data.cache import get_enriched_suppliers

st.set_page_config(page_title="Chatbot", page_icon="🤖", layout="wide")
st.title("🤖 Supplier Risk Assistant")
st.caption("Ask me anything about the suppliers in your portfolio.")

# ── API key ─────────────────────────────────────────────────
api_key = os.environ.get("ANTHROPIC_API_KEY") or st.secrets.get("ANTHROPIC_API_KEY", "")
if not api_key:
    st.warning("Set ANTHROPIC_API_KEY as an environment variable to enable the chatbot.")
    st.stop()

client = Anthropic(api_key=api_key)

# ── Build supplier context (once, cached) ───────────────────
@st.cache_data
def _build_context() -> str:
    suppliers = get_enriched_suppliers()
    lines = ["SUPPLIER PORTFOLIO — 91 entries\n"]
    for s in suppliers:
        r = s["risk"]
        label = "HIGH" if r["aggregated"] > 0.4 else "MEDIUM" if r["aggregated"] > 0.25 else "LOW"
        lines.append(
            f"- {s['supplier_name']} | Parent: {s['parent_name']} | "
            f"{s['city']}, {s['country']} | "
            f"Risk: {label} ({r['aggregated']:.2f}) — "
            f"Financial {r['financial']:.2f} / Operational {r['operational']:.2f} / "
            f"Reputational {r['reputational']:.2f} / Compliance {r['compliance']:.2f}"
        )
    return "\n".join(lines)

SYSTEM_PROMPT = f"""You are a procurement risk analyst assistant for a large FMCG company.
You have access to the following supplier portfolio data:

{_build_context()}

When answering:
- Be concise and direct. Target non-technical procurement buyers.
- Highlight specific supplier names, countries, and risk scores when relevant.
- Use plain language — avoid jargon. Translate scores into plain words (low/medium/high).
- If asked about a supplier not in the list, say so clearly.
- Format lists as bullet points for readability.
"""

# ── Chat history ────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ── Input ────────────────────────────────────────────────────
if prompt := st.chat_input("e.g. Which suppliers in China have high compliance risk?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analysing..."):
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=st.session_state.messages,
            )
            reply = response.content[0].text

        st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})

# ── Suggested questions ──────────────────────────────────────
if not st.session_state.messages:
    st.markdown("**Try asking:**")
    suggestions = [
        "Which suppliers have the highest overall risk?",
        "Show me all high-risk suppliers in China.",
        "Are there any European suppliers with compliance concerns?",
        "Which parent companies have the most at-risk supply base?",
        "Compare financial risk between US and German suppliers.",
    ]
    for s in suggestions:
        if st.button(s, key=s):
            st.session_state.messages.append({"role": "user", "content": s})
            st.rerun()
```

**Step 4: Verify manually**

Set `ANTHROPIC_API_KEY` env var and run `streamlit run app.py`. Navigate to Chatbot. Confirm:
- Suggested questions appear when chat is empty
- Asking a question returns a relevant plain-English answer
- Chat history persists across turns

---

### Task 7: Install all deps + requirements.txt

**Step 3: Write implementation**

```bash
pip install streamlit pandas openpyxl plotly anthropic
```

Create `requirements.txt`:
```
streamlit>=1.32
pandas>=2.2
openpyxl>=3.1
plotly>=5.20
anthropic>=0.25
requests>=2.31
pytest>=9.0
```

**Step 4: Verify**

Run: `python -m pytest tests/ -v`
Expected: All 7 existing tests still pass. Then `streamlit run app.py` loads all three pages.
