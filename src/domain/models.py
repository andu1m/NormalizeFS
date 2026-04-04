"""
Domain models matching the exact JSON contract the React frontend expects.
Uses Pydantic for validation and serialization.
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from enum import Enum


class RiskDimension(BaseModel):
    score: float = Field(ge=0.0, le=1.0, description="0 = safe, 1 = critical")
    confidence: float = Field(ge=0.0, le=1.0, description="Data reliability")
    trend: Literal["improving", "stable", "worsening"] = "stable"
    topFactors: list[str] = Field(default_factory=list, description="Plain-English explanations")


class RiskProfile(BaseModel):
    overall: float = Field(ge=0.0, le=1.0)
    overallLabel: Literal["low", "medium", "high", "critical"] = "low"
    financial: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))
    operational: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))
    reputational: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))
    compliance: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))
    geopolitical: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))
    cyber: RiskDimension = Field(default_factory=lambda: RiskDimension(score=0.0, confidence=0.5))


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


def risk_label(score: float) -> Literal["low", "medium", "high", "critical"]:
    """Convert 0-1 float to risk label."""
    if score >= 0.8:
        return "critical"
    elif score >= 0.6:
        return "high"
    elif score >= 0.4:
        return "medium"
    return "low"
