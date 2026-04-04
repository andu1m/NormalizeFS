"""
Tests for the GNews RSS connector.

Verifies that description is parsed separately from title and that
the deduplication merge in the pipeline won't break on edge cases.
"""
import pytest
from unittest.mock import patch, MagicMock
from xml.etree import ElementTree as ET


SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Google News</title>
    <item>
      <title>Supplier fraud investigation launched by regulators</title>
      <description>Full article text: investigators found evidence of fraud and financial irregularities at the supplier headquarters.</description>
      <link>https://example.com/article1</link>
      <pubDate>Mon, 15 Jan 2024 10:00:00 GMT</pubDate>
      <source url="https://reuters.com">Reuters</source>
    </item>
    <item>
      <title>No description article</title>
      <link>https://example.com/article2</link>
      <pubDate>Mon, 15 Jan 2024 11:00:00 GMT</pubDate>
      <source url="https://bbc.com">BBC</source>
    </item>
    <item>
      <title>HTML description article</title>
      <description>&lt;p&gt;Article with &lt;b&gt;HTML tags&lt;/b&gt; in description.&lt;/p&gt;</description>
      <link>https://example.com/article3</link>
      <pubDate>Mon, 15 Jan 2024 12:00:00 GMT</pubDate>
      <source url="https://bloomberg.com">Bloomberg</source>
    </item>
  </channel>
</rss>"""


def _mock_response(xml_content: str):
    mock_resp = MagicMock()
    mock_resp.read.return_value = xml_content.encode("utf-8")
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    return mock_resp


class TestGNewsDescriptionParsing:
    def _fetch(self, xml=SAMPLE_RSS):
        from src.connectors.gnews import GNewsConnector
        connector = GNewsConnector()
        with patch("urllib.request.urlopen", return_value=_mock_response(xml)):
            return connector.fetch_articles("Test Supplier", max_results=10)

    def test_description_differs_from_title(self):
        articles = self._fetch()
        article = next(a for a in articles if "fraud investigation" in a["title"].lower())
        assert article["description"] != article["title"], (
            "description should contain article text, not just the title"
        )

    def test_description_contains_article_text(self):
        articles = self._fetch()
        article = next(a for a in articles if "fraud investigation" in a["title"].lower())
        assert "fraud" in article["description"].lower()
        assert "financial irregularities" in article["description"].lower()

    def test_missing_description_falls_back_to_title(self):
        """When <description> is absent, description should equal title (not empty)."""
        articles = self._fetch()
        article = next(a for a in articles if "No description" in a["title"])
        assert article["description"] == article["title"]
        assert article["description"] != ""

    def test_html_stripped_from_description(self):
        """HTML tags in RSS description must be stripped."""
        articles = self._fetch()
        article = next(a for a in articles if "HTML description" in a["title"])
        assert "<" not in article["description"], (
            f"HTML tags should be stripped: {article['description']}"
        )
        assert "Article with" in article["description"]

    def test_content_equals_description(self):
        """content field must equal description (both used by classifier)."""
        articles = self._fetch()
        for article in articles:
            assert article["content"] == article["description"]

    def test_returns_list_of_dicts(self):
        articles = self._fetch()
        assert isinstance(articles, list)
        assert len(articles) == 3
        for article in articles:
            assert isinstance(article, dict)
            assert "title" in article
            assert "description" in article
            assert "content" in article
            assert "sourceCredibility" in article

    def test_source_credibility_assigned(self):
        articles = self._fetch()
        for article in articles:
            assert 0.0 <= article["sourceCredibility"] <= 1.0
