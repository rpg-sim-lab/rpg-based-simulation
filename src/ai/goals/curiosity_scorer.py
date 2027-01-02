"""Scorer for the curiosity goal: an errand to a known place the body has not seen for a while, a walk over unseen cells toward where it knows least, or a walk to a body in sight to ask it of a place. What it may go for is data
(``curiosity_settings.options``); no kind or role is named.

Places come only from the body's own known places, never from the world."""
from __future__ import annotations

from dataclasses import replace
from functools import partial
from typing import Callable, Dict, List, Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer
from src.ai.goals.present_threat import present_threat_to
from src.content.curiosity_settings import curiosity_settings
from src.content.errand_settings import errand_settings
from src.content.settings_schema import CuriosityOptionRow, CuriositySettingsDefinition
from src.core.arrival import has_arrived
from src.core.cognition import PLACE_ID_PREFIX, KnownPlace, known_places_of
from src.core.navigation_purpose import TargetPurpose, objective_walk_purpose
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    UNEXPLORED_TARGET_ID,
    ErrandAct,
    ErrandBrief,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ProjectState,
    body_target,
    body_target_id,
    same_kind_record,
)
from src.engine.body_drives import drive_of
from src.engine.danger_cost import (
    PricedDanger,
    danger_on_way,
    dangers_to_a_goal,
    priced_dangers,
)
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.ground_walk import can_see_to_search, held_leg, next_leg
from src.engine.news import willing_teller, willing_tellers
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.tile_distance import manhattan_tile_distance
from src.strategy.destination_suppression import propose_target
from src.strategy.errand import errand_objective, resting

Position = Tuple[float, float]
_Candidate = Tuple[float, int, str, CuriosityOptionRow, KnownPlace]  # cost, then the place id in its total order, then what and where
_BidFor = Callable[[EntityState, AuthoritativeState, CuriosityOptionRow, float], Optional[GoalScore]]  # body, world, option row, what it bids


def _worth_by_age(entity: EntityState, place: KnownPlace, option: CuriosityOptionRow, tick: int) -> bool:
    """Not seen for ``stale_ticks``, or known from the start only (never seen) and beyond sight, or only heard of."""
    if place.told is not None:
        return True
    if tick - place.last_seen_tick >= option.stale_ticks:
        return True
    return place.last_seen_tick == 0 and manhattan_tile_distance(entity.navigation.position, place.position) > DEFAULT_RADIUS


def _places(entity: EntityState, option: CuriosityOptionRow) -> List[KnownPlace]:
    return [place for place_class in option.places for place in known_places_of(entity, place_class)]


def _dullness(entity: EntityState, option: CuriosityOptionRow, tick: int) -> float:
    """The share of the known places nearby that are not worth going to by age; 1.0 when none is known."""
    near = [p for p in _places(entity, option) if manhattan_tile_distance(entity.navigation.position, p.position) <= option.nearby_tiles]
    if not near:
        return 1.0
    return sum(not _worth_by_age(entity, p, option, tick) for p in near) / len(near)


def _candidates(entity: EntityState, option: CuriosityOptionRow, tick: int) -> List[_Candidate]:
    """The places within reach the body may set out for now, at their distance. A place whose way is refused is left out: its errand would end at once."""
    drive = drive_of(entity, option.drive)
    if drive <= 0.0:
        return []
    reach = option.reach_base + option.reach_per_drive * drive
    purpose = objective_walk_purpose(GoalKind.CURIOSITY)
    found: List[_Candidate] = []
    for place in _places(entity, option):
        if has_arrived(entity.navigation.position, place.position) or not _worth_by_age(entity, place, option, tick):
            continue
        cost = float(manhattan_tile_distance(entity.navigation.position, place.position))
        if cost <= reach and not resting(entity, GoalKind.CURIOSITY, option.act.value, place.place_id, tick) and propose_target(entity, place.position, tick, purpose) is not None:
            found.append((cost, len(place.place_id), place.place_id, option, place))
    return found


