"""Scorer for the curiosity goal: an errand to a known place the body has not seen for a while. What it may go for is data (``curiosity_settings.options``); no kind or role is named.

Places come only from the body's own known places, never from the world."""
from __future__ import annotations

from typing import List, Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.curiosity_settings import curiosity_settings
from src.content.settings_schema import CuriosityOptionRow, CuriositySettingsDefinition
from src.core.arrival import has_arrived
from src.core.cognition import PLACE_ID_PREFIX, KnownPlace, known_places_of
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import GoalKind, ObjectiveKind, same_kind_record
from src.engine.body_drives import drive_of
from src.engine.danger_reports import feared_places
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.tile_distance import manhattan_tile_distance
from src.strategy.destination_suppression import propose_target
from src.strategy.errand import errand_objective, resting

Position = Tuple[float, float]
_Candidate = Tuple[float, int, str, CuriosityOptionRow, KnownPlace]  # cost, then the place id in its total order, then what and where


def _worth_by_age(entity: EntityState, place: KnownPlace, option: CuriosityOptionRow, tick: int) -> bool:
    """Not seen for ``stale_ticks``, or known from the start only (never seen) and beyond sight."""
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
    """The places within reach the body may set out for now. A feared place costs more tiles, so it is chosen later and reached less. A place whose way is refused is left out: its errand would end at once."""
    drive = drive_of(entity, option.drive)
    if drive <= 0.0:
        return []
    reach = option.reach_base + option.reach_per_drive * drive
    feared = feared_places(entity)
    purpose = objective_walk_purpose(GoalKind.CURIOSITY)
    found: List[_Candidate] = []
    for place in _places(entity, option):
        if has_arrived(entity.navigation.position, place.position) or not _worth_by_age(entity, place, option, tick):
            continue
        cost = float(manhattan_tile_distance(entity.navigation.position, place.position))
        if any(manhattan_tile_distance(danger, place.position) <= option.fear_tiles for danger in feared):
            cost += option.fear_cost
        if cost <= reach and not resting(entity, option.act.value, place.place_id, tick) and propose_target(entity, place.position, tick, purpose) is not None:
            found.append((cost, len(place.place_id), place.place_id, option, place))
    return found


def _bid(entity: EntityState, settings: CuriositySettingsDefinition, option: CuriosityOptionRow, tick: int, target: Tuple[str, Position]) -> GoalScore:
    place_id, position = target
    utility = min(settings.bid_cap, settings.bid_base + settings.bid_per_pull * drive_of(entity, option.drive) * _dullness(entity, option, tick))
    return GoalScore(kind=GoalKind.CURIOSITY, utility=utility, target_id=place_id, target_pos=position, errand_act=option.act.value,
                     metadata={"obj_kind": ObjectiveKind.REACH_LOCATION})


def _held_bid(entity: EntityState, settings: CuriositySettingsDefinition, tick: int) -> Optional[GoalScore]:
    """The bid for the errand the body is already on (a live record): its own place, so it does not change between near places."""
    record = same_kind_record(entity.strategic.projects, GoalKind.CURIOSITY, entity.strategic.current_project_id)
    objective = None if record is None else errand_objective(record)
    if objective is None or objective.target is None or objective.target_position is None:
        return None
    target = objective.target
    option = next((o for o in settings.options if o.act.value == objective.errand_act and any(target.startswith(PLACE_ID_PREFIX[c]) for c in o.places)), None)
    return None if option is None else _bid(entity, settings, option, tick, (objective.target, objective.target_position))


class CuriosityScorer(GoalScorer):
    """Bids for a visit to the nearest (least costly) known place worth seeing; 0 for a body with no curiosity or no such place."""

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The errand the body is on, else the best new one."""
        settings = curiosity_settings()
        held = _held_bid(entity, settings, state.tick)
        if held is not None:
            return held
        found = [c for option in settings.options for c in _candidates(entity, option, state.tick)]
        if not found:
            return GoalScore(kind=GoalKind.CURIOSITY, utility=0.0)
        option, place = min(found, key=lambda c: c[:3])[3:]
        return _bid(entity, settings, option, state.tick, (place.place_id, place.position))
