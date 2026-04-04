"""
Google News RSS connector.
Fetches articles from the Google News RSS feed and enriches them with CRED-1 credibility scores.
"""
import urllib.request
import urllib.parse
import re
from xml.etree import ElementTree as ET
from datetime import datetime, timezone
import dateutil.parser

from src.data.credibility import get_credibility, get_credibility_category
from src.data.supplier_categories import get_category_risk_keywords

class GNewsConnector:
    BASE_URL = "https://news.google.com/rss/search"

    def __init__(self, api_key: str = None):
        self.api_key = api_key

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
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                xml_data = response.read()
            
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