def _purpose() -> TargetPurpose:
    return objective_walk_purpose(GoalKind.CURIOSITY)


def _utility(entity: EntityState, settings: CuriositySettingsDefinition, option: CuriosityOptionRow, tick: int) -> float:
    """What ``option`` bids, whatever it would go for."""
    pull = settings.bid_per_pull * drive_of(entity, option.drive) * _dullness(entity, option, tick)
    nerve = option.bid_per_bravery * (entity.identity.personality.bravery - settings.neutral_bravery)
    return min(settings.bid_cap, settings.bid_base + pull + nerve)


def _bid(utility: float, option: CuriosityOptionRow, target: Tuple[str, Position]) -> GoalScore:
    place_id, position = target
    return GoalScore(kind=GoalKind.CURIOSITY, utility=utility, target_id=place_id, target_pos=position, errand_act=option.act.value,
                     metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}, stay_ticks=errand_settings().look_ticks if option.act is ErrandAct.LOOK else 0)


def _in_danger(entity: EntityState, state: AuthoritativeState, dangers: Tuple[PricedDanger, ...], place: KnownPlace) -> bool:
    """True when the way to ``place`` is priced for a danger the body knows of."""
    return danger_on_way(entity, state, dangers_to_a_goal(dangers, place.place_id, None, place.position), place.position) > 0.0


def _visit_bid(entity: EntityState, state: AuthoritativeState, option: CuriosityOptionRow, utility: float,
               reading: Optional[DangerReading] = None) -> Optional[GoalScore]:
    """The bid for the nearest known place worth seeing, or None. A place whose way is dangerous is passed over while another is open."""
    found = _candidates(entity, option, state.tick)
    if not found:
        return None
    dangers = priced_dangers(entity, state, reading)
    place = min(found, key=lambda c: (_in_danger(entity, state, dangers, c[4]), *c[:3]))[4]
    return _bid(utility, option, (place.place_id, place.position))


def _search_bid(entity: EntityState, state: AuthoritativeState, option: CuriosityOptionRow, utility: float) -> Optional[GoalScore]:
    """The bid for setting out over unseen cells, or None: no drive, a walk just ended, no sight, or no cell left."""
    tick = state.tick
    classes = tuple(option.places)
    if drive_of(entity, option.drive) <= 0.0 or resting(entity, GoalKind.CURIOSITY, option.act.value, UNEXPLORED_TARGET_ID, tick) or not can_see_to_search(state, entity, classes):
        return None
    leg = next_leg(state, entity, _purpose())
    if leg is None:
        return None
    return replace(_bid(utility, option, (UNEXPLORED_TARGET_ID, leg)), errand_search=_brief(entity, option, tick))


def _brief(entity: EntityState, option: CuriosityOptionRow, tick: int) -> ErrandBrief:
    """What the body sets out to learn: a place of the option's classes it does not know now."""
    known = tuple(sorted(p.place_id for p in _places(entity, option)))
    return ErrandBrief(tuple(option.places), known, tick + option.give_up_ticks)


def _ask_bid(entity: EntityState, state: AuthoritativeState, option: CuriosityOptionRow, utility: float) -> Optional[GoalScore]:
    """The bid for asking the nearest body in sight that can be asked and is not resting (ties by id), or None. Its memory is not read."""
    if drive_of(entity, option.drive) <= 0.0:
        return None
    tick = state.tick
    tellers = [b for b in willing_tellers(state, entity)
               if not resting(entity, GoalKind.CURIOSITY, option.act.value, body_target(b.id), tick) and propose_target(entity, b.navigation.position, tick, _purpose()) is not None]
    if not tellers:
        return None
    teller = min(tellers, key=lambda b: (manhattan_tile_distance(entity.navigation.position, b.navigation.position), b.id))
    return replace(_bid(utility, option, (body_target(teller.id), teller.navigation.position)), errand_search=_brief(entity, option, tick))


