"""
Risk Aggregator — combines signals, sanctions, and financial data
into the 6-dimension RiskProfile matching the frontend contract.

=== SCORING METHODOLOGY ===

Each of the 6 risk dimensions (financial, operational, reputational,
compliance, geopolitical, cyber) produces:

  score      (0-1): Probability-weighted risk severity. Higher = worse.
  confidence (0-1): How much data backs the score. Higher = more reliable.
  trend:     Direction of change vs. the previous snapshot.
  topFactors: Plain-English explanations of the highest-impact signals.

=== SCORE CALCULATION ===

For signal-driven dimensions:
  1. Collect all signals whose .category matches the dimension.
  2. Compute weighted severity:
       weighted_sum = Σ (severity_weight(s) × sourceCredibility(s))
     where severity_weight maps: critical=1.0, high=0.7, medium=0.4, low=0.15.
  3. Normalize:
       raw = weighted_sum / max(N, 1)
     where N = number of relevant signals.
  4. Apply volume factor with severity-aware damping:
       damping = 0.95 (critical) | 0.90 (high) | 0.85 (medium) | 0.75 (low)
       score = min(1.0, raw × damping + N × 0.05)
     The 0.05 per-signal bonus reflects that more independent sources
     confirming risk compound the evidence meaningfully.

Special dimension logic:
  - Financial: blends Altman Z-Score (if available) with signal score.
  - Compliance: adds +0.25 per sanctions match.
  - Geopolitical: takes max(country_baseline, signal_score).

=== CONFIDENCE CALCULATION ===

  signal_volume_factor = min(1.0, N / 5.0)
    → Having 5+ independent signals means we have substantial coverage.

  source_quality = avg(epistemicConfidence × sourceCredibility for each signal)
    → How trustworthy and verifiable is the data.

  confidence = signal_volume_factor × 0.4 + source_quality × 0.6
    → Blends quantity with quality of evidence.

  When N = 0: confidence = 0.0 (no data = no confidence).

Special overrides:
  - Financial with Altman Z: confidence = 0.85 (hard accounting data).
  - Compliance with sanctions: confidence = max(computed, 0.90).
  - Geopolitical: confidence = max(computed, 0.45) (country indices are reliable).

=== OVERALL SCORE ===

  weighted_sum = Σ (dimension_score × category_weight)
  max_dim      = max(dimension_scores)
  overall      = 0.75 × weighted_sum + 0.25 × max_dim

  The max-dimension component ensures that a single severe dimension (e.g.
  critical compliance risk for a supplier with fraud allegations) cannot be
  averaged away to zero by four other dimensions with no signals.

  Weights are category-specific (IT suppliers weight cyber higher, industrial
  suppliers weight operational higher, etc.) from supplier_categories.py.

=== OVERALL CONFIDENCE ===

  overallConfidence = Σ (dimension_confidence × category_weight)

  Same weights as overall score — dimensions that matter more also
  contribute more to the confidence metric.
"""
from src.domain.models import RiskDimension, RiskProfile, Signal, risk_label
from src.data.supplier_categories import get_dimension_weights
from src.data.risk_profiles import COUNTRY_RISK, DEFAULT_COUNTRY_RISK


# ---------------------------------------------------------------------------
# Severity weight mapping
# ---------------------------------------------------------------------------
_SEVERITY_WEIGHT = {
    "critical": 1.0,
    "high": 0.7,
    "medium": 0.4,
    "low": 0.15,
}

# Damping applied to raw score before volume bonus.
# Lower damping for high-severity signals so critical evidence is not
# excessively smoothed out by the averaging step.
_SEVERITY_DAMPING = {
    "critical": 0.95,
    "high": 0.90,
    "medium": 0.85,
    "low": 0.75,
}


def _severity_weight(sev: str) -> float:
    """Map severity label to numeric weight [0, 1]."""
    return _SEVERITY_WEIGHT.get(sev, 0.2)


# ---------------------------------------------------------------------------
# Core scoring functions
# ---------------------------------------------------------------------------

def _compute_signal_score(signals: list[Signal]) -> float:
    """
    Compute risk score from a list of signals.

    Formula:
      raw = Σ(severity_weight × sourceCredibility) / N
      score = min(1.0, raw × damping + N × 0.05)

    Damping is severity-aware: critical signals are dampened less than low ones
    so that strong independent evidence compounds more aggressively.

    Damping factors by dominant severity:
      critical → 0.95   high → 0.90   medium → 0.85   low → 0.75

    The 0.05 per-signal volume bonus (raised from 0.03) reflects that more
    independent sources confirming the same risk compound it meaningfully.
    """
    if not signals:
        return 0.0

    n = len(signals)
    weighted_sum = sum(
        _severity_weight(s.severity) * max(s.sourceCredibility, 0.1)
        for s in signals
    )
    raw = weighted_sum / max(n, 1)

    # Use the dominant (highest-weighted) signal to pick the damping factor
    dominant = max(signals, key=lambda s: _severity_weight(s.severity))
    damping = _SEVERITY_DAMPING.get(dominant.severity, 0.85)

    # Volume bonus weighted by source credibility so that 10 junk articles
    # (credibility=0.2) contribute only 0.10, not 0.50.
    avg_credibility = sum(max(s.sourceCredibility, 0.1) for s in signals) / n
    score = min(1.0, raw * damping + n * 0.05 * avg_credibility)
    return round(score, 4)


