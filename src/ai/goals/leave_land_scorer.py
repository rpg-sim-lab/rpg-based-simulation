"""Scorer for the goal of walking off land that takes health from the body (Bible ch04). It bids exactly the winner floor and stands in the last place of the
competition (`GoalScore.last_resort`), so it wins exactly when no other goal is worth the harm its land does. Reads only."""
from __future__ import annotations

from src.ai.goals.base import GoalScore, GoalScorer
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import LEAVE_SPOT_TARGET_ID, GoalKind, ObjectiveKind
from src.engine.rest_tile import land_harms, tile_off_bad_land


def off_harmful_land(state: AuthoritativeState, entity: EntityState) -> bool:
    """True when the land under ``entity`` takes nothing from it: the goal is met (``rest_tile.land_harms``, which the strategic pass may not import)."""
    return not land_harms(state, entity)


class LeaveLandScorer(GoalScorer):
    """Offered to every body whose land harms it while some tile is open to walk for; 0 otherwise."""

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The walk to the tile ``tile_off_bad_land`` names."""
        tile = tile_off_bad_land(state, entity)
        if tile is None:
            return GoalScore(kind=GoalKind.LEAVE_LAND, utility=0.0)
        return GoalScore(kind=GoalKind.LEAVE_LAND, utility=TIER5_WINNER_UTILITY_FLOOR, target_id=LEAVE_SPOT_TARGET_ID, target_pos=tile,
                         metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}, last_resort=True)
