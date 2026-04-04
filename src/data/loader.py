import pandas as pd
from pathlib import Path

_EXCEL_PATH = Path(__file__).parent.parent.parent / "Supplier Dataset" / "Sample supplier list.xlsx"

# ISO-2 to ISO-3 mapping for Plotly choropleth
ISO2_TO_ISO3 = {
    "AR": "ARG", "AT": "AUT", "BE": "BEL", "BR": "BRA", "CA": "CAN",
    "CH": "CHE", "CL": "CHL", "CN": "CHN", "CO": "COL", "CZ": "CZE",
    "DE": "DEU", "EG": "EGY", "ES": "ESP", "FR": "FRA", "GB": "GBR",
    "GR": "GRC", "HU": "HUN", "IN": "IND", "IT": "ITA", "MX": "MEX",
    "PA": "PAN", "PH": "PHL", "PL": "POL", "RO": "ROU", "SA": "SAU",
    "SG": "SGP", "US": "USA",
}


def load_suppliers() -> list[dict]:
    df = pd.read_excel(_EXCEL_PATH, engine="openpyxl")
    df = df.rename(columns={
        "Parent name": "parent_name",
        "Supplier name": "supplier_name",
        "Country": "country",
        "Supplier street": "street",
        "Supplier city": "city",
        "Supplier country": "country_name",
    })
    df = df.dropna(subset=["supplier_name"])
    df["country"] = df["country"].fillna("").str.strip()
    df["city"] = df["city"].fillna("").str.strip()
    df["country_iso3"] = df["country"].map(ISO2_TO_ISO3).fillna("")
    return df.to_dict(orient="records")
