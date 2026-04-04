import pytest
from unittest.mock import patch
from src.connectors.anaf import AnafConnector

@patch('src.connectors.anaf.requests.post')
def test_fetch_company_data(mock_post):
    mock_post.return_value.status_code = 200
    mock_post.return_value.json.return_value = {
        "found": [{"cui": 123456, "denumire": "TEST SRL", "stare_inregistrare": "INREGISTRAT"}]
    }

    connector = AnafConnector()
    result = connector.get_company_info("123456")

    assert result["name"] == "TEST SRL"
    assert result["is_active"] is True
