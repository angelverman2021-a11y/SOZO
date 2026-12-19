"""Deterministic SOS Priority & Emergency Triage Engine."""

from dataclasses import dataclass
from typing import Optional

from app.api.v1.contracts import PriorityTier, SosCategory, TraumaSeverity


TRAUMA_WEIGHTS: dict[TraumaSeverity, float] = {
    TraumaSeverity.NONE: 0.0,
    TraumaSeverity.MINOR: 12.0,
    TraumaSeverity.MODERATE: 25.0,
    TraumaSeverity.SEVERE: 38.0,
    TraumaSeverity.LIFE_THREATENING: 50.0,
}

CATEGORY_BASE_WEIGHTS: dict[SosCategory, float] = {
    SosCategory.MEDICAL: 18.0,
    SosCategory.RESCUE: 20.0,
    SosCategory.EVACUATION: 16.0,
    SosCategory.FOOD_WATER: 10.0,
    SosCategory.SHELTER: 8.0,
    SosCategory.OTHER: 5.0,
}


@dataclass(frozen=True)
class TriageInput:
    category: SosCategory
    trauma_severity: TraumaSeverity = TraumaSeverity.NONE
    headcount: int = 1
    vulnerable_count: int = 0
    flood_depth_cm: Optional[int] = None
    requires_oxygen: bool = False
    requires_insulin: bool = False
    wait_minutes: int = 0


def compute_priority(data: TriageInput) -> tuple[float, PriorityTier]:
    """Compute a bounded [0, 100] triage score and severity tier."""
    score = CATEGORY_BASE_WEIGHTS.get(data.category, 5.0)
    score += TRAUMA_WEIGHTS.get(data.trauma_severity, 0.0)

    # Vulnerable individuals (elderly, infants, pregnant) & group size
    score += min(12.0, data.vulnerable_count * 4.0)
    score += min(8.0, max(0, data.headcount - 1) * 1.5)

    # Environmental hazard (flood depth)
    if data.flood_depth_cm is not None and data.flood_depth_cm > 0:
        score += min(15.0, data.flood_depth_cm / 15.0)

    # Critical medical dependency boost
    if data.requires_oxygen:
        score += 12.0
    if data.requires_insulin:
        score += 8.0

    # Time-waiting escalation (capped)
    score += min(10.0, data.wait_minutes / 30.0)

    bounded = round(min(100.0, max(0.0, score)), 2)

    if bounded >= 75.0:
        tier = PriorityTier.CRITICAL
    elif bounded >= 50.0:
        tier = PriorityTier.HIGH
    elif bounded >= 25.0:
        tier = PriorityTier.MEDIUM
    else:
        tier = PriorityTier.LOW

    return bounded, tier
