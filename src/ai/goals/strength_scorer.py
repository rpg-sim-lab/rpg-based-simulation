"""Scorer for the strength goal ("strength"): an errand to where one of its ways can make the body stronger. The ways are data (``strength_settings.options``) and each reads its own offer
(``engine.errand_ways``); no way, kind or role is named here. A way's pull is the largest of the body's drives that its row names."""
from __future__ import annotations

from typing import Any, Optional

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.settings_schema import StrengthOptionRow
from src.content.strength_settings import strength_settings
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    ErrandBrief,
    GoalKind,
    ObjectiveKind,
    body_target,
    body_target_id,
    same_kind_record,
)
from src.engine.body_drives import drive_of
from src.engine.errand_ways import way_of
from src.engine.news import willing_teller
from src.strategy.destination_suppression import given_up
from src.strategy.errand import errand_objective, resting


def _pull(entity: EntityState, option: StrengthOptionRow) -> float:
    return max(drive_of(entity, name) for name in option.drives)


def _bid(option: StrengthOptionRow, pull: float, gain: float, place: tuple[str, tuple[float, float]], brief: Optional[ErrandBrief]) -> GoalScore:
    utility = min(option.bid_cap, pull * (option.bid_base + option.bid_per_gain * gain))
    return GoalScore(kind=GoalKind.STRENGTH, utility=utility, target_id=place[0], target_pos=place[1], errand_act=option.act.value, errand_search=brief,
                     metadata={"obj_kind": ObjectiveKind.REACH_LOCATION})


def _new_bid(entity: EntityState, state: AuthoritativeState, option: StrengthOptionRow) -> Optional[GoalScore]:
    """The bid for setting out this way, or None. A resting target is left out before the nearest is chosen."""
    way = way_of(GoalKind.STRENGTH, option.act.value)
    pull = _pull(entity, option)
    if way is None or pull <= 0.0:
        return None

    def open_now(body: Any) -> bool:
        return (not resting(entity, GoalKind.STRENGTH, option.act.value, body_target(body.id), state.tick)
                and not given_up(entity, body.navigation.position, state.tick, GoalKind.STRENGTH, OBJECTIVE_WALK_MODES))

    found = way.prospect(state, entity, open_now)
    if found is None:
        return None
    gain, teacher = found
    return _bid(option, pull, gain, (body_target(teacher.id), teacher.navigation.position), ErrandBrief((), (), state.tick + option.give_up_ticks))


def _held_bid(entity: EntityState, state: AuthoritativeState) -> Optional[GoalScore]:
    """The bid for the errand the body is already on (a live record): its own body, where it perceives it now, else where it last did."""
    record = same_kind_record(entity.strategic.projects, GoalKind.STRENGTH, entity.strategic.current_project_id)
    objective = None if record is None else errand_objective(record)
    if objective is None or objective.target is None or objective.target_position is None:
        return None
    option = next((o for o in strength_settings().options if o.act.value == objective.errand_act), None)
    if option is None:
        return None
    teacher_id = body_target_id(objective.target)
    teacher = willing_teller(state, entity, teacher_id)
    position = objective.target_position if teacher is None else teacher.navigation.position
    if given_up(entity, position, state.tick, GoalKind.STRENGTH, OBJECTIVE_WALK_MODES):
        return None
    way = way_of(GoalKind.STRENGTH, option.act.value)
    found = None if way is None else way.prospect(state, entity, lambda body: body.id == teacher_id)
    gain = 0.0 if found is None else found[0]
    return _bid(option, _pull(entity, option), gain, (objective.target, position), objective.errand_search)


class StrengthScorer(GoalScorer):
    """The errand the body is on, else the best bid of the ways (ties by row order); 0 for a body with none of a way's drives or nothing to go for."""

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The errand the body is on, else the best new one."""
        held = _held_bid(entity, state)
        if held is not None:
            return held
        bids = [bid for bid in (_new_bid(entity, state, option) for option in strength_settings().options) if bid is not None]
        return max(bids, key=lambda bid: bid.utility, default=GoalScore(kind=GoalKind.STRENGTH, utility=0.0))
