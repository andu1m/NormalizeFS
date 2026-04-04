"""
Risk aggregator — combines signals, sanctions, and financial data
into the 6-dimension RiskProfile matching the frontend contract.
"""
from src.domain.models import RiskDimension, RiskProfile, Signal, risk_label
from src.data.supplier_categories import get_dimension_weights

# Country-level base geopolitical risk (reused from existing risk_profiles.py)
_COUNTRY_GEO_RISK = {
    "DE": 0.10, "FR": 0.12, "CH": 0.10, "AT": 0.11, "BE": 0.11,
    "US": 0.15, "CA": 0.14, "GB": 0.13,
    "IT": 0.20, "ES": 0.20, "GR": 0.25, "PL": 0.22, "CZ": 0.21,
    "RO": 0.28, "HU": 0.26,
    "CN": 0.45, "IN": 0.38, "PH": 0.40,
    "MX": 0.35, "BR": 0.36, "AR": 0.38, "CL": 0.30, "CO": 0.37,
    "SA": 0.42, "EG": 0.44, "PA": 0.39,
    "SG": 0.12,
}


def _severity_weight(sev: str) -> float:
    return {"critical": 1.0, "high": 0.7, "medium": 0.4, "low": 0.15}.get(sev, 0.2)


def _signals_to_dimension_score(signals: list[Signal], dimension: str, default_msg: str) -> tuple[float, float, list[str]]:
    """
    Given all signals for a supplier, compute score, confidence, and topFactors
    for a specific risk dimension (dimension).
    """
    relevant = [s for s in signals if s.category == dimension]

    if not relevant:
        return 0.5, 0.1, [default_msg]

    # Score: weighted severity of signals, capped at 1.0
    weighted_sum = sum(_severity_weight(s.severity) for s in relevant)
    score = min(1.0, weighted_sum / max(len(relevant), 1) * 0.8 + len(relevant) * 0.05)

    # Confidence: average source credibility from CRED-1 (passed via epistemicConfidence for now)
    avg_confidence = sum(s.epistemicConfidence for s in relevant) / len(relevant)

    # Top factors: unique whyItMatters of highest-severity signals
    sorted_signals = sorted(relevant, key=lambda s: _severity_weight(s.severity), reverse=True)
    top_factors = list(dict.fromkeys(s.whyItMatters[:120] if s.whyItMatters else s.title[:120] for s in sorted_signals))[:3]

    return round(score, 3), round(avg_confidence, 3), top_factors


def _determine_trend(score: float, previous_score: float | None) -> str:
    """Determine trend based on score movement."""
    if previous_score is None:
        return "stable"
    delta = score - previous_score
    if delta > 0.1:
        return "worsening"
    elif delta < -0.1:
        return "improving"
    return "stable"


def _normalize_altman(z_score: float | None) -> float:
    """Convert Altman Z-Score to 0-1 risk score (inverted: lower Z = higher risk)."""
    if z_score is None:
        return 0.3  # Unknown = moderate baseline
    if z_score > 3.0:
        return 0.05  # Very safe
    elif z_score > 2.0:
        return 0.2
    elif z_score > 1.8:
        return 0.4
    elif z_score > 1.0:
        return 0.65
    else:
        return 0.9  # Distress zone


