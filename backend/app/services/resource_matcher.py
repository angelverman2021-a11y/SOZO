"""Medical Resource Matching & Inventory Allocation Service Interface."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CampCandidate:
    camp_id: UUID
    name: str
    distance_km: float
    available_stock: dict[str, int]


@dataclass(frozen=True)
class AllocationResult:
    matched_camp_id: UUID
    matched_camp_name: str
    distance_km: float
    allocated_items: dict[str, int]
    unfulfilled_items: dict[str, int]


def match_nearest_camp(
    required_items: dict[str, int],
    candidates: list[CampCandidate],
) -> AllocationResult | None:
    """
    Select the nearest operational camp that maximizes fulfillment of required items.
    Planned: integrate with PostGIS ST_DWithin query and rescue_teams availability.
    """
    if not candidates:
        return None

    def score_candidate(camp: CampCandidate) -> tuple[int, float]:
        fulfilled_count = sum(
            min(qty, camp.available_stock.get(item, 0))
            for item, qty in required_items.items()
        )
        # Higher fulfillment first, then shorter distance
        return (-fulfilled_count, camp.distance_km)

    best = min(candidates, key=score_candidate)
    allocated: dict[str, int] = {}
    unfulfilled: dict[str, int] = {}

    for item, qty in required_items.items():
        avail = best.available_stock.get(item, 0)
        take = min(qty, avail)
        if take > 0:
            allocated[item] = take
        if qty - take > 0:
            unfulfilled[item] = qty - take

    return AllocationResult(
        matched_camp_id=best.camp_id,
        matched_camp_name=best.name,
        distance_km=best.distance_km,
        allocated_items=allocated,
        unfulfilled_items=unfulfilled,
    )
