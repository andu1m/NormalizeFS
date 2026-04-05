"""
Signal classifier — rule-based engine that converts raw GNews articles
into structured Signal objects matching the frontend contract.

Category-aware: adjusts severity and relevance based on the supplier's
business category (IT, industrial, security, etc.).

An article may produce signals in MORE THAN ONE category when its text
strongly matches multiple keyword sets. This correctly propagates a single
event (e.g. bank fraud) into all dimensions it affects (compliance,
financial, reputational) rather than forcing a single-winner classification.
"""
import uuid
import re
from datetime import datetime, timezone
from src.domain.models import Signal
from src.data.supplier_categories import get_severity_boosts, CATEGORY_SEVERITY_BOOSTS


def _recency_factor(published_at: str) -> float:
    """
    Return a recency multiplier in [0.5, 1.0].
    Articles < 30 days old → 1.0
    Articles 30–180 days  → linear decay to 0.7
    Articles > 180 days   → 0.5
    Recent events are more actionable for procurement decisions.
    """
    try:
        dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        age_days = (datetime.now(timezone.utc) - dt).days
    except (ValueError, TypeError):
        return 0.8  # Unknown date — moderate penalty

    if age_days <= 30:
        return 1.0
    elif age_days <= 180:
        return 1.0 - (age_days - 30) / 150 * 0.3   # 1.0 → 0.7
    else:
        return max(0.5, 0.7 - (age_days - 180) / 365 * 0.2)


# ----- Keyword maps for classification -----

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "financial": [
        "revenue", "profit", "loss", "earnings", "bankruptcy", "debt",
        "credit", "downgrade", "default", "quarterly", "financial",
        "stock", "share price", "dividend", "liquidity", "cash flow",
        "write-off", "impairment", "audit", "sec filing", "investor",
        "market cap", "valuation", "funding", "ipo", "delisted",
        # financial-crime terms that also carry direct financial risk
        "fraud", "embezzlement", "misappropriation", "asset freeze",
        "frozen accounts", "accounting irregularity", "insolvency",
        "financial crime", "fictitious transactions", "bank fraud",
    ],
    "operational": [
        "factory", "shutdown", "strike", "supply chain", "production",
        "delay", "shortage", "logistics", "warehouse", "recall",
        "manufacturing", "disruption", "outage", "plant", "delivery",
        "capacity", "workforce", "layoff", "fired", "restructuring",
        "service disruption", "downtime", "staffing",
    ],
    "reputational": [
        "scandal", "lawsuit", "allegation", "controversy", "backlash",
        "protest", "boycott", "ethics", "misconduct", "whistleblower",
        "resignation", "ceo", "cfo", "investigation", "accused",
        "public outrage", "criticism", "reputation", "brand damage",
        "social media backlash", "consumer complaint",
    ],
    "compliance": [
        "sanction", "embargo", "regulatory", "violation", "fine",
        "penalty", "compliance", "anti-trust", "bribery", "corruption",
        "tax evasion", "money laundering", "fraud", "indictment",
        "watchlist", "blacklist", "esg", "environmental",
        "sec inquiry", "fda warning", "gdpr", "ftc",
        "fraudulent", "criminal charges", "arrested", "convicted",
    ],
    "geopolitical": [
        "war", "conflict", "political", "government", "tariff",
        "trade war", "coup", "instability", "election", "regime",
        "territory", "border", "diplomatic", "nato", "un resolution",
        "sanctions regime", "export control", "nationalization",
    ],
    "cyber": [
        "ransomware", "breach", "hack", "cyber", "data leak",
        "phishing", "malware", "vulnerability", "dark web",
        "credential", "ddos", "encryption", "security incident",
        "zero-day", "cve", "exploit", "patch", "cisa",
    ],
}

# Minimum match strength for a category to produce a signal.
# Primary category (highest count) always qualifies; secondary categories
# need at least this strength so purely tangential mentions are ignored.
_SECONDARY_CATEGORY_THRESHOLD = 0.15

_SEVERITY_KEYWORDS: dict[str, list[str]] = {
    "critical": [
        "bankruptcy", "shutdown", "sanctions", "indictment", "breach",
        "ransomware", "suspended", "halted", "collapsed", "fraud",
        "fatal", "explosion", "criminal", "arrested", "convicted",
        "fraudulent", "asset freeze", "frozen accounts",
    ],
    "high": [
        "lawsuit", "investigation", "downgrade", "strike", "recall",
        "scandal", "violation", "fine", "layoff", "accused",
        "warning letter", "class action", "probe", "allegation",
    ],
    "medium": [
        "concern", "delay", "declining", "warning", "review",
        "questions", "monitoring", "risk", "challenge", "dispute",
        "restructuring", "under review",
    ],
}

_EPISTEMIC_FACT_INDICATORS = [
    "reported", "confirmed", "filed", "announced", "published",
    "according to", "statement", "press release", "official",
    "quarterly report", "sec filing", "court document",
    "disclosed", "registered", "documented",
]