def aggregate(
    signals: list[Signal],
    sanctions_hits: list[dict],
    altman_z: float | None = None,
    country: str = "",
    previous_profile: RiskProfile | None = None,
    category: str = "other",
) -> RiskProfile:
    """
    Aggregate all data sources into a single RiskProfile.

    Args:
        signals: Classified signals from GNews
        sanctions_hits: Matches from OpenSanctions
        altman_z: Altman Z-Score from TwelveData (None if no ticker)
        country: ISO-2 country code for baseline geopolitical risk
        previous_profile: Last known profile for trend detection
        category: Supplier category for dimension weighting
    """
    prev = previous_profile

    # --- Financial ---
    fin_score_from_signals, fin_conf_signals, fin_factors = _signals_to_dimension_score(signals, "financial", "No public financial filings available for this private company.")
    fin_score_altman = _normalize_altman(altman_z)

    if altman_z is not None:
        # Blend: 60% Altman (hard data) + 40% signals
        fin_score = fin_score_altman * 0.6 + fin_score_from_signals * 0.4
        fin_conf = 0.85  # Altman is high confidence
        fin_factors = [f"Altman Z-Score: {altman_z:.2f}"] + fin_factors
    else:
        fin_score = max(fin_score_from_signals, 0.1)
        fin_conf = fin_conf_signals
        fin_factors = fin_factors or ["No financial data available — score based on news signals only."]

    financial = RiskDimension(
        score=round(fin_score, 3),
        confidence=round(fin_conf, 3),
        trend=_determine_trend(fin_score, prev.financial.score if prev else None),
        topFactors=fin_factors,
    )

    # --- Operational ---
    ops_score, ops_conf, ops_factors = _signals_to_dimension_score(signals, "operational", "No operational issues detected in recent news coverage.")
    operational = RiskDimension(
        score=ops_score,
        confidence=ops_conf,
        trend=_determine_trend(ops_score, prev.operational.score if prev else None),
        topFactors=ops_factors,
    )

    # --- Reputational ---
    rep_score, rep_conf, rep_factors = _signals_to_dimension_score(signals, "reputational", "No reputational risks detected in recent news coverage.")
    reputational = RiskDimension(
        score=rep_score,
        confidence=rep_conf,
        trend=_determine_trend(rep_score, prev.reputational.score if prev else None),
        topFactors=rep_factors,
    )

    # --- Compliance (boosted by OpenSanctions) ---
    comp_score_signals, comp_conf, comp_factors = _signals_to_dimension_score(signals, "compliance", "No compliance issues detected in recent news coverage.")
    sanctions_boost = min(1.0, len(sanctions_hits) * 0.3)  # Each hit adds 0.3

    if sanctions_hits:
        comp_score = min(1.0, comp_score_signals + sanctions_boost)
        comp_conf = 0.95  # Sanctions data is high-confidence
        sanction_names = [h["name"][:60] for h in sanctions_hits[:2]]
        comp_factors = [f"OpenSanctions match: {n}" for n in sanction_names] + comp_factors
    else:
        comp_score = comp_score_signals

    compliance = RiskDimension(
        score=round(comp_score, 3),
        confidence=round(comp_conf, 3),
        trend=_determine_trend(comp_score, prev.compliance.score if prev else None),
        topFactors=comp_factors,
    )

    # --- Geopolitical (country baseline + signals) ---
    geo_base = _COUNTRY_GEO_RISK.get(country, 0.3)
    geo_score_signals, geo_conf, geo_factors = _signals_to_dimension_score(signals, "geopolitical", "No geopolitical risks detected in recent news coverage.")
    geo_score = max(geo_base, geo_score_signals)

    geopolitical = RiskDimension(
        score=round(geo_score, 3),
        confidence=round(max(geo_conf, 0.5), 3),
        trend=_determine_trend(geo_score, prev.geopolitical.score if prev else None),
        topFactors=geo_factors if geo_score_signals > geo_base else [f"Baseline country risk for {country}: {geo_base:.0%}"],
    )

    # --- Cyber ---
    cyber_score, cyber_conf, cyber_factors = _signals_to_dimension_score(signals, "cyber", "No cyber incidents detected in recent news coverage.")
    cyber = RiskDimension(
        score=cyber_score,
        confidence=cyber_conf,
        trend=_determine_trend(cyber_score, prev.cyber.score if prev else None),
        topFactors=cyber_factors,
    )

    # --- Overall ---
    weights = get_dimension_weights(category)
    overall = round(
        financial.score * weights.get("financial", 0.25)
        + operational.score * weights.get("operational", 0.20)
        + reputational.score * weights.get("reputational", 0.15)
        + compliance.score * weights.get("compliance", 0.20)
        + geopolitical.score * weights.get("geopolitical", 0.10)
        + cyber.score * weights.get("cyber", 0.10),
        3,
    )

    return RiskProfile(
        overall=overall,
        overallLabel=risk_label(overall),
        financial=financial,
        operational=operational,
        reputational=reputational,
        compliance=compliance,
        geopolitical=geopolitical,
        cyber=cyber,
    )
