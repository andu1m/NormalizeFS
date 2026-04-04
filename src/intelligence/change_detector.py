"""
Change detector — compares current vs. previous supplier risk snapshots
and generates ChangeEvent objects for the frontend.
"""
import json
import uuid
from pathlib import Path
from datetime import datetime
from src.domain.models import RiskProfile, ChangeEvent, risk_label

_SNAPSHOTS_DIR = Path(__file__).parent.parent / "data" / "snapshots"


def _ensure_dir():
    _SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)


def load_previous_profile(supplier_id: str) -> RiskProfile | None:
    """Load the last saved risk profile for a supplier."""
    _ensure_dir()
    path = _SNAPSHOTS_DIR / f"{supplier_id}.json"
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return RiskProfile(**data)
    except (json.JSONDecodeError, Exception):
        return None


def save_profile(supplier_id: str, profile: RiskProfile) -> None:
    """Save the current risk profile as a snapshot for future comparison."""
    _ensure_dir()
    path = _SNAPSHOTS_DIR / f"{supplier_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(profile.model_dump(), f, indent=2)


def detect_changes(
    supplier_id: str,
    old_profile: RiskProfile | None,
    new_profile: RiskProfile,
) -> list[ChangeEvent]:
    """
    Compare old vs. new RiskProfile and generate ChangeEvent objects
    for any dimension that shifted significantly (>10%).
    """
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    changes: list[ChangeEvent] = []

    if old_profile is None:
        # First run — everything is "new"
        for dim_name in ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]:
            dim = getattr(new_profile, dim_name)
            if dim.score > 0.3:  # Only report non-trivial new findings
                changes.append(ChangeEvent(
                    id=f"chg-{uuid.uuid4().hex[:12]}",
                    supplierId=supplier_id,
                    type="new",
                    dimension=dim_name.capitalize(),
                    before=None,
                    after=f"{dim_name.capitalize()} score: {dim.score:.0%} ({risk_label(dim.score)})",
                    detectedAt=now,
                    explanation=f"Initial assessment recorded a {risk_label(dim.score)} {dim_name} risk level.",
                    severity=risk_label(dim.score),
                ))
        return changes

    # Compare each dimension
    dimensions = ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]
    for dim_name in dimensions:
        old_dim = getattr(old_profile, dim_name)
        new_dim = getattr(new_profile, dim_name)
        delta = new_dim.score - old_dim.score

        if abs(delta) < 0.10:
            continue  # Not significant enough to report

        if delta > 0:
            # Worsening
            change_type = "changed"
            explanation = (
                f"{dim_name.capitalize()} risk increased from {old_dim.score:.0%} to {new_dim.score:.0%}. "
                f"Key factors: {'; '.join(new_dim.topFactors[:2])}"
            )
        else:
            # Improving — could be "resolved" if dropping below 0.3
            change_type = "resolved" if new_dim.score < 0.3 else "changed"
            explanation = (
                f"{dim_name.capitalize()} risk decreased from {old_dim.score:.0%} to {new_dim.score:.0%}. "
                f"{'This risk appears to be resolved.' if change_type == 'resolved' else 'Situation improving but still elevated.'}"
            )

        changes.append(ChangeEvent(
            id=f"chg-{uuid.uuid4().hex[:12]}",
            supplierId=supplier_id,
            type=change_type,
            dimension=dim_name.capitalize(),
            before=f"{dim_name.capitalize()} score: {old_dim.score:.0%} ({risk_label(old_dim.score)})",
            after=f"{dim_name.capitalize()} score: {new_dim.score:.0%} ({risk_label(new_dim.score)})",
            detectedAt=now,
            explanation=explanation,
            severity=risk_label(new_dim.score),
        ))

    return changes
