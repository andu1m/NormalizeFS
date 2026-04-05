"""
Google News RSS connector.
Fetches articles from the Google News RSS feed and enriches them with CRED-1 credibility scores.
"""
import time
import random
import threading
import urllib.request
import urllib.parse
import urllib.error
import re
from xml.etree import ElementTree as ET
from datetime import datetime, timezone
import dateutil.parser

from src.data.credibility import get_credibility, get_credibility_category
from src.data.supplier_categories import get_category_risk_keywords

# ---------------------------------------------------------------------------
# Rate-limit protection (three layers)
# ---------------------------------------------------------------------------

# Layer 1: Semaphore — max 2 concurrent outbound requests to Google News.
_GNEWS_SEMAPHORE = threading.Semaphore(2)

# Layer 2: Global throttle — enforce a minimum gap between ANY two requests
# across all threads.  This turns bursty parallel requests into a steady
# drip that Google doesn't flag.
_THROTTLE_LOCK = threading.Lock()
_THROTTLE_MIN_INTERVAL = 1.5  # seconds between requests
_last_request_time = 0.0

# Layer 3: Realistic browser User-Agents (Google aggressively blocks bot UAs)
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
]


def _throttled_wait():
    """Enforce minimum interval between requests across all threads."""
    global _last_request_time
    with _THROTTLE_LOCK:
        now = time.monotonic()
        elapsed = now - _last_request_time
        if elapsed < _THROTTLE_MIN_INTERVAL:
            time.sleep(_THROTTLE_MIN_INTERVAL - elapsed + random.uniform(0.1, 0.5))
        _last_request_time = time.monotonic()


class GNewsRateLimitError(Exception):
    """Raised when GNews returns 429/503 and all retry attempts are exhausted."""
    pass


class GNewsConnector:
    BASE_URL = "https://news.google.com/rss/search"

    def __init__(self, api_key: str = None):
        self.api_key = api_key

    def _fetch_with_retry(self, url: str, max_retries: int = 4) -> bytes:
        """
        Fetch a URL with exponential backoff on 429/503 responses.

        Three layers of protection:
          1. Semaphore caps concurrent requests at 2
          2. Global throttle enforces 1.5s+ gap between any two requests
          3. Exponential backoff on 429/503: 8s, 16s, 32s, 64s
        """
        with _GNEWS_SEMAPHORE:
            for attempt in range(max_retries):
                _throttled_wait()
                ua = random.choice(_USER_AGENTS)
                req = urllib.request.Request(url, headers={
                    "User-Agent": ua,
                    "Accept": "application/rss+xml, application/xml, text/xml, */*",
                    "Accept-Language": "en-US,en;q=0.9",
                })
                try:
                    with urllib.request.urlopen(req, timeout=15) as response:
                        return response.read()
                except urllib.error.HTTPError as e:
                    if e.code in (429, 503):
                        if attempt < max_retries - 1:
                            wait = 8 * (2 ** attempt) + random.uniform(1, 4)
                            print(f"  [GNews] HTTP {e.code} — retrying in {wait:.1f}s (attempt {attempt + 1}/{max_retries})")
                            time.sleep(wait)
                        else:
                            raise GNewsRateLimitError(
                                f"GNews rate-limited (HTTP {e.code}) after {max_retries} attempts"
                            ) from e
                    else:
                        raise
        raise RuntimeError("Unreachable")

    def fetch_articles(self, supplier_name: str, max_results: int = 10, query_override: str = None) -> list[dict]:
        """
        Fetch news articles about a supplier from Google News RSS.
        Each article is enriched with source credibility from CRED-1.
        """
        query = query_override if query_override else f'"{supplier_name}"'
        query += ' when:1y'
        encoded_query = urllib.parse.quote(query)
        url = f"{self.BASE_URL}?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"

        try:
            xml_data = self._fetch_with_retry(url)

            root = ET.fromstring(xml_data)
            channel = root.find("channel")
            items = channel.findall("item") if channel is not None else []

            enriched = []
            for item in items[:max_results]:
                title = item.findtext("title", "")
                link = item.findtext("link", "")
                pubDate_str = item.findtext("pubDate", "")
                source_elem = item.find("source")
                source_name = source_elem.text if source_elem is not None else "Unknown"
                source_url = source_elem.get("url", "") if source_elem is not None else ""

                try:
                    if pubDate_str:
                        dt = dateutil.parser.parse(pubDate_str)
                        publishedAt = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    else:
                        publishedAt = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    publishedAt = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                credibility = get_credibility(source_url or link)

                # RSS <description> contains the article snippet; strip HTML tags if present
                raw_description = item.findtext("description", "") or ""
                description = re.sub(r"<[^>]+>", " ", raw_description).strip() or title

                enriched.append({
                    "title": title,
                    "description": description,
                    "content": description,
                    "url": link,
                    "publishedAt": publishedAt,
                    "sourceName": source_name,
                    "sourceUrl": source_url,
                    "sourceCredibility": credibility,
                    "sourceCredibilityLabel": get_credibility_category(credibility),
                })

            return enriched
        except GNewsRateLimitError:
            raise  # Let rate-limit errors propagate to caller
        except Exception as e:
            print(f"[GNews RSS] Error fetching articles for '{supplier_name}': {e}.")
            return []

    def fetch_risk_articles(self, supplier_name: str, max_results: int = 10, category: str = "other", query_term_override: str = None) -> list[dict]:
        """
        Fetch articles specifically targeting risk signals using category-specific keywords.
        E.g. IT suppliers surface breach/CVE/outage; professional services surface fraud/SEC.

        query_term_override: if set, use this term instead of quoted supplier_name in the
        risk query.  The cascade passes its winning variant (e.g. bare "MARKEM IMAJE"
        instead of "MARKEM IMAJE SAS") so the risk query matches the same search context.
        """
        keywords = get_category_risk_keywords(category)
        keyword_query = " OR ".join(keywords[:8])  # Keep query length sane
        base_term = query_term_override if query_term_override else f'"{supplier_name}"'
        query = f'{base_term} AND ({keyword_query})'
        return self.fetch_articles(supplier_name, max_results, query_override=query)
