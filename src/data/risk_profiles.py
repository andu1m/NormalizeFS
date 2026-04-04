import hashlib

# Country-level base risk multipliers (geo/compliance risk proxy)
_COUNTRY_RISK = {
    "DE": 0.10, "FR": 0.12, "CH": 0.10, "AT": 0.11, "BE": 0.11,
    "US": 0.15, "CA": 0.14, "GB": 0.13,
    "IT": 0.20, "ES": 0.20, "GR": 0.25, "PL": 0.22, "CZ": 0.21,
    "RO": 0.28, "HU": 0.26,
    "CN": 0.45, "IN": 0.38, "PH": 0.40,
    "MX": 0.35, "BR": 0.36, "AR": 0.38, "CL": 0.30, "CO": 0.37,
    "SA": 0.42, "EG": 0.44, "PA": 0.39,
    "SG": 0.12,
}
_DEFAULT_RISK = 0.30


def _deterministic_float(seed: str, lo: float, hi: float) -> float:
    """Reproducible pseudo-random float in [lo, hi] derived from a string seed."""
    digest = int(hashlib.md5(seed.encode()).hexdigest(), 16)
    return lo + (digest % 10000) / 10000 * (hi - lo)


def generate_risk_profile(supplier: dict) -> dict:
    name = supplier.get("supplier_name", "")
    country = supplier.get("country", "")
    base = _COUNTRY_RISK.get(country, _DEFAULT_RISK)

    financial = round(min(1.0, _deterministic_float(name + "fin", base * 0.5, base * 1.8)), 3)
    operational = round(min(1.0, _deterministic_float(name + "ops", base * 0.4, base * 1.6)), 3)
    reputational = round(min(1.0, _deterministic_float(name + "rep", base * 0.3, base * 1.5)), 3)
    compliance = round(min(1.0, _deterministic_float(name + "cmp", base * 0.2, base * 1.4)), 3)
    aggregated = round(
        financial * 0.30 + operational * 0.25 + reputational * 0.20 + compliance * 0.25,
        3,
    )

    return {
        "financial": financial,
        "operational": operational,
        "reputational": reputational,
        "compliance": compliance,
        "aggregated": aggregated,
    }
