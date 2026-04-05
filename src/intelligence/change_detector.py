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

    # Buyer-facing impact templates per dimension
    _WORSENING_IMPACT = {
        "financial": "This may affect the supplier's ability to fulfill orders, maintain pricing, or absorb cost shocks — review contract payment terms and consider dual-sourcing.",
        "operational": "Supply delivery reliability is at risk. Consider activating contingency suppliers or increasing safety stock.",
        "reputational": "Associating with this supplier may carry brand risk. Review public-facing contracts and co-marketing agreements.",
        "compliance": "Regulatory or legal exposure detected. Verify the supplier's certifications are current and review indemnification clauses in your contract.",
        "geopolitical": "Instability in the supplier's operating region may disrupt logistics or trigger trade restrictions. Assess alternative sourcing routes.",
        "cyber": "Cybersecurity incidents at this supplier could expose shared data or integrated systems. Request the latest security audit and review data-sharing agreements.",
    }
    _IMPROVING_IMPACT = {
        "financial": "Financial pressure on this supplier appears to be easing. Continue standard monitoring.",
        "operational": "Operational disruptions appear to be resolving. Confirm with your supplier contact before reducing safety stock.",
        "reputational": "Reputational concerns are subsiding. No immediate action required.",
        "compliance": "Compliance issues appear to be clearing. Verify certifications remain valid before the next contract renewal.",
        "geopolitical": "Geopolitical pressure in the supplier's region is stabilising. Resume normal planning horizon.",
        "cyber": "Cyber risk indicators have decreased. Continue standard data-sharing protocols.",
    }

    if old_profile is None:
        # First run — everything is "new"
        for dim_name in ["financial", "operational", "reputational", "compliance", "geopolitical", "cyber"]:
            dim = getattr(new_profile, dim_name)
            if dim.score > 0.3:  # Only report non-trivial new findings
                label = risk_label(dim.score)
                impact = _WORSENING_IMPACT.get(dim_name, "")
                top_factor = dim.topFactors[0] if dim.topFactors else ""
                explanation = (
                    f"Initial assessment flags {label.upper()} {dim_name} risk for this supplier. "
                    f"{f'Evidence: {top_factor}. ' if top_factor else ''}"
                    f"{impact}"
                )
                changes.append(ChangeEvent(
                    id=f"chg-{uuid.uuid4().hex[:12]}",
                    supplierId=supplier_id,
                    type="new",
                    dimension=dim_name.capitalize(),
                    before=None,
                    after=f"{dim_name.capitalize()} risk: {label} ({dim.score:.0%})",
                    detectedAt=now,
                    explanation=explanation,
                    severity=label,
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

        old_label = risk_label(old_dim.score)
        new_label = risk_label(new_dim.score)

        if delta > 0:
            # Worsening
            change_type = "changed"
            top_factors = "; ".join(new_dim.topFactors[:2]) if new_dim.topFactors else "see signal feed for details"
            impact = _WORSENING_IMPACT.get(dim_name, "")
            explanation = (
                f"{dim_name.capitalize()} risk escalated from {old_label} to {new_label} "
                f"({old_dim.score:.0%} → {new_dim.score:.0%}). "
                f"Driving factors: {top_factors}. "
                f"{impact}"
            )
        else:
            # Improving — could be "resolved" if dropping below 0.3
            change_type = "resolved" if new_dim.score < 0.3 else "changed"
            impact = _IMPROVING_IMPACT.get(dim_name, "")
            explanation = (
                f"{dim_name.capitalize()} risk moved from {old_label} to {new_label} "
                f"({old_dim.score:.0%} → {new_dim.score:.0%}). "
                f"{impact}"
            )

        changes.append(ChangeEvent(
            id=f"chg-{uuid.uuid4().hex[:12]}",
            supplierId=supplier_id,
            type=change_type,
            dimension=dim_name.capitalize(),
            before=f"{old_label} ({old_dim.score:.0%})",
            after=f"{new_label} ({new_dim.score:.0%})",
            detectedAt=now,
            explanation=explanation,
            severity=new_label,
        ))

    return changes
