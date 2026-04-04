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
