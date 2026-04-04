from unittest.mock import patch, MagicMock
from src.connectors.twelvedata import TwelveDataConnector

MOCK_BALANCE_SHEET = {
    "meta": {"symbol": "AAPL"},
    "balance_sheet": {
        "quarterly": [
            {
                "total_assets": "500000",
                "total_current_assets": "200000",
                "total_current_liabilities": "100000",
                "retained_earnings": "50000",
                "total_stockholders_equity": "150000",
                "total_liabilities": "350000",
            }
        ]
    },
}

MOCK_INCOME_STMT = {
    "meta": {"symbol": "AAPL"},
    "income_statement": {
        "quarterly": [
            {
                "ebit": "40000",
                "total_revenue": "300000",
            }
        ]
    },
}


@patch("src.connectors.twelvedata.requests.get")
def test_get_altman_inputs(mock_get):
    balance_resp = MagicMock()
    balance_resp.raise_for_status = MagicMock()
    balance_resp.json.return_value = MOCK_BALANCE_SHEET

    income_resp = MagicMock()
    income_resp.raise_for_status = MagicMock()
    income_resp.json.return_value = MOCK_INCOME_STMT

    mock_get.side_effect = [balance_resp, income_resp]

    connector = TwelveDataConnector(api_key="fake")
    result = connector.get_altman_inputs("AAPL")

    assert result["working_capital_to_assets"] == pytest.approx(0.2)     # (200k-100k)/500k
    assert result["retained_earnings_to_assets"] == pytest.approx(0.1)   # 50k/500k
    assert result["ebit_to_assets"] == pytest.approx(0.08)               # 40k/500k
    assert result["market_equity_to_liabilities"] == pytest.approx(150000 / 350000)
    assert result["sales_to_assets"] == pytest.approx(0.6)               # 300k/500k


import pytest
