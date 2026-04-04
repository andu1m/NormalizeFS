from dataclasses import dataclass
from typing import Optional


@dataclass
class Supplier:
    id: str
    name: str
    cui: Optional[str] = None


@dataclass
class RiskScore:
    financial: float
    operational: float
    reputational: float
    compliance: float

    @property
    def aggregated(self) -> float:
        return self.financial + self.operational + self.reputational + self.compliance
