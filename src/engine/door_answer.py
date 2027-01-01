"""What one place does for one body now, asked once for the arrival and for the memory of it.

A visit ends when the place can do nothing for this body; a refused service is a failed try. ``building_arrival`` asks :func:`visit_answers` to act or to end the project, and
``known_places.arrival_refusals`` asks the same to write what the place refused, so neither keeps a list of its own. The answers are made of the predicates the services
themselves use. Read-only: no RNG and nothing kept.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Tuple

from src.content.decision_settings import decision_settings
from src.core.cognition import RefusalPurpose
from src.engine.building_services import SERVICE_KINDS, maintenance_open
from src.engine.lodging import finds_no_bed
from src.engine.serves import keeps_coin, serves
from src.engine.service_admission import admits, no_bed_for
from src.engine.shop_sale import plan_sale, spare_quantity
from src.engine.work_shift import shift_payable, shift_takeable
from src.engine.work_wake import held_work_is_threatened


class DoorAnswer(Enum):
    """What a place answers a body about one service. Never saved."""

    YES = "yes"
    REFUSED = "refused"          # the holder will not serve it
    CANNOT_NOW = "cannot_now"    # the place cannot do it now (shut, no coin, no room on the shelves)
    FULL = "full"                # every bed is taken
    OWN_MATTER = "own_matter"    # the body's own matter: nothing to sell, no coin, not hungry
    NOT_OFFERED = "not_offered"  # no such service here
    WAIT = "wait"                # a present threat: judge again later


def _hungry(body: Any) -> bool:
    return bool(body.biological.hunger >= decision_settings().hunger_need_floor)


def _sell(state: Any, body: Any, building: Any) -> DoorAnswer:
    if building is None or building.kind != "shop":
        return DoorAnswer.NOT_OFFERED
    if not keeps_coin(body):
        return DoorAnswer.OWN_MATTER
    if not serves(state, body, building):
        return DoorAnswer.REFUSED
    if not building.functional:
        return DoorAnswer.CANNOT_NOW
    if not any(spare_quantity(body, item) > 0 for item in body.inventory.items):
        return DoorAnswer.OWN_MATTER
    return DoorAnswer.CANNOT_NOW if plan_sale(state, body, building) is None else DoorAnswer.YES


def _work(state: Any, body: Any, building: Any) -> DoorAnswer:
    if building is None or not (maintenance_open(building) or building.hires_for_pay):
        return DoorAnswer.NOT_OFFERED
    if not keeps_coin(body) or not _hungry(body) or admits(body, "EAT"):
        return DoorAnswer.OWN_MATTER
    if not building.functional:
        return DoorAnswer.CANNOT_NOW
    if held_work_is_threatened(body, state):
        return DoorAnswer.WAIT
    if not serves(state, body, building):
        return DoorAnswer.REFUSED
    if not shift_takeable(body, state, building.position):
        return DoorAnswer.OWN_MATTER
    return DoorAnswer.YES if shift_payable(state, building) else DoorAnswer.CANNOT_NOW


def _meal(state: Any, body: Any, building: Any) -> DoorAnswer:
    if building is None or building.kind not in SERVICE_KINDS["EAT"]:
        return DoorAnswer.NOT_OFFERED
    if not _hungry(body) or not admits(body, "EAT"):
        return DoorAnswer.OWN_MATTER
    return DoorAnswer.YES if building.functional else DoorAnswer.CANNOT_NOW


def _bed(state: Any, body: Any, building: Any) -> DoorAnswer:
    if not no_bed_for(state, body, building):
        return DoorAnswer.YES
    return DoorAnswer.FULL if finds_no_bed(state, body, building) else DoorAnswer.OWN_MATTER


def _membership(state: Any, body: Any, building: Any) -> DoorAnswer:
    return DoorAnswer.YES if serves(state, body, building) else DoorAnswer.REFUSED


_ANSWERS = {RefusalPurpose.SELL: _sell, RefusalPurpose.WORK: _work, RefusalPurpose.MEAL: _meal, RefusalPurpose.BED: _bed, RefusalPurpose.MEMBERSHIP: _membership}
# the services each need asks at a place, in the order it takes them
_SERVICES_OF_NEED = {
    "hunger": (RefusalPurpose.SELL, RefusalPurpose.MEAL, RefusalPurpose.WORK),
    "fatigue": (RefusalPurpose.BED,),
    "recover": (RefusalPurpose.BED,),
    "guild_join": (RefusalPurpose.MEMBERSHIP,),
}


def door_answer(state: Any, body: Any, building: Any, service: RefusalPurpose) -> DoorAnswer:
    """What ``building`` does for ``body`` now for ``service``; the first reason that holds, in the order each service tests them, wins."""
    ask = _ANSWERS.get(service)
    if ask is None:
        raise ValueError(f"no door answers {service.value!r}")
    return ask(state, body, building)


def visit_answers(state: Any, body: Any, building: Any, need: str) -> Tuple[Tuple[RefusalPurpose, DoorAnswer], ...]:
    """The answers of every service ``need`` (a project kind) asks at ``building``, in order; empty for a need no place serves."""
    return tuple((service, door_answer(state, body, building, service)) for service in _SERVICES_OF_NEED.get(need, ()))