_EPISTEMIC_OPINION_INDICATORS = [
    "i think", "i believe", "in my opinion", "analysts say",
    "could be", "might", "speculation", "rumor", "sources say",
    "allegedly", "unconfirmed", "appears to", "seems",
    "predicted", "forecast", "expected to",
]


def _score_all_categories(text: str) -> dict[str, float]:
    """
    Score every category against the text and return a {category: strength} dict.
    strength = min(keyword_count / 3, 1.0) — same normalisation as before.
    """
    text_lower = text.lower()
    scores: dict[str, float] = {}
    for category, keywords in _CATEGORY_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in text_lower)
        if count > 0:
            scores[category] = min(count / 3.0, 1.0)
    return scores


def _classify_source_type(source_name: str, url: str) -> str:
    """Map a publisher name/URL to our sourceType enum."""
    name_lower = (source_name + " " + url).lower()

    if any(kw in name_lower for kw in ["reuters", "ap news", "bloomberg", "wsj", "financial times", "bbc"]):
        return "news_wire"
    elif any(kw in name_lower for kw in ["sec.gov", "edgar", "gov.", "official", "filing"]):
        return "official_filing"
    elif any(kw in name_lower for kw in ["blog", "medium.com", "substack", "wordpress"]):
        return "blog"
    elif any(kw in name_lower for kw in ["twitter", "reddit", "facebook", "linkedin", "x.com"]):
        return "social_media"
    elif any(kw in name_lower for kw in ["report", "research", "analysis", "whitepaper"]):
        return "industry_report"
    else:
        return "news_wire"


def _classify_epistemic(text: str) -> tuple[str, float]:
    """Classify whether text is fact, opinion, or inference."""
    text_lower = text.lower()

    fact_hits = sum(1 for kw in _EPISTEMIC_FACT_INDICATORS if kw in text_lower)
    opinion_hits = sum(1 for kw in _EPISTEMIC_OPINION_INDICATORS if kw in text_lower)

    if fact_hits > opinion_hits and fact_hits >= 2:
        return "fact", min(0.5 + fact_hits * 0.1, 0.95)
    elif opinion_hits > fact_hits:
        return "opinion", min(0.5 + opinion_hits * 0.1, 0.90)
    else:
        return "inference", 0.5


def _apply_category_severity_boost(
    text: str, base_severity: str, category: str
) -> str:
    """
    Boost severity if the article contains keywords that are particularly
    dangerous for this supplier category.
    E.g., "breach" is critical for IT suppliers but only medium for industrial.
    """
    boosts = CATEGORY_SEVERITY_BOOSTS.get(category, {})
    if not boosts:
        return base_severity

    text_lower = text.lower()
    severity_rank = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    best_rank = severity_rank.get(base_severity, 0)

    for keyword, boosted_severity in boosts.items():
        if keyword.lower() in text_lower:
            boosted_rank = severity_rank.get(boosted_severity, 0)
            if boosted_rank > best_rank:
                best_rank = boosted_rank

    rank_to_severity = {0: "low", 1: "medium", 2: "high", 3: "critical"}
    return rank_to_severity[best_rank]


def _get_base_severity(text: str) -> str:
    """Determine severity from keyword matches across severity tiers."""
    text_lower = text.lower()
    for severity in ("critical", "high", "medium"):
        if any(kw in text_lower for kw in _SEVERITY_KEYWORDS[severity]):
            return severity
    return "low"


def _generate_why_it_matters(
    signal_category: str, severity: str, title: str, category: str
) -> str:
    """Generate a plain-English explanation for procurement buyers."""
    explanations = {
        "financial": {
            "critical": "Severe financial distress detected — evaluate alternative suppliers immediately.",
            "high": "Significant financial risk signals — may impact supplier's ability to fulfill contracts.",
            "medium": "Moderate financial concerns — monitor closely for escalation.",
            "low": "Minor financial activity noted — no immediate action required.",
        },
        "operational": {
            "critical": "Major operational disruption — supply delivery at immediate risk.",
            "high": "Operational issues could cause significant delays to your supply chain.",
            "medium": "Operational challenges detected — plan contingency if situation worsens.",
            "low": "Routine operational news — standard awareness only.",
        },
        "reputational": {
            "critical": "Major reputational crisis — associating with this supplier carries significant brand risk.",
            "high": "Reputational concerns raised — review supplier relationship policies.",
            "medium": "Some negative press — monitor public sentiment trajectory.",
            "low": "Minor reputational mentions — unlikely to impact business relationship.",
        },
        "compliance": {
            "critical": "Compliance violation could result in legal exposure for your organization.",
            "high": "Regulatory attention on this supplier — review contractual indemnification clauses.",
            "medium": "Compliance concerns emerging — ensure supplier's certifications are current.",
            "low": "Routine regulatory activity — no action required.",
        },
        "geopolitical": {
            "critical": "Geopolitical risk directly threatens operations in supplier's region.",
            "high": "Political instability may disrupt supplier's operations or trade routes.",
            "medium": "Geopolitical developments to watch — could affect future supply planning.",
            "low": "Background geopolitical activity — standard monitoring sufficient.",
        },
        "cyber": {
            "critical": "Active cyber incident — supplier's data and systems may be compromised.",
            "high": "Cybersecurity vulnerabilities expose your shared data to significant risk.",
            "medium": "Cyber hygiene concerns — request supplier's latest security audit.",
            "low": "Minor cyber activity noted — maintain standard security protocols.",
        },
    }

    base = explanations.get(signal_category, {}).get(
        severity, f"Signal related to {signal_category} detected: {title[:80]}"
    )

    # Add category-specific context
    category_context = {
        "it_software": " For an IT/software supplier, this indicates data and service continuity impacts are amplified.",
        "security_services": " For a security services provider, this indicates operational reliability is critical.",
        "industrial_engineering": " For an industrial supplier, this indicates production disruptions directly affect your supply chain.",
        "lab_scientific": " For a lab/scientific equipment supplier, this indicates regulatory compliance is paramount.",
        "professional_services": " For a professional services firm, this indicates independence and integrity concerns may affect audit/advisory reliability.",
    }

    extra = category_context.get(category, "")
    if severity in ("critical", "high") and extra:
        return base + extra
    return base


