import requests


class AnafConnector:
    BASE_URL = "https://webservicesp.anaf.ro/PlatitorTvaRest/api/v8/ws/tva"

    def get_company_info(self, cui: str) -> dict:
        payload = [{"cui": cui, "data": "2026-04-04"}]
        response = requests.post(self.BASE_URL, json=payload, headers={"Content-Type": "application/json"})
        response.raise_for_status()

        data = response.json()
        if not data.get("found"):
            return {"name": "Unknown", "is_active": False}

        company = data["found"][0]
        return {
            "name": company.get("denumire", "Unknown"),
            "is_active": company.get("stare_inregistrare", "") == "INREGISTRAT"
        }