def _compute_signal_confidence(signals: list[Signal]) -> float:
    """
    Compute data confidence from a list of signals.

    Formula:
      signal_volume_factor = min(1.0, N / 5.0)
      source_quality = avg(epistemicConfidence × sourceCredibility)
      confidence = volume × 0.4 + quality × 0.6

    Returns 0.0 when there are no signals (honest "no data").
    """
    if not signals:
        return 0.0

    n = len(signals)
    signal_volume_factor = min(1.0, n / 5.0)
    source_quality = sum(
        s.epistemicConfidence * max(s.sourceCredibility, 0.1)
        for s in signals
    ) / n
    confidence = signal_volume_factor * 0.4 + source_quality * 0.6
    return round(confidence, 4)


def _extract_top_factors(signals: list[Signal], default_msg: str) -> list[str]:
    """
    Extract the top 3 unique plain-English explanations from
    the highest-severity signals.
    """
    if not signals:
        return [default_msg]

    sorted_signals = sorted(
        signals,
        key=lambda s: _severity_weight(s.severity),
        reverse=True
    )
    factors = list(dict.fromkeys(
        (s.whyItMatters[:120] if s.whyItMatters else s.title[:120])
        for s in sorted_signals
    ))[:3]
    return factors


# ---------------------------------------------------------------------------
# Trend detection
# ---------------------------------------------------------------------------

def _determine_trend(score: float, previous_score: float | None) -> str:
    """
    Determine trend based on score movement.
    Requires >10% absolute change to register as worsening/improving.
    """
    if previous_score is None:
        return "stable"
    delta = score - previous_score
    if delta > 0.1:
        return "worsening"
    elif delta < -0.1:
        return "improving"
    return "stable"


# ---------------------------------------------------------------------------
# Altman Z-Score normalization
# ---------------------------------------------------------------------------

def _normalize_altman(z_score: float | None) -> float:
    """
    Convert Altman Z-Score to 0-1 risk score (inverted: lower Z = higher risk).

    Z-Score zones (standard Altman model):
      Z > 2.99 → "Safe Zone"     → risk ≈ 0.05
      1.81 < Z ≤ 2.99 → "Grey Zone" → risk ≈ 0.20-0.40
      Z ≤ 1.81 → "Distress Zone" → risk ≈ 0.65-0.90

    Linear interpolation within each zone for smooth transitions.
    """
    if z_score is None:
        return 0.0  # No data = no score (not 0.3 default)

    if z_score > 2.99:
        # Safe zone: risk drops from 0.20 to 0.05 as Z goes from 3.0 to 6.0+
        return round(max(0.05, 0.20 - (z_score - 2.99) * 0.05), 4)
    elif z_score > 1.81:
        # Grey zone: linear interpolation from 0.40 (at 1.81) to 0.20 (at 2.99)
        ratio = (z_score - 1.81) / (2.99 - 1.81)
        return round(0.40 - ratio * 0.20, 4)
    elif z_score > 1.0:
        # Lower distress: 0.65 to 0.40
        ratio = (z_score - 1.0) / (1.81 - 1.0)
        return round(0.65 - ratio * 0.25, 4)
    else:
        # Deep distress: 0.90 to 0.65
        ratio = max(0.0, z_score) / 1.0
        return round(0.90 - ratio * 0.25, 4)


# ---------------------------------------------------------------------------
# Main aggregation
# ---------------------------------------------------------------------------

def _compute_data_quality(
    total_signals: int,
    has_financial_data: bool,
    has_sanctions_data: bool,
    news_fetch_failed: bool = False,
) -> str:
    """
    Classify data coverage so the frontend can distinguish "verified safe"
    from "we don't know".

      sufficient:   5+ signals OR financial data with any signals
      limited:      1-4 signals (no financial data)
      insufficient: 0 signals and no financial data, OR news fetch failed with no other data
    """
    # If news fetching failed, downgrade quality since the absence of signals
    # is due to an API error, not genuinely clean news coverage.
    if news_fetch_failed and total_signals == 0 and not has_financial_data:
        return "insufficient"
    if total_signals >= 5 or (has_financial_data and total_signals >= 1):
        return "sufficient"
    if total_signals >= 1 or has_financial_data or has_sanctions_data:
        return "limited"
    return "insufficient"


