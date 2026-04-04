"""
Change detector — compares current vs. previous supplier risk snapshots
and generates ChangeEvent objects for the frontend.
"""
import uuid
from datetime import datetime
from src.domain.models import RiskProfile, ChangeEvent, risk_label
from src.db import supabase_client


def load_previous_profile(supplier_id: str) -> RiskProfile | None:
    """Load the last saved risk profile for a supplier from Supabase."""
    data = supabase_client.snapshot_get(supplier_id)
    if data is None:
        return None
    try:
        return RiskProfile(**data)
    except Exception:
        return None


def save_profile(supplier_id: str, profile: RiskProfile) -> None:
    """Save the current risk profile to Supabase for future comparison."""
    supabase_client.snapshot_set(supplier_id, profile.model_dump())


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
