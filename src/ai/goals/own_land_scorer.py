"""Scorer for a territorial body's rounds of its own land (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND)."""
from __future__ import annotations

from typing import Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.own_land_settings import own_land_settings
from src.core.arrival import has_arrived
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import OWN_LAND_TARGET_ID, GoalKind, ObjectiveKind
from src.engine.legality import LegalityServiceV2
from src.engine.own_land import aim_point, point_reached_this_period, territory_drive
from src.strategy.destination_suppression import propose_target


def _usable_aim(body: EntityState, state: AuthoritativeState) -> Optional[Tuple[float, float]]:
    """The first point of the rounds, from this period's on, the body can stand on and has not given up on; None when it has none."""
    settings = own_land_settings()
    purpose = objective_walk_purpose(GoalKind.OWN_LAND)   # the walk's, whatever project is current: a give-up of this walk is filed under it
    for ahead in range(settings.rounds_points):
        point = aim_point(body, state.tick + ahead * settings.point_period_ticks)
        if point is None:
            return None
        if LegalityServiceV2.is_statically_open(point, state) and propose_target(body, point, state.tick, purpose) is not None:
            return point
    return None


class OwnLandScorer(GoalScorer):
    """Bids for the walk until the body has reached this period's point of the rounds, on its land or off it; no kind or species is named."""

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The walk to the current point of the rounds, or 0 for a body with no land, no usable point, or one already there."""
        none = GoalScore(kind=GoalKind.OWN_LAND, utility=0.0)
        aim = _usable_aim(entity, state)
        position = entity.navigation.position
        if aim is None or has_arrived(position, aim) or point_reached_this_period(entity, aim, state.tick):
            return none
        settings = own_land_settings()
        utility = settings.bid_base + settings.bid_per_territory_drive * territory_drive(entity)
        return GoalScore(kind=GoalKind.OWN_LAND, utility=utility, target_id=OWN_LAND_TARGET_ID, target_pos=aim, metadata={"obj_kind": ObjectiveKind.REACH_LOCATION})
