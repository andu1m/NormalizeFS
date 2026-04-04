"""
Pipeline orchestrator — chains data ingestion, classification, aggregation,
and change detection into a single SupplierReport per supplier.

Rate-limit aware: caches GNews results to disk, uses only 1 API call per
supplier, and adds delays between requests to stay within the free tier
(100 requests/day, max 10 articles/request).
"""
import os
import json
import time
from pathlib import Path
from src.data.loader import load_suppliers
from src.data.sanctions import check_sanctions
from src.connectors.gnews import GNewsConnector
from src.connectors.twelvedata import TwelveDataConnector, resolve_ticker
from src.connectors.cityfalcon import fetch_stories
from src.data.supplier_categories import get_category, get_category_risk_keywords
from src.intelligence.signal_classifier import classify
from src.intelligence.llm_classifier import llm_classify
from src.intelligence.financial_risk import calculate_altman_z
from src.intelligence.risk_aggregator import aggregate
from src.intelligence.change_detector import load_previous_profile, save_profile, detect_changes
from src.domain.models import SupplierReport, Signal

# ----- Configuration -----

# GNews free tier: 100 requests/day. We use 1 request per supplier.
# With 91 suppliers, we need 91 requests — fits the daily quota.
# Add a 1-second delay between requests to avoid burst rate limits.
_GNEWS_DELAY_SECONDS = 1.0

# Disk cache for GNews results to avoid burning API quota on restarts
_CACHE_DIR = Path(__file__).parent / "data" / "gnews_cache"

# Optional ticker mapping for demo suppliers (TwelveData needs stock symbols)
_TICKER_MAP: dict[str, str | None] = {
    "MICROSOFT CORP": "MSFT",
    "LINKEDIN CORP": "MSFT",  # Owned by Microsoft
    "BOEING MATERIAL HANDLING CORP": "BA",
    "DELL GMBH": "DELL",
    "INFOSYS LTD": "INFY",
    "INFOSYS BPM LTD": "INFY",
    "PALANTIR TECHNOLOGIES INC": "PLTR",
    "SPOTIFY USA INC": "SPOT",
    "ACCENTURE LLP": "ACN",
    "ACCENTURE AG": "ACN",
    "ACCENTURE SPA": "ACN",
    "SECURITAS AB": "SECU-B.ST",
    "VINCI": "DG.PA",
    "THERMO FISHER SCIENTIFIC INC.": "TMO",
    "AGILENT TECHNOLOGIES, INC.": "A",
    "ERNST & YOUNG LLP": None,
    "ADECCO GROUP AG": "ADEN.SW",
    "RS GROUP PLC": "RS1.L",
}


def _load_cached_articles(supplier_id: str) -> list[dict] | None:
    """Load cached GNews articles from disk if they exist and are < 24h old."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = _CACHE_DIR / f"{supplier_id}.json"
    if not cache_file.exists():
        return None
    try:
        stat = cache_file.stat()
        age_hours = (time.time() - stat.st_mtime) / 3600
        if age_hours > 24:
            return None  # Stale cache
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def _save_cached_articles(supplier_id: str, articles: list[dict]) -> None:
    """Save GNews articles to disk cache."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = _CACHE_DIR / f"{supplier_id}.json"
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(articles, f)


