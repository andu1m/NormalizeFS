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

# Limit concurrent outbound requests to Google News to 3 at a time.
# With 10 pipeline threads all firing simultaneously, Google returns 503
# for the excess requests. A semaphore serialises bursts into a steady stream.
_GNEWS_SEMAPHORE = threading.Semaphore(3)

# Rotate User-Agent strings to reduce the chance of Google rate-limiting a
# single static UA.
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]


class GNewsConnector:
    BASE_URL = "https://news.google.com/rss/search"

    def __init__(self, api_key: str = None):
        self.api_key = api_key

    def _fetch_with_retry(self, url: str, max_retries: int = 5) -> bytes:
        """
        Fetch a URL with exponential backoff on 429/503 responses.

        Google rate-limits IPs that make many requests in a short window (e.g.
        right after the full 91-supplier pipeline runs). Backoff schedule:
          attempt 0 → 5s, attempt 1 → 10s, attempt 2 → 20s, attempt 3 → 40s
        Total worst-case wait ≈ 75s, which clears Google's rate window.
        The semaphore caps concurrency at 3 threads to prevent piling on.
        """
        with _GNEWS_SEMAPHORE:
            for attempt in range(max_retries):
                ua = random.choice(_USER_AGENTS)
                req = urllib.request.Request(url, headers={"User-Agent": ua})
                try:
                    with urllib.request.urlopen(req, timeout=15) as response:
                        return response.read()
                except urllib.error.HTTPError as e:
                    if e.code in (429, 503) and attempt < max_retries - 1:
                        wait = 5 * (2 ** attempt) + random.uniform(0.5, 2.0)
                        print(f"  [GNews] HTTP {e.code} — retrying in {wait:.1f}s (attempt {attempt + 1}/{max_retries})")
                        time.sleep(wait)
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
        except Exception as e:
            print(f"[GNews RSS] Error fetching articles for '{supplier_name}': {e}.")
            return []

    def fetch_risk_articles(self, supplier_name: str, max_results: int = 10, category: str = "other") -> list[dict]:
        """
        Fetch articles specifically targeting risk signals using category-specific keywords.
        E.g. IT suppliers surface breach/CVE/outage; professional services surface fraud/SEC.
        """
        keywords = get_category_risk_keywords(category)
        keyword_query = " OR ".join(keywords[:8])  # Keep query length sane
        query = f'"{supplier_name}" AND ({keyword_query})'
        return self.fetch_articles(supplier_name, max_results, query_override=query)
