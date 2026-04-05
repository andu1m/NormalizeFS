"""
Ethical contact information scraper.

Strategy (priority order):
  1. yfinance Ticker.info — covers all listed companies; no scraping needed.
  2. DuckDuckGo Instant Answer API — resolves official website for unlisted companies.
  3. robots.txt-respecting HTTP GET + BeautifulSoup phone extraction from the
     resolved website — only attempted when DuckDuckGo returns a URL and
     robots.txt permits crawling.

Strict compliance rules:
  - Never circumvent CAPTCHAs, WAFs, or 403 blocks.
  - Respect robots.txt: User-agent: * Disallow rules are honoured.
  - On any block or error, fall back to the unavailability message.
"""
import re
import time
import urllib.robotparser
from urllib.parse import urlparse

import requests
import yfinance as yf

_UNAVAILABLE = "Data unavailable due to webscraping constraints."
_PHONE_RE = re.compile(
    r'(\+?\d{1,3}[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}'
)
_HEADERS = {
    "User-Agent": "NormalizeFS-ContactBot/1.0 (procurement-risk@normalizefs.com; ethical scraper)",
    "Accept-Language": "en-US,en;q=0.9",
}
_REQUEST_TIMEOUT = 8  # seconds


def _yfinance_contact(ticker: str) -> dict:
    """Extract website and phone from yfinance Ticker.info — no scraping needed."""
    try:
        info = yf.Ticker(ticker).info
        website = info.get("website") or ""
        phone = info.get("phone") or ""
        return {"website": website, "phone": phone}
    except Exception:
        return {}


def _ddg_website(company_name: str) -> str | None:
    """
    Query DuckDuckGo Instant Answer API for the company's official website.
    Returns the AbstractURL or None.
    """
    try:
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": company_name, "format": "json", "no_html": "1", "skip_disambig": "1"},
            headers=_HEADERS,
            timeout=_REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        url = data.get("AbstractURL") or data.get("OfficialSite") or ""
        return url if url else None
    except Exception:
        return None


def _robots_allowed(base_url: str) -> bool:
    """Return True if robots.txt permits User-agent: * to fetch /."""
    try:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{base_url.rstrip('/')}/robots.txt")
        rp.read()
        return rp.can_fetch("*", base_url)
    except Exception:
        # If robots.txt is unreachable, assume permission is not granted.
        return False


def _extract_phone_from_page(url: str) -> str:
    """
    Fetch a page and extract the first phone number found in footer/contact text.
    Returns an empty string if nothing is found or the request is blocked.
    """
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_REQUEST_TIMEOUT)
        if resp.status_code != 200:
            return ""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, "html.parser")
        # Prefer footer/contact sections
        candidates = soup.find_all(["footer", "section", "div"], limit=20)
        for tag in candidates:
            text = tag.get_text(" ", strip=True)
            match = _PHONE_RE.search(text)
            if match:
                return match.group(0).strip()
        # Fallback: scan full page body
        body_text = soup.get_text(" ", strip=True)
        match = _PHONE_RE.search(body_text)
        return match.group(0).strip() if match else ""
    except Exception:
        return ""


class ContactScraper:
    def fetch_contact_data(self, company_name: str, ticker: str | None = None) -> dict:
        """
        Return a dict with keys 'website' and 'phone'.
        Values are either populated strings or _UNAVAILABLE.
        """
        website = ""
        phone = ""

        # --- Priority 1: yfinance (listed companies) ---
        if ticker:
            yf_data = _yfinance_contact(ticker)
            website = yf_data.get("website", "")
            phone = yf_data.get("phone", "")

        # --- Priority 2: DuckDuckGo + robots.txt scrape (unlisted or missing data) ---
        if not website:
            ddg_url = _ddg_website(company_name)
            if ddg_url:
                parsed = urlparse(ddg_url)
                base_url = f"{parsed.scheme}://{parsed.netloc}"
                website = ddg_url
                if not phone and _robots_allowed(base_url):
                    time.sleep(1)  # Polite delay
                    phone = _extract_phone_from_page(ddg_url)

        return {
            "website": website or _UNAVAILABLE,
            "phone": phone or _UNAVAILABLE,
        }