def run_pipeline(
    gnews_api_key: str | None = None,
    twelvedata_api_key: str | None = None,
) -> list[SupplierReport]:
    """
    Run the full data pipeline for all suppliers in the Excel file.
    Returns a list of SupplierReport objects ready for the React frontend.
    """
    # --- Initialize connectors ---
    gnews = GNewsConnector(gnews_api_key)
    td = TwelveDataConnector(twelvedata_api_key)

    # --- Load supplier list from Excel ---
    raw_suppliers = load_suppliers()
    reports: list[SupplierReport] = []
    gnews_calls_made = 0

    for idx, sup in enumerate(raw_suppliers):
        supplier_id = f"sup-{idx + 1}"
        supplier_name = sup.get("supplier_name", "Unknown")
        parent_name = sup.get("parent_name", "")
        country = sup.get("country", "")
        country_name = sup.get("country_name", "")
        city = sup.get("city", "")
        street = sup.get("street", "")
        category = get_category(parent_name or supplier_name)

        print(f"[Pipeline] Processing {idx + 1}/{len(raw_suppliers)}: {supplier_name} (Category: {category})")

        # --- 1. Fetch GNews articles + classify into Signals ---
        signals: list[Signal] = []
        if gnews:
            # Check disk cache first
            cached = _load_cached_articles(supplier_id)
            if cached is not None:
                print(f"  [GNews] Using cached articles ({len(cached)} articles)")
                all_articles = cached
            else:
                # Only make ONE API call per supplier (not two) to conserve quota
                try:
                    if gnews_calls_made > 0:
                        time.sleep(_GNEWS_DELAY_SECONDS)
                    query = f'"{supplier_name}"'
                    articles = gnews.fetch_articles(supplier_name, max_results=10, query_override=query)
                    gnews_calls_made += 1
                    all_articles = articles
                    # Cache to disk
                    _save_cached_articles(supplier_id, all_articles)
                    print(f"  [GNews] Fetched {len(all_articles)} articles (call #{gnews_calls_made})")
                except Exception as e:
                    print(f"  [GNews] Error: {e}")
                    all_articles = []

                # Stop making GNews calls if we're near the daily limit
                if gnews_calls_made >= 95:
                    print(f"  [GNews] Approaching daily limit ({gnews_calls_made}/100). Skipping remaining.")
                    gnews = None  # Disable for remaining suppliers

            for article in all_articles:
                signal = classify(article, supplier_id, category)
                if signal is None or signal.relevanceScore < 0.6:
                    llm_sig = llm_classify(article, supplier_id, category)
                    if llm_sig:
                        signals.append(llm_sig)
                        continue
                if signal is not None:
                    signals.append(signal)

        # --- 2. Check OpenSanctions ---
        sanctions_hits = check_sanctions(supplier_name)
        if sanctions_hits:
            print(f"  [Sanctions] Found {len(sanctions_hits)} matches")

        # --- 3. Fetch TwelveData financial data ---
        altman_z: float | None = None
        ticker = _TICKER_MAP.get(supplier_name.upper()) or _TICKER_MAP.get(parent_name.upper())
        if td and ticker:
            try:
                financials = td.get_financials(ticker)
                
                # Real Altman Z-score or fallback if data is missing
                try:
                    price = float(financials.get("price", 0))
                    change = float(financials.get("change", 0))
                    
                    ca = float(financials.get("current_assets", 0))
                    ta = float(financials.get("total_assets", 0))
                    cl = float(financials.get("current_liabilities", 0))
                    tl = float(financials.get("total_liabilities", 0))
                    re = float(financials.get("retained_earnings", 0))
                    ebit = float(financials.get("ebit", 0))
                    sc_mc = float(financials.get("market_cap", 0))
                    tr = float(financials.get("total_revenue", 0))
                    
                    if ta > 0 and tl > 0:
                        x1 = (ca - cl) / ta
                        x2 = re / ta
                        x3 = ebit / ta
                        x4 = sc_mc / tl
                        x5 = tr / ta
                        altman_z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
                    else:
                        altman_z = 1.81 # Default safe zone boundary
                    
                except (ValueError, TypeError):
                    altman_z = 1.81 # Default safe zone boundary
                    
                print(f"  [yfinance] Financials for {ticker}: {financials.get('price')} (Change: {financials.get('change')}%) -> Z-Score: {altman_z:.2f}")
            except Exception as e:
                print(f"  [yfinance] Error for {ticker}: {e}")
                altman_z = 1.81 # Fallback dummy value

        if altman_z is None:
            try:
                cf_stories = fetch_stories(supplier_name)
                if cf_stories:
                    print(f"  [CityFalcon] Found {len(cf_stories)} financial stories as proxy")
                    for i, st in enumerate(cf_stories[:3]):
                        sentiment = st.get("sentiment", "neutral").lower()
                        sev = "high" if sentiment == "negative" else ("low" if sentiment == "positive" else "medium")
                        sig = Signal(
                            id=f"{supplier_id}-cf-{i}",
                            supplierId=supplier_id,
                            title=st.get("title", "Financial Update"),
                            summary=st.get("description", f"CityFalcon sentiment indicates {sentiment}"),
                            source="CityFalcon",
                            url=st.get("url", ""),
                            date=st.get("publishTime", time.strftime("%Y-%m-%dT%H:%M:%SZ")),
                            relevanceScore=st.get("score", 50) / 100.0,
                            category="financial",
                            severity=sev,
                            epistemic="inference",
                            whyItMatters="Financial market sentiment proxy for non-public data."
                        )
                        signals.append(sig)
            except Exception as e:
                print(f"  [CityFalcon] Error: {e}")

        # --- 4. Load previous snapshot for change detection ---
        prev_profile = load_previous_profile(supplier_id)

        # --- 5. Aggregate into RiskProfile ---
        risk_profile = aggregate(
            signals=signals,
            sanctions_hits=sanctions_hits,
            altman_z=altman_z,
            country=country,
            previous_profile=prev_profile,
            category=category,
        )

        # --- 6. Detect changes ---
        changes = detect_changes(supplier_id, prev_profile, risk_profile)

        # --- 7. Save new snapshot ---
        save_profile(supplier_id, risk_profile)

        # --- 8. Assemble SupplierReport ---
        report = SupplierReport(
            id=supplier_id,
            name=supplier_name,
            parentName=parent_name,
            category=category,
            country=country,
            countryName=country_name,
            city=city,
            street=street,
            riskProfile=risk_profile,
            signals=signals,
            changes=changes,
        )
        reports.append(report)

    print(f"\n[Pipeline] Done. {len(reports)} reports. GNews API calls used: {gnews_calls_made}/100")
    return reports


