"""A body that cannot get near its place because other bodies stand there either waits or goes to another one.

Two rough times are compared and the shorter is taken; equal means it waits. Waiting is the larger of the usual wait (``usual_wait_ticks``, data) and the time already waited. Going is the walk to the nearest
other known place for the same service, by the tests the choice of a place itself uses; what will be found there is not known, so nothing is added. The question is put while a pending OCCUPIED give-up record
of the body lies at the building its current step walks to. ``known_places`` writes what the answer refuses and the strategic consume step ends the project, both from the same committed state. Read-only: no
RNG and nothing kept; of the crowded place only what the body remembers of it is read.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from src.content.navigation_experience_settings import navigation_experience_settings
from src.content.wayround_settings import wayround_settings
from src.core.arrival import has_arrived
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
    """The services to hold against the crowded place when ``body`` does better elsewhere: those it could use now and the place's remembered sign shows. A service it cannot use yet stays open: a body that
    leaves a crowded inn to earn elsewhere still has that inn for its meal. Empty means the body waits: nothing pending says the place is crowded, it has arrived (the door answers then), it
    knows no other place for the same service or one it prefers, or the walk to its next choice is no shorter than the wait."""
    crowded = _crowded_place(body, project)
    if crowded is None:
        return ()
    record, place = crowded
    usable = _usable_now(body, str(getattr(project.kind, "value", project.kind)))
    held = tuple(service for service in usable if _shows(place, service))
    if not held:
        return ()
    no_worse = usable[:usable.index(held[-1]) + 1]   # what it would take before the crowded service, or that service elsewhere; it does not leave a sale for a shift
    other = next((found for service in no_worse if (found := _other_for(state, body, place, service)) is not None), None)
    if other is None or travel_ticks(body, other.position) >= _wait_ticks(state, body, project, record):
        return ()
    return held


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
    if has_arrived(body.navigation.position, place.position):
        return None   # it stands at the door, and the door answers
    record = next((r for r in pending if near_anchor(place.position, r.anchor)), None)
    return None if record is None else (record, place)


def _usable_now(body: Any, kind: str) -> Tuple[RefusalPurpose, ...]:
    """The services a ``kind`` project of ``body`` would look for now, in the order of its own choice (the opening steps): a meal for a body that can pay for one, otherwise a sale and then a shift."""
    if kind == "guild_join":
        return (RefusalPurpose.MEMBERSHIP,)
    if kind != "hunger":
        return ()
    if admits(body, "EAT"):
        return (RefusalPurpose.MEAL,)
    if carries_food(body):
        return ()   # no way of earning is open to a body that carries a meal
    has_goods = any(spare_quantity(body, item) > 0 for item in body.inventory.items)
    return (RefusalPurpose.SELL, RefusalPurpose.WORK) if has_goods else (RefusalPurpose.WORK,)


def _shows(place: KnownPlace, service: RefusalPurpose) -> bool:
    """True when the remembered sign of ``place`` offers ``service``."""
    sign = place.seen_state
    return {RefusalPurpose.SELL: "SELL" in sign.serves, RefusalPurpose.WORK: sign.work_offered, RefusalPurpose.MEAL: "EAT" in sign.serves}.get(service, True)


def _other_for(state: Any, body: Any, here: KnownPlace, service: RefusalPurpose) -> Optional[KnownPlace]:
    """The nearest OTHER known place the body's own choice would take for ``service`` (its range and shift tests included, so a body never leaves and then chooses nothing)."""
    def elsewhere(place: KnownPlace) -> bool:
        return place.place_id != here.place_id

    if service == RefusalPurpose.MEMBERSHIP:
        return known_building_of_kind(state, body, here.place_kind, service, reachable=lambda p: elsewhere(p) and sign_serves(body, p.seen_state))
    if service == RefusalPurpose.MEAL:
        return known_building_of_kind(state, body, "inn", service, reachable=lambda p: elsewhere(p) and way_in_range(body, p.position))
    if service == RefusalPurpose.SELL:
        return known_sale_place(state, body, lambda p: elsewhere(p) and way_in_range(body, p.position))
    return known_work_place(state, body, lambda p: elsewhere(p) and way_in_range(body, p.position) and shift_takeable(body, state, p.position))


def _wait_ticks(state: Any, body: Any, project: Any, record: GiveUpRecord) -> float:
    """The wait still to be expected: the usual one, or as long as the body has already stood if that is longer."""
    eid = experience_id_of(record.anchor, record.purpose) if record.purpose is not None else ""
    stored = next((r for r in body.cognition.memory.navigation.records if r.experience_id == eid), None)
    tick = int(state.tick)
    return max(navigation_experience_settings().usual_wait_ticks, tick - waiting_since(stored, record, project.id, tick, wayround_settings()))
