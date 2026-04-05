"""
Pipeline orchestrator — chains data ingestion, classification, aggregation,
and change detection into a single SupplierReport per supplier.

Data flow per supplier:
  1. Fetch news from Google News RSS (cached 24h on disk)
  2. Classify each article into Signals (keyword + LLM)
  3. Check OpenSanctions database
  4. Fetch financial data via yfinance (if ticker exists)
  5. Load previous snapshot for change detection
  6. Aggregate into RiskProfile (6 dimensions + overall)
  7. Detect changes vs previous run
  8. Save new snapshot
  9. Assemble SupplierReport
"""
import os
import concurrent.futures
from datetime import datetime, timezone
from src.data.loader import load_suppliers
from src.data.sanctions import check_sanctions
from src.connectors.gnews import GNewsConnector, GNewsRateLimitError
from src.connectors.twelvedata import TwelveDataConnector, resolve_ticker
from src.connectors.sap import SapConnector
from src.data.supplier_categories import get_category, get_category_risk_keywords
from src.intelligence.signal_classifier import classify
from src.intelligence.llm_classifier import llm_classify
from src.intelligence.risk_aggregator import aggregate
from src.intelligence.change_detector import load_previous_profile, save_profile, detect_changes
from src.domain.models import SupplierReport, Signal, FinancialMetrics, FilteredArticle
from src.connectors.contact_scraper import ContactScraper
from src.db import supabase_client

_EXCHANGE_RATES_TO_EUR = {
    "USD": 0.92,
    "GBP": 1.17,
    "CHF": 1.03,
    "SEK": 0.088,
    "JPY": 0.006,
    "EUR": 1.0,
    "CAD": 0.68,
    "AUD": 0.61
}

# Only suppliers with known tickers get Altman Z-Score financial analysis.
# Private companies rely solely on news signals for financial scoring.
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

import re as _re
_LEGAL_SUFFIX_RE = _re.compile(
    r'\b(?:SAS|SARL|SRL|SC|S\.R\.O\.?|SRO|SP\.?\s*Z\.?\s*O\.?\s*O\.?|SPZOO|'
    r'GMBH|LLP|LLC|INC\.?|CORP\.?|LTD\.?|SA|NV|KFT|AS|KG|SPA|AG|AB|PLC|'
    r'SPOL\.?\s*S\.?\s*R\.?\s*O\.?|S\.P\.A\.?)\s*$',
    _re.IGNORECASE
)


def _build_query_variants(supplier_name: str, parent_name: str) -> list[tuple[str, str]]:
    """
    Build an ordered list of (level_label, query_string) for the GNews cascade.

    Levels:
      L1: Exact phrase match  — '"MARKEM IMAJE SAS"'
      L2: Strip legal suffix  — 'MARKEM IMAJE'
      L3: Parent company name — 'Markem-Imaje'
      L4: First 2 significant words — 'Markem Imaje'
    """
    variants: list[tuple[str, str]] = []
    seen: set[str] = set()

    def _add(label: str, query: str) -> None:
        q = query.strip()
        if len(q) < 4:
            return
        key = q.lower()
        if key in seen:
            return
        seen.add(key)
        variants.append((label, q))

    # L1 — exact phrase (quoted)
    _add("L1-exact", f'"{supplier_name}"')

    # L2 — strip legal suffix and trailing '&'
    stripped = _LEGAL_SUFFIX_RE.sub('', supplier_name).strip().rstrip('&').strip()
    if stripped.lower() != supplier_name.lower():
        _add("L2-no-suffix", stripped)

    # L3 — parent company name
    if parent_name:
        _add("L3-parent", parent_name)

    # L4 — first 2 significant words (skip 1-char tokens)
    words = [w for w in supplier_name.split() if len(w) > 1]
    if len(words) >= 2:
        _add("L4-short", " ".join(words[:2]))

    return variants


def _load_cached_articles(supplier_id: str) -> list[dict] | None:
    """
    Load cached GNews articles from Supabase.
    TTL policy:
      - Articles found → 24h (stable news doesn't change fast)
      - Empty results  →  2h (retry the cascade sooner)
    Falls back to None on any error (treated as a cache miss).
    """
    entry = supabase_client.gnews_cache_get(supplier_id)
    if entry is None:
        return None
    articles, fetched_at = entry
    age_hours = (datetime.now(timezone.utc) - fetched_at).total_seconds() / 3600
    ttl = 24 if articles else 2  # shorter TTL for empty results
    if age_hours > ttl:
        return None  # Stale — will be refreshed
    return articles


def _save_cached_articles(supplier_id: str, articles: list[dict]) -> None:
    """Persist GNews articles to Supabase cache."""
    supabase_client.gnews_cache_set(supplier_id, articles)