def _held_ask(entity: EntityState, state: AuthoritativeState, settings: CuriositySettingsDefinition, record: ProjectState, objective: ObjectiveState) -> Optional[GoalScore]:
    """The bid for the ask the body is already on: where it perceives that body now, else where it last did."""
    option = next((o for o in settings.options if o.act.value == objective.errand_act), None)
    target, position = objective.target, objective.target_position
    if option is None or objective.errand_search is None or target is None or position is None:
        raise ValueError(f"project {record.id}: an ask objective needs a target, a brief and an option row for act {objective.errand_act!r}")
    teller = willing_teller(state, entity, body_target_id(target))
    where = position if teller is None else teller.navigation.position
    return replace(_bid(_utility(entity, settings, option, state.tick), option, (target, where)), errand_search=objective.errand_search)


def _held_search(entity: EntityState, state: AuthoritativeState, settings: CuriositySettingsDefinition, record: ProjectState, objective: ObjectiveState) -> Optional[GoalScore]:
    """The bid for the walk the body is already on: its held leg, or the next one, and its own brief."""
    option = next((o for o in settings.options if o.act.value == objective.errand_act), None)
    brief, leg = objective.errand_search, objective.target_position
    if option is None or brief is None:
        raise ValueError(f"project {record.id}: a search objective needs a brief and an option row for act {objective.errand_act!r}")
    if leg is None or not can_see_to_search(state, entity, brief.classes):
        return None
    leg = held_leg(state, entity, _purpose(), leg)
    return None if leg is None else replace(_bid(_utility(entity, settings, option, state.tick), option, (UNEXPLORED_TARGET_ID, leg)), errand_search=brief)


def _held_bid(entity: EntityState, state: AuthoritativeState, settings: CuriositySettingsDefinition) -> Optional[GoalScore]:
    """The bid for the errand the body is already on (a live record): its own place, so it does not change between near places."""
    record = same_kind_record(entity.strategic.projects, GoalKind.CURIOSITY, entity.strategic.current_project_id)
    objective = None if record is None else errand_objective(record)
    if record is None or objective is None or objective.target is None or objective.target_position is None:
        return None
    if objective.errand_act == ErrandAct.EXPLORE.value:
        return _held_search(entity, state, settings, record, objective)
    if objective.errand_act == ErrandAct.ASK.value:
        return _held_ask(entity, state, settings, record, objective)
    target = objective.target
    option = next((o for o in settings.options if o.act.value == objective.errand_act and any(target.startswith(PLACE_ID_PREFIX[c]) for c in o.places)), None)
    return None if option is None else _bid(_utility(entity, settings, option, state.tick), option, (objective.target, objective.target_position))


class CuriosityScorer(GoalScorer):
    """The errand the body is on, else the best bid of the option rows (ties by row order); 0 under present threat, and for a body with no curiosity
    or nothing to go for."""

    danger_reader = staticmethod(read_danger)

    def score(self, entity: EntityState, state: AuthoritativeState, reading: Optional[DangerReading] = None) -> GoalScore:
        """The errand the body is on, else the best new one."""
        if present_threat_to(entity, state, reading):
            return GoalScore(kind=GoalKind.CURIOSITY, utility=0.0)
        settings = curiosity_settings()
        held = _held_bid(entity, state, settings)
        if held is not None:
            return held
        by_act: Dict[ErrandAct, _BidFor] = {ErrandAct.LOOK: partial(_visit_bid, reading=reading), ErrandAct.EXPLORE: _search_bid, ErrandAct.ASK: _ask_bid}
        ranked = sorted(((_utility(entity, settings, option, state.tick), option) for option in settings.options), key=lambda pair: -pair[0])  # stable: ties by row order
        for utility, option in ranked:  # a target is looked for only while its bid can still win
            bid = by_act[option.act](entity, state, option, utility)
            if bid is not None:
                return bid
        return GoalScore(kind=GoalKind.CURIOSITY, utility=0.0)
