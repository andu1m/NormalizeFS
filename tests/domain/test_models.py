from src.domain.models import Supplier, RiskScore

def test_supplier_initialization():
    supplier = Supplier(id="123", name="Test Corp", cui="RO123456")
    assert supplier.name == "Test Corp"
    assert supplier.cui == "RO123456"

def test_risk_score_aggregation():
    score = RiskScore(financial=0.8, operational=0.5, reputational=0.2, compliance=0.1)
    assert score.aggregated == 1.6
