"""Scorer for the gear goal ("better_gear"): an errand to a known place where one of its ways can get the body a better piece or mend a worn one. The ways are data
(``gear_settings.options``) and each reads its own offer (``engine.errand_ways``); no way, kind or role is named here."""
from __future__ import annotations

from typing import Callable, Optional

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.gear_settings import gear_settings
from src.content.settings_schema import GearOptionRow
from src.core.cognition import KnownPlace
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import GoalKind, ObjectiveKind, same_kind_record
from src.engine.errand_ways import way_of
from src.strategy.destination_suppression import propose_target
from src.strategy.errand import errand_objective, resting


def _bid(option: GearOptionRow, gain: float, place_id: str, position: tuple[float, float], body: Optional[EntityState] = None) -> GoalScore:
    utility = min(option.bid_cap, option.bid_base + option.bid_per_gain * gain)
    way = way_of(GoalKind.GEAR, option.act.value)
    return GoalScore(kind=GoalKind.GEAR, utility=utility, target_id=place_id, target_pos=position, errand_act=option.act.value,
                     metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}, stay_ticks=None if way is None else way.stay_for(body))


def _prospect(entity: EntityState, state: AuthoritativeState, option: GearOptionRow, accept: Callable[[KnownPlace], bool]) -> Optional[tuple[float, KnownPlace]]:
    way = way_of(GoalKind.GEAR, option.act.value)
    return None if way is None else way.prospect(state, entity, option.places, option.serves, accept)


def _new_bid(entity: EntityState, state: AuthoritativeState, option: GearOptionRow) -> Optional[GoalScore]:
    """The bid for setting out this way, or None. A resting place and one whose way is refused are left out before the nearest is chosen."""
    purpose = objective_walk_purpose(GoalKind.GEAR)

    def open_now(place: KnownPlace) -> bool:
        return (not resting(entity, GoalKind.GEAR, option.act.value, place.place_id, state.tick)
                and propose_target(entity, place.position, state.tick, purpose) is not None)

    found = _prospect(entity, state, option, open_now)
    return None if found is None else _bid(option, found[0], found[1].place_id, found[1].position, entity)


def _held_bid(entity: EntityState, state: AuthoritativeState) -> Optional[GoalScore]:
    """The bid for the errand the body is already on (a live record): its own place, whatever it would choose now."""
    record = same_kind_record(entity.strategic.projects, GoalKind.GEAR, entity.strategic.current_project_id)
    objective = None if record is None else errand_objective(record)
    if objective is None or objective.target is None or objective.target_position is None:
        return None
    option = next((o for o in gear_settings().options if o.act.value == objective.errand_act), None)
    if option is None:
        return None
    target = objective.target
    found = _prospect(entity, state, option, lambda place: place.place_id == target)
    return _bid(option, 0.0 if found is None else found[0], target, objective.target_position, entity)


class GearScorer(GoalScorer):
    """The errand the body is on, else the best bid of the ways (ties by row order); 0 when none has anything to offer."""

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The errand the body is on, else the best new one."""
        held = _held_bid(entity, state)
        if held is not None:
            return held
        bids = [bid for bid in (_new_bid(entity, state, option) for option in gear_settings().options) if bid is not None]
        return max(bids, key=lambda bid: bid.utility, default=GoalScore(kind=GoalKind.GEAR, utility=0.0))
