"""
Domain models matching the exact JSON contract the React frontend expects.
Uses Pydantic for validation and serialization.

Score semantics:
  - score: 0.0 = no risk detected, 1.0 = critical risk
  - confidence: 0.0 = no data available, 1.0 = fully verified from multiple high-credibility sources
  - trend: direction of score movement compared to last snapshot (>10% delta)
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal


class RiskDimension(BaseModel):
    score: float = Field(ge=0.0, le=1.0, description="0 = safe, 1 = critical")
    confidence: float = Field(ge=0.0, le=1.0, description="Data reliability")
    trend: Literal["improving", "stable", "worsening"] = "stable"
    topFactors: list[str] = Field(default_factory=list, description="Plain-English explanations")


class RiskProfile(BaseModel):
    overall: float = Field(ge=0.0, le=1.0)
    overallLabel: Literal["low", "medium", "high", "critical"] = "low"
    overallConfidence: float = Field(ge=0.0, le=1.0, default=0.0, description="Weighted aggregate of dimension confidences")
    dataQuality: Literal["sufficient", "limited", "insufficient"] = Field(
        default="insufficient",
        description="Data coverage indicator: sufficient (5+ signals or financial data), limited (1-4 signals), insufficient (no signals and no financial data)",
    )
    financial: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))
    operational: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))
    reputational: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))
    compliance: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))
    geopolitical: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))
    cyber: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.0))


class Signal(BaseModel):
    id: str
    supplierId: str
    title: str
    summary: str
    source: str
    sourceType: Literal["official_filing", "news_wire", "industry_report", "blog", "social_media"] = "news_wire"
    url: str = ""
    sourceCredibility: float = Field(ge=0.0, le=1.0, default=0.5)
    date: str
    relevanceScore: float = Field(ge=0.0, le=1.0)
    category: Literal["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"] = "operational"
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    epistemic: Literal["fact", "opinion", "inference"] = "inference"
    epistemicConfidence: float = Field(ge=0.0, le=1.0, default=0.5)
    whyItMatters: str = ""


class ChangeEvent(BaseModel):
    id: str
    supplierId: str
    type: Literal["new", "changed", "resolved"] = "new"
    dimension: str
    before: Optional[str] = None
    after: str
    detectedAt: str
    explanation: str
    severity: Literal["low", "medium", "high", "critical"] = "medium"


class FinancialMetrics(BaseModel):
    ticker: Optional[str] = None
    currency: str = "EUR"
    price: float = 0.0
    change: float = 0.0
    market_cap: float = 0.0
    total_revenue: float = 0.0
    ebit: float = 0.0
    total_assets: float = 0.0
    total_liabilities: float = 0.0


class FilteredArticle(BaseModel):
    """An article that was classified as noise and filtered out — kept for transparency."""
    title: str
    source: str
    url: str = ""
    date: str = ""
    filterReason: str  # Human-readable reason: "No keyword match", "Low confidence (0.32)", etc.


class SupplierReport(BaseModel):
    id: str
    name: str
    parentName: str = ""
    category: str = ""
    country: str = ""
    countryName: str = ""
    city: str = ""
    street: str = ""
    riskProfile: RiskProfile = Field(default_factory=RiskProfile)
    signals: list[Signal] = Field(default_factory=list)
    changes: list[ChangeEvent] = Field(default_factory=list)
    filteredArticles: list[FilteredArticle] = Field(default_factory=list)
    financialMetrics: Optional[FinancialMetrics] = None
    websiteUrl: str = ""
    phone: str = ""
    rateLimited: bool = Field(default=False, description="True when GNews hit 429/503 — eligible for retry")


def risk_label(score: float) -> Literal["low", "medium", "high", "critical"]:
    """Convert 0-1 float to risk label.
    
    Thresholds:
      [0.0, 0.4) = low
      [0.4, 0.6) = medium
      [0.6, 0.8) = high
      [0.8, 1.0] = critical
    """
    if score >= 0.8:
        return "critical"
    elif score >= 0.6:
        return "high"
    elif score >= 0.4:
        return "medium"
    return "low"
