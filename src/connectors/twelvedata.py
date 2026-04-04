import yfinance as yf


def resolve_ticker(company_name: str) -> str | None:
    """
    Attempt to resolve a company name to a stock ticker via yfinance search.
    Returns the best-match ticker symbol, or None if not found.
    """
    try:
        results = yf.Search(company_name, max_results=5).quotes
        if not results:
            return None
        # Prefer equity results with a shortName close to the query
        for r in results:
            if r.get("quoteType") in ("EQUITY", "ETF"):
                return r.get("symbol")
        return results[0].get("symbol")
    except Exception as e:
        print(f"[yfinance] Ticker resolution failed for '{company_name}': {e}")
        return None


class TwelveDataConnector:
    def __init__(self, api_key: str = None):
        self.api_key = api_key

    def get_quote(self, symbol: str) -> dict:
        """Fetch quote data for a symbol and return price/change summary."""
        try:
            ticker = yf.Ticker(symbol)
            fast = ticker.fast_info
            
            curr_price = fast.last_price if hasattr(fast, "last_price") and fast.last_price is not None else 0
            prev_close = fast.previous_close if hasattr(fast, "previous_close") and fast.previous_close is not None else 0
            change = ((curr_price - prev_close) / prev_close) * 100 if prev_close else 0
            
            return {
                "price": curr_price,
                "change": change,
                "currency": fast.currency if hasattr(fast, "currency") else "USD",
                "exchange": fast.exchange if hasattr(fast, "exchange") else "Unknown"
            }
        except Exception as e:
            print(f"[yfinance] Error fetching quote for symbol '{symbol}': {e}")
            return {
                "price": 0,
                "change": 0,
                "currency": "USD",
                "exchange": "Unknown"
            }

    def get_financials(self, symbol: str) -> dict:
        """Fetch real financial data for a symbol using yfinance to compute Altman Z-score components."""
        try:
            ticker = yf.Ticker(symbol)
            fast = ticker.fast_info
            
            bs = ticker.balance_sheet
            inc = ticker.income_stmt
            
            if bs is None or bs.empty:
                return {}
                
            recent_bs = bs.iloc[:, 0] if not bs.empty else {}
            recent_inc = inc.iloc[:, 0] if inc is not None and not inc.empty else {}
            
            curr_price = fast.last_price if hasattr(fast, "last_price") and fast.last_price is not None else 0
            prev_close = fast.previous_close if hasattr(fast, "previous_close") and fast.previous_close is not None else 0
            change = ((curr_price - prev_close) / prev_close) * 100 if prev_close else 0
            market_cap = fast.market_cap if hasattr(fast, "market_cap") else 0
            
            return {
                "current_assets": recent_bs.get("Current Assets", 0),
                "total_assets": recent_bs.get("Total Assets", 0),
                "current_liabilities": recent_bs.get("Current Liabilities", 0),
                "total_liabilities": recent_bs.get("Total Liabilities Net Minority Interest", 0) or recent_bs.get("Total Liabilities", 0),
                "retained_earnings": recent_bs.get("Retained Earnings", 0),
                "ebit": recent_inc.get("EBIT", 0) or recent_inc.get("Operating Income", 0),
                "total_revenue": recent_inc.get("Total Revenue", 0),
                "market_cap": market_cap,
                "price": curr_price,
                "change": change,
                "currency": fast.currency if hasattr(fast, "currency") else "USD",
                "exchange": fast.exchange if hasattr(fast, "exchange") else "Unknown"
            }
        except Exception as e:
            print(f"[yfinance] Error fetching financials for symbol '{symbol}': {e}")
            return {}