def run_single_supplier(
    supplier_id: str,
    supplier_name: str,
    parent_name: str = "",
    country: str = "",
    country_name: str = "",
    city: str = "",
    street: str = "",
    gnews_api_key: str | None = None,
    twelvedata_api_key: str | None = None,
) -> SupplierReport:
    """Run the pipeline for a single supplier (useful for on-demand refresh)."""
    gnews = GNewsConnector(gnews_api_key)
    td = TwelveDataConnector(twelvedata_api_key)

    category = get_category(parent_name or supplier_name)

    signals: list[Signal] = []
    try:
        query = f'"{supplier_name}"'
        articles = gnews.fetch_articles(supplier_name, max_results=10, query_override=query)
        for article in articles:
            signal = classify(article, supplier_id, category)
            if signal is None or signal.relevanceScore < 0.6:
                llm_sig = llm_classify(article, supplier_id, category)
                if llm_sig:
                    signals.append(llm_sig)
                    continue
            if signal:
                signals.append(signal)
    except Exception as e:
        print(f"[GNews] Error: {e}")

    sanctions_hits = check_sanctions(supplier_name)

    altman_z = None
    ticker = _TICKER_MAP.get(supplier_name.upper()) or _TICKER_MAP.get(parent_name.upper())
    if td:
        if not ticker:
            ticker = resolve_ticker(supplier_name)
        if ticker:
            try:
                financials = td.get_financials(ticker)
                try:
                    ca = float(financials.get("current_assets", 0))
                    ta = float(financials.get("total_assets", 0))
                    cl = float(financials.get("current_liabilities", 0))
                    tl = float(financials.get("total_liabilities", 0))
                    re = float(financials.get("retained_earnings", 0))
                    ebit = float(financials.get("ebit", 0))
                    sc_mc = float(financials.get("market_cap", 0))
                    tr = float(financials.get("total_revenue", 0))

                    if ta > 0 and tl > 0:
                        x1 = (ca - cl) / ta
                        x2 = re / ta
                        x3 = ebit / ta
                        x4 = sc_mc / tl
                        x5 = tr / ta
                        altman_z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
                    else:
                        altman_z = 1.81
                except (ValueError, TypeError):
                    altman_z = 1.81
            except Exception as e:
                print(f"[yfinance] Error for {ticker}: {e}")
                altman_z = 1.81

    prev_profile = load_previous_profile(supplier_id)
    risk_profile = aggregate(signals, sanctions_hits, altman_z, country, prev_profile, category=category)
    changes = detect_changes(supplier_id, prev_profile, risk_profile)
    save_profile(supplier_id, risk_profile)

    return SupplierReport(
        id=supplier_id,
        name=supplier_name,
        parentName=parent_name,
        category=category,
        country=country,
        countryName=country_name,
        city=city,
        street=street,
        riskProfile=risk_profile,
        signals=signals,
        changes=changes,
    )