def _build_signal(
    article: dict,
    supplier_id: str,
    signal_category: str,
    severity: str,
    relevance: float,
    epistemic: str,
    epistemic_conf: float,
    source_type: str,
    why: str,
) -> Signal:
    """Assemble a Signal object from pre-computed fields."""
    title = article.get("title", "")
    description = article.get("description", "")
    source_cred = article.get("sourceCredibility", 0.5)
    raw_date = article.get("publishedAt", "")
    try:
        date_str = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError):
        date_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")

    return Signal(
        id=f"sig-{uuid.uuid4().hex[:12]}",
        supplierId=supplier_id,
        title=title[:200],
        summary=(description or title)[:300],
        source=article.get("sourceName", "Unknown"),
        sourceType=source_type,
        url=article.get("url", ""),
        sourceCredibility=round(source_cred, 2),
        date=date_str,
        relevanceScore=round(relevance, 2),
        category=signal_category,
        severity=severity,
        epistemic=epistemic,
        epistemicConfidence=round(epistemic_conf, 2),
        whyItMatters=why,
    )


def classify(
    article: dict,
    supplier_id: str,
    category: str = "other",
) -> list[Signal]:
    """
    Classify a raw GNews article into one or more structured Signals.

    Returns a list (possibly empty if the article is noise). A single article
    can produce signals in multiple risk categories when its text strongly
    matches more than one keyword set — e.g. a bank-fraud article will produce
    signals for both 'compliance' and 'financial' and 'reputational'.

    Args:
        article: Raw enriched article dict from GNewsConnector
        supplier_id: Internal supplier ID (e.g., "sup-1")
        category: Business category slug (e.g., "it_software")
    """
    title = article.get("title", "")
    description = article.get("description", "")
    content = article.get("content", "")
    full_text = f"{title} {description} {content}"

    # Score all categories against full article text
    category_scores = _score_all_categories(full_text)
    if not category_scores:
        return []

    # Determine the primary (highest-strength) category
    primary_category = max(category_scores, key=lambda c: category_scores[c])
    primary_strength = category_scores[primary_category]

    # Collect all categories to produce signals for:
    # - Always include primary
    # - Include any secondary category that meets the threshold
    matched_categories: list[tuple[str, float]] = []
    for cat, strength in category_scores.items():
        if cat == primary_category:
            matched_categories.append((cat, strength))
        elif strength >= _SECONDARY_CATEGORY_THRESHOLD:
            matched_categories.append((cat, strength))

    if not matched_categories:
        return []

    # Shared classification for the article
    base_severity = _get_base_severity(full_text)
    # Apply category boost using the primary category (supplier's domain)
    severity = _apply_category_severity_boost(full_text, base_severity, category)
    epistemic, epistemic_conf = _classify_epistemic(full_text)
    source_type = _classify_source_type(
        article.get("sourceName", ""),
        article.get("url", "")
    )
    source_cred = article.get("sourceCredibility", 0.5)

    recency = _recency_factor(article.get("publishedAt", ""))

    signals: list[Signal] = []
    for sig_category, strength in matched_categories:
        # Relevance = keyword strength × 0.5 + source credibility × 0.3 + recency × 0.2
        # Secondary categories are discounted by 0.75 to avoid overshadowing primary.
        base_relevance = strength * 0.5 + source_cred * 0.3 + recency * 0.2
        if sig_category == primary_category:
            relevance = min(1.0, base_relevance)
        else:
            relevance = min(1.0, base_relevance * 0.75)

        why = _generate_why_it_matters(sig_category, severity, title, category)

        signals.append(_build_signal(
            article=article,
            supplier_id=supplier_id,
            signal_category=sig_category,
            severity=severity,
            relevance=relevance,
            epistemic=epistemic,
            epistemic_conf=epistemic_conf,
            source_type=source_type,
            why=why,
        ))

    return signals
