import requests


class TwelveDataConnector:
    BASE_URL = "https://api.twelvedata.com"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def _get(self, endpoint: str, symbol: str) -> dict:
        response = requests.get(
            f"{self.BASE_URL}/{endpoint}",
            params={"symbol": symbol, "apikey": self.api_key},
        )
        response.raise_for_status()
        return response.json()

    def get_altman_inputs(self, symbol: str) -> dict:
        """Fetch balance sheet and income statement data and derive Altman Z-Score inputs."""
        bs = self._get("balance_sheet/consolidated", symbol)
        inc = self._get("income_statement/consolidated", symbol)

        bs_row = bs["balance_sheet"]["quarterly"][0]
        inc_row = inc["income_statement"]["quarterly"][0]

        total_assets = float(bs_row["total_assets"])
        current_assets = float(bs_row["total_current_assets"])
        current_liabilities = float(bs_row["total_current_liabilities"])
        retained_earnings = float(bs_row["retained_earnings"])
        equity = float(bs_row["total_stockholders_equity"])
        total_liabilities = float(bs_row["total_liabilities"])
        ebit = float(inc_row["ebit"])
        revenue = float(inc_row["total_revenue"])

        return {
            "working_capital_to_assets": (current_assets - current_liabilities) / total_assets,
            "retained_earnings_to_assets": retained_earnings / total_assets,
            "ebit_to_assets": ebit / total_assets,
            "market_equity_to_liabilities": equity / total_liabilities,
            "sales_to_assets": revenue / total_assets,
        }

    def get_batch_quotes(self, symbols: list[str]) -> dict:
        """Fetch basic quote data for multiple symbols in one request."""
        response = requests.get(
            f"{self.BASE_URL}/quote",
            params={"symbol": ",".join(symbols), "apikey": self.api_key},
        )
        response.raise_for_status()
        return response.json()
