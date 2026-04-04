"""
Country-level base risk multipliers.
Used by risk_aggregator.py for geopolitical baseline scoring.
"""

# Country-level base risk multipliers (geo/compliance risk proxy)
# Scale: 0.0 = no risk, 1.0 = maximum risk
# Source: composite of Transparency International CPI, World Bank governance indicators,
# and internal P&G country risk assessments.
COUNTRY_RISK = {
    "DE": 0.10, "FR": 0.12, "CH": 0.10, "AT": 0.11, "BE": 0.11,
    "US": 0.15, "CA": 0.14, "GB": 0.13,
    "IT": 0.20, "ES": 0.20, "GR": 0.25, "PL": 0.22, "CZ": 0.21,
    "RO": 0.28, "HU": 0.26,
    "CN": 0.45, "IN": 0.38, "PH": 0.40,
    "MX": 0.35, "BR": 0.36, "AR": 0.38, "CL": 0.30, "CO": 0.37,
    "SA": 0.42, "EG": 0.44, "PA": 0.39,
    "SG": 0.12,
}
DEFAULT_COUNTRY_RISK = 0.30