def aggregate(
    signals: list[Signal],
    sanctions_hits: list[dict],
    altman_z: float | None = None,
    country: str = "",
    previous_profile: RiskProfile | None = None,
    category: str = "other",
    news_fetch_failed: bool = False,
) -> RiskProfile:
    """
    Aggregate all data sources into a single RiskProfile.

    Data flow:
      signals          → operational, reputational, cyber, (partial) financial/compliance/geopolitical
      sanctions        → compliance boost
      altman_z         → financial (hard data)
      country          → geopolitical baseline
      category         → dimension weight selection
      prev_profile     → trend detection
      news_fetch_failed → flag when GNews returned an error (vs. genuinely no news)
    """
    prev = previous_profile

    # Partition signals by category
    financial_signals = [s for s in signals if s.category == "financial"]
    operational_signals = [s for s in signals if s.category == "operational"]
    reputational_signals = [s for s in signals if s.category == "reputational"]
    compliance_signals = [s for s in signals if s.category == "compliance"]
    geopolitical_signals = [s for s in signals if s.category == "geopolitical"]
    cyber_signals = [s for s in signals if s.category == "cyber"]

    # ===== DATA QUALITY =====
    data_quality = _compute_data_quality(
        total_signals=len(signals),
        has_financial_data=altman_z is not None,
        has_sanctions_data=len(sanctions_hits) > 0,
        news_fetch_failed=news_fetch_failed,
    )

    # ===== FINANCIAL =====
    # Two data sources: Altman Z-Score (structured) + news signals (unstructured)
    fin_signal_score = _compute_signal_score(financial_signals)
    fin_signal_conf = _compute_signal_confidence(financial_signals)
    fin_factors = _extract_top_factors(financial_signals,
        "No public financial filings available for this private company.")

    altman_risk = _normalize_altman(altman_z)

    if altman_z is not None:
        if financial_signals:
            # Both data sources: 60% Altman + 40% news signals
            fin_score = altman_risk * 0.6 + fin_signal_score * 0.4
            fin_conf = 0.85 * 0.7 + fin_signal_conf * 0.3
        else:
            # Altman only — trust it more heavily (no news to dilute with)
            fin_score = altman_risk * 0.90
            fin_conf = 0.80
        fin_factors = [f"Altman Z-Score: {altman_z:.2f} ({'safe' if altman_z > 2.99 else 'grey zone' if altman_z > 1.81 else 'distress'})"] + fin_factors
    else:
        # No ticker data — rely solely on news signals
        fin_score = fin_signal_score
        fin_conf = fin_signal_conf
        if not financial_signals:
            fin_factors = ["No financial data available — no ticker mapped and no financial news found."]

    financial = RiskDimension(
        score=round(fin_score, 4),
        confidence=round(fin_conf, 4),
        trend=_determine_trend(fin_score, prev.financial.score if prev else None),
        topFactors=fin_factors,
    )

    # ===== OPERATIONAL =====
    ops_score = _compute_signal_score(operational_signals)
    ops_conf = _compute_signal_confidence(operational_signals)
    ops_factors = _extract_top_factors(operational_signals,
        "No operational issues detected in recent news coverage.")

    operational = RiskDimension(
        score=ops_score,
        confidence=ops_conf,
        trend=_determine_trend(ops_score, prev.operational.score if prev else None),
        topFactors=ops_factors,
    )

    # ===== REPUTATIONAL =====
    rep_score = _compute_signal_score(reputational_signals)
    rep_conf = _compute_signal_confidence(reputational_signals)
    rep_factors = _extract_top_factors(reputational_signals,
        "No reputational risks detected in recent news coverage.")

    reputational = RiskDimension(
        score=rep_score,
        confidence=rep_conf,
        trend=_determine_trend(rep_score, prev.reputational.score if prev else None),
        topFactors=rep_factors,
    )

    # ===== COMPLIANCE =====
    # Two data sources: news signals + OpenSanctions database
    comp_signal_score = _compute_signal_score(compliance_signals)
    comp_signal_conf = _compute_signal_confidence(compliance_signals)
    comp_factors = _extract_top_factors(compliance_signals,
        "No compliance issues detected in recent news coverage.")

    # Sanctions boost: each match adds 0.25 (capped at 1.0)
    sanctions_boost = min(1.0, len(sanctions_hits) * 0.25)

    if sanctions_hits:
        comp_score = min(1.0, comp_signal_score + sanctions_boost)
        # Sanctions database is high-confidence authoritative data
        comp_conf = max(comp_signal_conf, 0.90)
        sanction_names = [h["name"][:60] for h in sanctions_hits[:2]]
        comp_factors = [f"OpenSanctions match: {n}" for n in sanction_names] + comp_factors
    else:
        comp_score = comp_signal_score
        comp_conf = comp_signal_conf

    compliance = RiskDimension(
        score=round(comp_score, 4),
        confidence=round(comp_conf, 4),
        trend=_determine_trend(comp_score, prev.compliance.score if prev else None),
        topFactors=comp_factors,
    )

    # ===== GEOPOLITICAL =====
    # Two data sources: static country risk index + news signals
    geo_base = COUNTRY_RISK.get(country, DEFAULT_COUNTRY_RISK)
    geo_signal_score = _compute_signal_score(geopolitical_signals)
    geo_signal_conf = _compute_signal_confidence(geopolitical_signals)

    # Take max of baseline and signals — country risk is a floor
    geo_score = max(geo_base, geo_signal_score)

    # Country indices are published, reliable data — floor confidence at 0.45
    if geopolitical_signals:
        geo_conf = max(geo_signal_conf, 0.45)
        geo_factors = _extract_top_factors(geopolitical_signals,
            f"Baseline country risk for {country}: {geo_base:.0%}")
    else:
        geo_conf = 0.45  # Country index alone gives moderate confidence
        geo_factors = [f"Baseline country risk for {country or 'unknown'}: {geo_base:.0%}"]

    geopolitical = RiskDimension(
        score=round(geo_score, 4),
        confidence=round(geo_conf, 4),
        trend=_determine_trend(geo_score, prev.geopolitical.score if prev else None),
        topFactors=geo_factors,
    )

    # ===== CYBER =====
    cyber_score = _compute_signal_score(cyber_signals)
    cyber_conf = _compute_signal_confidence(cyber_signals)
    cyber_factors = _extract_top_factors(cyber_signals,
        "No cyber incidents detected in recent news coverage.")

    cyber = RiskDimension(
        score=cyber_score,
        confidence=cyber_conf,
        trend=_determine_trend(cyber_score, prev.cyber.score if prev else None),
        topFactors=cyber_factors,
    )

    # ===== OVERALL SCORE =====
    # Category-aware weighted sum of all 6 dimensions
    weights = get_dimension_weights(category)

    dimensions = {
        "financial": financial,
        "operational": operational,
        "reputational": reputational,
        "compliance": compliance,
        "geopolitical": geopolitical,
        "cyber": cyber,
    }

    weighted_sum = sum(dimensions[dim].score * weights.get(dim, 0.0) for dim in dimensions)
    max_dim_score = max(dimensions[dim].score for dim in dimensions)

    # Blend weighted average with worst-case dimension so a single severe
    # dimension cannot be averaged away by zero-signal dimensions.
    overall = round(0.75 * weighted_sum + 0.25 * max_dim_score, 4)

    # ===== OVERALL CONFIDENCE =====
    # Weighted-average of dimension confidences, but only from dimensions that
    # have some data.  Dimensions with zero confidence (= no data) are excluded
    # so they don't dilute the metric.  If NO dimension has data, confidence = 0.
    dims_with_data = {dim: d for dim, d in dimensions.items() if d.confidence > 0}
    if dims_with_data:
        data_weight_sum = sum(weights.get(dim, 0.0) for dim in dims_with_data)
        if data_weight_sum > 0:
            overall_confidence = round(
                sum(dimensions[dim].confidence * weights.get(dim, 0.0) for dim in dims_with_data) / data_weight_sum,
                4,
            )
        else:
            overall_confidence = 0.0
    else:
        overall_confidence = 0.0

    # ===== SAFETY FLOORS =====
    # Graduated floors so a single severe dimension cannot be averaged to "low".
    if max_dim_score >= 0.80:
        overall = max(overall, 0.50)       # At least medium
    elif max_dim_score >= 0.60:
        overall = max(overall, 0.35)       # Near-medium

    # ===== UNCERTAINTY FLOOR =====
    # When we have insufficient data, "unknown" is not the same as "safe".
    # Apply a modest floor so these suppliers don't appear deceptively green.
    if data_quality == "insufficient":
        # No signals, no financial data — we genuinely don't know the risk.
        # Floor at 0.25 (low-end but not zero) so the UI doesn't show "0% safe".
        overall = max(overall, 0.25)
        if overall_confidence == 0.0:
            overall_confidence = 0.05  # Tiny confidence: "we have almost nothing"

    return RiskProfile(
        overall=round(overall, 4),
        overallLabel=risk_label(overall),
        overallConfidence=round(overall_confidence, 4),
        dataQuality=data_quality,
        financial=financial,
        operational=operational,
        reputational=reputational,
        compliance=compliance,
        geopolitical=geopolitical,
        cyber=cyber,
    )
