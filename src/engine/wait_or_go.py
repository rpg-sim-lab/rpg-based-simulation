"""A body that cannot get near its place because other bodies stand there either waits or goes to another one.

Two rough times are compared and the shorter is taken; equal means it waits. Waiting is the larger of the usual wait (``usual_wait_ticks``, data) and the time already waited. Going is the walk to the nearest
other known place for the same service, by the tests the choice of a place itself uses; what will be found there is not known, so nothing is added. The question is put while a pending OCCUPIED give-up record
of the body lies at the building its current step walks to. ``known_places`` writes what the answer refuses and the strategic consume step ends the project, both from the same committed state. Read-only: no
RNG and nothing kept; of the crowded place only what the body remembers of it is read.
"""
from __future__ import annotations

from typing import Any, Iterator, Optional, Tuple

from src.content.navigation_experience_settings import navigation_experience_settings
from src.content.wayround_settings import wayround_settings
from src.core.cognition import KnownPlace, RefusalPurpose, known_place
from src.core.giveup_records import GiveUpRecord, near_anchor
from src.core.navigation_experience import NavCause, experience_id_of
from src.engine.appraisal import carries_food
from src.engine.known_places import (
    known_building_of_kind,
    known_sale_place,
    known_work_place,
)
from src.engine.serves import sign_serves
from src.engine.service_admission import admits
from src.engine.shop_sale import spare_quantity
from src.engine.walking_clock import travel_ticks
from src.engine.way_in_range import way_in_range
from src.engine.work_shift import shift_takeable
from src.strategy.experience_due import waiting_since


def leaves_crowd(state: Any, body: Any, project: Any) -> Tuple[RefusalPurpose, ...]:
    """The services to hold against the crowded place when ``body`` does better elsewhere: every service ``project``'s kind could choose that place for, by the remembered sign (the crowd stands at the place,
    not at one service). Empty means the body waits: nothing pending says the place is crowded, it knows no other place that fits, or the walk there is no shorter than the wait."""
    found = _crowded_place(body, project)
    if found is None:
        return ()
    record, place = found
    services = _services(str(getattr(project.kind, "value", project.kind)), place)
    go = min((travel_ticks(body, other.position) for other in _others(state, body, place, services)), default=None)
    if go is None or go >= _wait_ticks(state, body, project, record):
        return ()
    return services


def _crowded_place(body: Any, project: Any) -> Optional[Tuple[GiveUpRecord, KnownPlace]]:
    """(the pending OCCUPIED record, the remembered place) of the building the project's current step walks to, filed for this project's kind, or None."""
    kind = str(getattr(project.kind, "value", project.kind))
    pending = [r for r in body.navigation.giveup_records if r.cause == NavCause.OCCUPIED and r.purpose is not None and r.purpose.project_kind == kind]
    if not pending:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if objective is None or objective.target_position is None:
        return None
    place = known_place(body, f"building:{objective.target}")
    if place is None or tuple(objective.target_position) != tuple(place.position):
        return None   # the step walks elsewhere: to no building the body remembers, or to a node that shares its number
    record = next((r for r in pending if near_anchor(place.position, r.anchor)), None)
    return None if record is None else (record, place)


def _services(kind: str, place: KnownPlace) -> Tuple[RefusalPurpose, ...]:
    """The services a ``kind`` project could choose ``place`` for, as its sign shows them."""
    if kind == "guild_join":
        return (RefusalPurpose.MEMBERSHIP,)
    if kind != "hunger":
        return ()
    sign = place.seen_state
    shown = ((RefusalPurpose.SELL, "SELL" in sign.serves), (RefusalPurpose.WORK, sign.work_offered), (RefusalPurpose.MEAL, "EAT" in sign.serves))
    return tuple(service for service, on in shown if on)


def _others(state: Any, body: Any, here: KnownPlace, services: Tuple[RefusalPurpose, ...]) -> Iterator[KnownPlace]:
    """For each service, the nearest OTHER known place the body's own choice would take for it now (its range and shift tests included, so a body never leaves and then chooses nothing)."""
    for service in services:
        other = _other_for(state, body, here, service)
        if other is not None:
            yield other


def _other_for(state: Any, body: Any, here: KnownPlace, service: RefusalPurpose) -> Optional[KnownPlace]:
    def elsewhere(place: KnownPlace) -> bool:
        return place.place_id != here.place_id

    if service == RefusalPurpose.MEMBERSHIP:
        return known_building_of_kind(state, body, here.place_kind, service, reachable=lambda p: elsewhere(p) and sign_serves(body, p.seen_state))
    if service == RefusalPurpose.MEAL:
        if not admits(body, "EAT"):
            return None
        return known_building_of_kind(state, body, "inn", service, reachable=lambda p: elsewhere(p) and way_in_range(body, p.position))
    if admits(body, "EAT") or carries_food(body):
        return None   # no way of earning is open to a body that can pay for a meal or carries one
    if service == RefusalPurpose.SELL:
        if not any(spare_quantity(body, item) > 0 for item in body.inventory.items):
            return None
        return known_sale_place(state, body, lambda p: elsewhere(p) and way_in_range(body, p.position))
    return known_work_place(state, body, lambda p: elsewhere(p) and way_in_range(body, p.position) and shift_takeable(body, state, p.position))


def _wait_ticks(state: Any, body: Any, project: Any, record: GiveUpRecord) -> float:
    """The wait still to be expected: the usual one, or as long as the body has already stood if that is longer."""
    eid = experience_id_of(record.anchor, record.purpose) if record.purpose is not None else ""
    stored = next((r for r in body.cognition.memory.navigation.records if r.experience_id == eid), None)
    tick = int(state.tick)
    return max(navigation_experience_settings().usual_wait_ticks, tick - waiting_since(stored, record, project.id, tick, wayround_settings()))
