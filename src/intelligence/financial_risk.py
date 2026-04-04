def calculate_altman_z(
    working_capital_to_assets: float,
    retained_earnings_to_assets: float,
    ebit_to_assets: float,
    market_equity_to_liabilities: float,
    sales_to_assets: float,
) -> float:
    """Calculates standard Altman Z-score predicting corporate bankruptcy."""
    return (
        1.2 * working_capital_to_assets +
        1.4 * retained_earnings_to_assets +
        3.3 * ebit_to_assets +
        0.6 * market_equity_to_liabilities +
        1.0 * sales_to_assets
    )
