from src.intelligence.financial_risk import calculate_altman_z

def test_high_distress_z_score():
    # A score clearly below 1.8 indicates distress
    z_score = calculate_altman_z(
        working_capital_to_assets=0.1,
        retained_earnings_to_assets=0.1,
        ebit_to_assets=0.05,
        market_equity_to_liabilities=0.5,
        sales_to_assets=0.8
    )
    assert z_score < 1.8

def test_safe_z_score():
    z_score = calculate_altman_z(
        working_capital_to_assets=0.5,
        retained_earnings_to_assets=0.5,
        ebit_to_assets=0.2,
        market_equity_to_liabilities=2.0,
        sales_to_assets=1.5
    )
    assert z_score > 3.0
