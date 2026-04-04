"""
Enhanced GNews connector.
Fetches articles from the GNews API and enriches them with CRED-1 credibility scores.
"""
import requests
from urllib.parse import urlparse
from src.data.credibility import get_credibility, get_credibility_category


class GNewsConnector:
    BASE_URL = "https://gnews.io/api/v4/search"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def fetch_articles(self, supplier_name: str, max_results: int = 10, query_override: str = None) -> list[dict]:
        """
        Fetch news articles about a supplier from GNews.
        Each article is enriched with source credibility from CRED-1.
        """
        # Build a query focused on risk-relevant news
        query = query_override if query_override else f'"{supplier_name}"'
        params = {
            "q": query,
            "lang": "en",
            "max": min(max_results, 10),  # GNews free tier cap
            "apikey": self.api_key,
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"[GNews] Error fetching articles for '{supplier_name}': {e}")
            return []

        articles = data.get("articles", [])
        enriched = []

        for article in articles:
            source_url = article.get("source", {}).get("url", "")
            source_name = article.get("source", {}).get("name", "Unknown")
            article_url = article.get("url", "")

            # Use source URL for CRED-1 lookup (it's the publisher domain)
            credibility = get_credibility(source_url or article_url)

            enriched.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "content": article.get("content", ""),
                "url": article_url,
                "publishedAt": article.get("publishedAt", ""),
                "sourceName": source_name,
                "sourceUrl": source_url,
                "sourceCredibility": credibility,
                "sourceCredibilityLabel": get_credibility_category(credibility),
            })

        return enriched

    def fetch_risk_articles(self, supplier_name: str, max_results: int = 10) -> list[dict]:
        """
        Fetch articles specifically targeting risk signals (lawsuits, shutdowns, etc.).
        """
        risk_keywords = "strike OR lawsuit OR shortage OR scandal OR bankruptcy OR breach OR sanctions OR investigation"
        query = f'"{supplier_name}" AND ({risk_keywords})'

        params = {
            "q": query,
            "lang": "en",
            "max": min(max_results, 10),
            "apikey": self.api_key,
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"[GNews] Error fetching risk articles for '{supplier_name}': {e}")
            return []

        articles = data.get("articles", [])
        enriched = []

        for article in articles:
            source_url = article.get("source", {}).get("url", "")
            source_name = article.get("source", {}).get("name", "Unknown")
            article_url = article.get("url", "")

            credibility = get_credibility(source_url or article_url)

            enriched.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "content": article.get("content", ""),
                "url": article_url,
                "publishedAt": article.get("publishedAt", ""),
                "sourceName": source_name,
                "sourceUrl": source_url,
                "sourceCredibility": credibility,
                "sourceCredibilityLabel": get_credibility_category(credibility),
            })

        return enriched