def _process_supplier(
    idx: int,
    sup: dict,
    total: int,
    gnews: GNewsConnector,
    td: TwelveDataConnector,
    sap: SapConnector,
    supplier_id_override: str | None = None,
) -> SupplierReport:
    """
    Process a single supplier through the full pipeline.
    Extracted as a function for use in both batch and single-supplier modes.
    supplier_id_override: if set, use this ID instead of generating sup-{idx+1}.
    """
    supplier_id = supplier_id_override or f"sup-{idx + 1}"
    supplier_name = sup.get("supplier_name", "Unknown")
    parent_name = sup.get("parent_name", "")
    country = sup.get("country", "")
    country_name = sup.get("country_name", "")
    city = sup.get("city", "")
    street = sup.get("street", "")
    category = get_category(parent_name or supplier_name)

    print(f"[Pipeline] Processing {idx + 1}/{total}: {supplier_name} (Category: {category})")

    # --- 1. Fetch news articles via query cascade + classify into Signals ---
    signals: list[Signal] = []
    rate_limited = False
    cached = _load_cached_articles(supplier_id)
    if cached is not None:
        all_articles = cached
    else:
        all_articles = []
        query_variants = _build_query_variants(supplier_name, parent_name)
        winning_query: str | None = None

        for level, query in query_variants:
            try:
                general_articles = gnews.fetch_articles(supplier_name, max_results=15, query_override=query)
            except GNewsRateLimitError:
                print(f"  [GNews] Rate-limited at {level} for {supplier_name}")
                rate_limited = True
                break

            if not general_articles:
                print(f"  [GNews] {level} returned 0 articles for '{query}' — trying next level")
                continue

            # Found articles — also fetch risk-targeted articles with the same query term
            winning_query = query
            try:
                risk_articles = gnews.fetch_risk_articles(
                    supplier_name, max_results=10, category=category,
                    query_term_override=winning_query,
                )
            except GNewsRateLimitError:
                risk_articles = []
                rate_limited = True  # partial success — keep general articles

            # Merge and deduplicate by URL
            seen_urls: set[str] = {a["url"] for a in general_articles}
            for art in risk_articles:
                if art["url"] not in seen_urls:
                    general_articles.append(art)
                    seen_urls.add(art["url"])

            all_articles = general_articles
            print(f"  [GNews] {level} found {len(all_articles)} articles for '{query}'")
            break

        # Cache policy:
        #   - Articles found  → cache (24h TTL in loader)
        #   - Empty, no rate-limit → cache empty [] (2h TTL in loader)
        #   - Rate-limited     → don't cache (retry next run immediately)
        if all_articles:
            _save_cached_articles(supplier_id, all_articles)
        elif not rate_limited:
            _save_cached_articles(supplier_id, [])

    filtered_articles: list[FilteredArticle] = []

    for article in all_articles:
        # Keyword classifier returns a list — one Signal per matched category
        keyword_signals = classify(article, supplier_id, category)

        # Fall back to LLM only when the keyword classifier found nothing at all.
        # If keyword signals exist (even with low confidence), use them — they
        # represent real keyword hits and should not be silently dropped.
        best_relevance = max((s.relevanceScore for s in keyword_signals), default=0.0)
        if not keyword_signals:
            llm_sig = llm_classify(article, supplier_id, category)
            if llm_sig:
                signals.append(llm_sig)
                continue
            # No keyword match and LLM also found nothing — genuine noise
            filtered_articles.append(FilteredArticle(
                title=article.get("title", "")[:200],
                source=article.get("sourceName", "Unknown"),
                url=article.get("url", ""),
                date=article.get("publishedAt", ""),
                filterReason="No risk keywords matched — article appears unrelated to supplier risk",
            ))
            continue
        elif best_relevance < 0.5:
            # Weak keyword match — try LLM to see if it can do better,
            # but always fall through to keyword signals if LLM returns nothing.
            llm_sig = llm_classify(article, supplier_id, category)
            if llm_sig:
                signals.append(llm_sig)
                continue
            # LLM also uncertain — keep keyword signals with their current score

        signals.extend(keyword_signals)

    # --- 2. Check OpenSanctions ---
    sanctions_hits = check_sanctions(supplier_name)

    # --- 3. Fetch financial data via yfinance ---
    altman_z: float | None = None
    financial_metrics: FinancialMetrics | None = None
    ticker = _TICKER_MAP.get(supplier_name.upper()) or _TICKER_MAP.get((parent_name or "").upper())
    if not ticker:
        ticker = resolve_ticker(supplier_name)
    if ticker:
        try:
            financials = td.get_financials(ticker)

            if financials:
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
                    # If ta or tl is 0, altman_z stays None → aggregator handles gracefully
                    
                    currency = financials.get("currency", "USD").upper()
                    rate = _EXCHANGE_RATES_TO_EUR.get(currency, 0.92)  # default to USD rate
                    financial_metrics = FinancialMetrics(
                        ticker=ticker,
                        currency="EUR",
                        price=float(financials.get("price", 0)) * rate,
                        change=float(financials.get("change", 0)),
                        market_cap=sc_mc * rate,
                        total_revenue=tr * rate,
                        ebit=ebit * rate,
                        total_assets=ta * rate,
                        total_liabilities=tl * rate,
                    )
                except (ValueError, TypeError) as e:
                    print(f"  [yfinance] Error computing Z-score for {ticker}: {e}")
        except Exception as e:
            print(f"  [yfinance] Error for {ticker}: {e}")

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
        news_fetch_failed=rate_limited,
    )

    # --- 6. Detect changes ---
    changes = detect_changes(supplier_id, prev_profile, risk_profile)

    # --- 7. Save new snapshot ---
    save_profile(supplier_id, risk_profile)

    # --- 8. Fetch contact information (website + phone) ---
    scraper = ContactScraper()
    contact_info = scraper.fetch_contact_data(supplier_name, ticker)

    # --- 9. Assemble SupplierReport ---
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
        filteredArticles=filtered_articles,
        financialMetrics=financial_metrics,
        websiteUrl=contact_info.get("website", ""),
        phone=contact_info.get("phone", ""),
        rateLimited=rate_limited,
    )
    
    # --- 10. SAP Integration PoC Sync ---
    # Trigger SAP Business Partner update with the new risk profile
    sap.push_risk_assessment(report)

    return report


