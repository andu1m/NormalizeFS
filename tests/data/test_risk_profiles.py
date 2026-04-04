from src.data.risk_profiles import generate_risk_profile

def test_profile_has_all_dimensions():
    profile = generate_risk_profile({"supplier_name": "Acme", "country": "DE"})
    for key in ("financial", "operational", "reputational", "compliance", "aggregated"):
        assert key in profile

def test_scores_in_valid_range():
    profile = generate_risk_profile({"supplier_name": "Acme", "country": "US"})
    for key in ("financial", "operational", "reputational", "compliance"):
        assert 0.0 <= profile[key] <= 1.0

def test_high_risk_countries_score_higher():
    low_risk = generate_risk_profile({"supplier_name": "X", "country": "DE"})
    high_risk = generate_risk_profile({"supplier_name": "X", "country": "CN"})
    assert high_risk["aggregated"] >= low_risk["aggregated"]
