from src.data.loader import load_suppliers

def test_loads_all_suppliers():
    suppliers = load_suppliers()
    assert len(suppliers) == 91

def test_supplier_has_required_fields():
    suppliers = load_suppliers()
    first = suppliers[0]
    assert "supplier_name" in first
    assert "country" in first
    assert "parent_name" in first
    assert "city" in first

def test_no_null_supplier_names():
    suppliers = load_suppliers()
    assert all(s["supplier_name"] for s in suppliers)