def run_pipeline(max_workers: int = 3) -> list[SupplierReport]:
    """
    Run the full data pipeline for all suppliers in the Excel file.
    Uses ThreadPoolExecutor for parallel processing (up to max_workers at a time).

    max_workers defaults to 3.  Combined with the global 1.5s throttle in the
    GNews connector, this keeps request rate at ~0.7 req/s — well under
    Google's rate-limit threshold.  Cached suppliers process instantly, so
    the parallelism still helps with non-GNews steps (sanctions, yfinance, etc).

    After the parallel pass, any supplier that ended up with 0 articles
    (news_fetch_failed or genuinely empty) is retried sequentially with a short
    delay, so transient 503s don't permanently suppress a supplier's risk profile.

    Returns a list of SupplierReport objects ready for the React frontend.
    """
    gnews = GNewsConnector()
    td = TwelveDataConnector()
    sap = SapConnector()

    raw_suppliers = load_suppliers()
    reports: list[SupplierReport] = []
    total = len(raw_suppliers)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_process_supplier, idx, sup, total, gnews, td, sap): idx
            for idx, sup in enumerate(raw_suppliers)
        }
        for future in concurrent.futures.as_completed(futures):
            try:
                reports.append(future.result())
            except Exception as exc:
                idx = futures[future]
                sup = raw_suppliers[idx]
                print(f"[Pipeline] Supplier {sup.get('supplier_name')} generated an exception: {exc}")

    # Sort by numeric ID for consistent ordering
    reports.sort(key=lambda r: int(r.id.split('-')[1]))

    # Retry pass: suppliers that came back with 0 signals AND no financial data
    # were likely rate-limited.  Re-run them sequentially with a small delay so
    # Google's rate window resets.
    import time as _time
    retry_indices = [
        i for i, r in enumerate(reports)
        if r.rateLimited
    ]
    if retry_indices:
        print(f"\n[Pipeline] Retrying {len(retry_indices)} suppliers with insufficient data (rate-limit recovery)...")
        _time.sleep(5)  # Give Google a moment before the retry burst
        for list_idx, report_idx in enumerate(retry_indices):
            r = reports[report_idx]
            # Extract original supplier index from the report ID (sup-N → N-1)
            try:
                raw_idx = int(r.id.split('-')[1]) - 1
                sup = raw_suppliers[raw_idx]
            except (IndexError, ValueError):
                continue
            print(f"  Retrying {list_idx + 1}/{len(retry_indices)}: {r.name}")
            try:
                retried = _process_supplier(raw_idx, sup, total, gnews, td, sap)
                reports[report_idx] = retried
            except Exception as exc:
                print(f"  [Pipeline] Retry failed for {r.name}: {exc}")
            if list_idx < len(retry_indices) - 1:
                _time.sleep(2)  # Throttle retries

    print(f"\n[Pipeline] Done. {len(reports)} reports generated.")
    return reports


def run_single_supplier(
    supplier_id: str,
    supplier_name: str,
    parent_name: str = "",
    country: str = "",
    country_name: str = "",
    city: str = "",
    street: str = "",
) -> SupplierReport:
    """Run the pipeline for a single supplier (useful for on-demand refresh and ad-hoc analysis)."""
    gnews = GNewsConnector()
    td = TwelveDataConnector()
    sap = SapConnector()

    sup = {
        "supplier_name": supplier_name,
        "parent_name": parent_name,
        "country": country,
        "country_name": country_name,
        "city": city,
        "street": street,
    }

    return _process_supplier(0, sup, 1, gnews, td, sap, supplier_id_override=supplier_id)
