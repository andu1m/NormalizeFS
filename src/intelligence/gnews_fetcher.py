import requests


class NewsSignalFetcher:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://gnews.io/api/v4/search"

    def fetch_signals(self, supplier_name: str) -> list[dict]:
        query = f'"{supplier_name}" AND (strike OR lawsuit OR shortage OR scandal)'
        params = {
            "q": query,
            "lang": "en",
            "apikey": self.api_key
        }

        response = requests.get(self.base_url, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("articles", [])
