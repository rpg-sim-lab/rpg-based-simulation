"""A shift of work at a building for a wage (EXCH-02, owner decision 34: a wage for work at a shop, inn or smithy, paid from the payer's own purse).

A subject that cannot afford a meal and has nothing a shop would buy can work a shift at the inn: the WORK action, held tick after tick beside a
functional inn, counts up the interaction progress the node harvest already uses (``kind="work"``, no new state). Walking away, taking damage or
changing task resets it (``interaction.py``). After SHIFT_TICKS consecutive ticks the inn pays WAGE_GOLD out of its OWN purse as one typed ``WAGE``
transfer; a short purse pays nothing (the resolver rejects it) and the worker has worked unpaid. The inn's coin is credited by the meals and
beds it sells, so the loop closes through the inn's purse. The town (treasury) wage for public work is a separate path, not built here.

Values follow the fiction (owner decision 33): 200 ticks at 36 seconds a tick (Bible 05) is a two-hour kitchen and yard shift; its 6 gold is a
meal (5) and a coin.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Optional

from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus
from src.core.treasury import can_pay
from src.core.updates import (
    EntityUpdate,
    InteractionUpdate,
    ResourceTransferIntent,
    StrategicUpdate,
)
from src.engine.biological_needs import need_rates
from src.engine.building_services import maintenance_open, offers_work, service_building
from src.engine.known_places import known_place
from src.engine.need_pull import step_travel_ticks
from src.engine.place_tax import building_holder, tax_on
from src.engine.serves import serves
from src.engine.service_admission import admits
from src.engine.starvation import STARVING_LINE, hp_loss_period
from src.engine.walking_clock import own_pace
from src.engine.way_in_range import way_in_range
from src.engine.work_wake import held_work_is_threatened

SHIFT_TICKS = 200
WAGE_GOLD = 6
SHIFT_START = "shift_start"  # the tick the shift began, carried by the held WORK task's payload


def shift_payable(state: Any, building: Any) -> bool:
    """True when ``building`` can pay a shift now (its own purse covers the wage): the public name of the check the door and the shift start both read (M1 item 4 S2b-i)."""
    return _can_pay_shift(state, building)


def _can_pay_shift(state: Any, building: Any) -> bool:
    """Whether `building` can pay one wage now. Maintenance is paid first, from the purse and topped up from the holding treasury; commercial work
    from the purse alone (ruling 66)."""
    if building.inventory.gold >= WAGE_GOLD:
        return True
    holder = building_holder(state, building) if maintenance_open(building) else None
    return holder is not None and can_pay(state.global_resources, holder, WAGE_GOLD - building.inventory.gold)


def nearest_inn(state: Any, pos: Any, subject: Any) -> Optional[Any]:
    """The inn the ``subject`` KNOWS that is nearest to ``pos``, or None. The ONE selection of "the inn": the wage's meal (`meal_position_after`) and "an inn in reach" (`inn_in_reach`, read by the way set, the hunger scorer, the
    arrival and the re-point). M1 item 4 S2a (designer ruling, TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): the choice is among the inns in the subject's own ``SpatialMemory.known_places`` (an inn record whose last-seen sign is open),
    nearest to ``pos`` by Manhattan distance, a tie to the first in ``state.buildings`` order (the world index's own rule); a body that knows no inn gets None on every path, and there is NO whole-map selection (the subject is required). A known inn whose building no longer stands in the state
    is never reached: the walk is over ``state.buildings`` (which a worker packet carries), and the position and the sign come from the record; the number of times it filters out a known inn is a measured count
    (S2a measure plan). Whether the subject MAY use the inn (coin, diet) stays the callers' admission (`admits`)."""
    # Read from a tactical ENTITY_BRAIN worker (`building_arrival` -> `shift_takeable`) on a WorkerPacket, which carries ``buildings`` and the subject's own known places but not the `world_indexes` the spatial query reads
    # (an undeclared state read stops the run: docs/engine/contracts/bounded_concurrency_contract.md section 4).
    inn, best = None, float("inf")
    for building in state.buildings.values():   # in ``state.buildings`` order: the first strictly smaller wins, the tie rule the world index has always had
        if building.kind != "inn":
            continue
        place = known_place(subject, f"building:{building.id}")
        if place is None or place.place_kind != "inn" or not place.seen_state.open:
            continue
        dist = abs(place.position[0] - pos[0]) + abs(place.position[1] - pos[1])
        if dist < best:
            inn, best = building, dist
    return inn


def inn_in_reach(state: Any, entity: Any) -> Optional[Any]:
    """The nearest inn when it lies inside the subject's range (owner decision D57), else None: a farther inn in range does not stand in for a nearer one out of it."""
    inn = nearest_inn(state, entity.navigation.position, entity)
    return inn if inn is not None and way_in_range(entity, inn.position) else None


def meal_in_reach(state: Any, entity: Any) -> bool:
    """True when the subject could buy a meal in reach now: the INN_MEAL way's own test (`ways.ways_in_reach`): the nearest inn is inside its range (`inn_in_reach`, one definition,
    read from ``state.buildings`` because a worker packet has no world index) and the one admission rule `admits(EAT)` holds (the coin trait, the diet, the full price). The ONE predicate for
    the arrival (`building_arrival`: a visit ends instead of starting a shift) and the re-point of a need project from its earn step to the meal (`live_record_route`)."""
    return admits(entity, "EAT") and inn_in_reach(state, entity) is not None


def repoint_to_consume(project: Any, kind: str, target_id: str, target_pos: Any, target_entity_id: Any = None) -> StrategicUpdate:
    """The ONE re-point of a need project from its earn step to the way that meets the need (#995 case (c)): the SAME project (same id, no new project, no switch check), its active objective
    RESOLVED (the coin is in hand: the earn step's purpose is met) and a new ACTIVE REACH_LOCATION objective at the consume target. Called from the strategic route
    (`live_record_route.repoint_earn_to_consume`) and from the arrival (`building_arrival._hunger_arrival`), so the two cannot differ."""
    fresh = ObjectiveState(id=f"{kind}_{target_id}", kind=ObjectiveKind.REACH_LOCATION, target=target_id, target_position=target_pos, target_entity_id=target_entity_id, status=ObjectiveStatus.ACTIVE)
    objectives = [replace(o, status=ObjectiveStatus.RESOLVED) if o.id == project.active_objective_id else o for o in project.objectives if o.id != fresh.id] + [fresh]
    return StrategicUpdate(projects_add_or_update=[replace(project, objectives=objectives, active_objective_id=fresh.id)], current_objective_id_set=fresh.id)


def shift_held(entity: Any, state: Any) -> bool:
    """True while a shift is HELD in progress: the task is the WORK action carrying its start tick and fewer than SHIFT_TICKS ticks have passed since (the wage is paid on the last one). A task whose
    action is still WORK after the shift ended is not a held shift."""
    payload = entity.task.payload if isinstance(entity.task.payload, dict) else {}
    start = payload.get(SHIFT_START)
    return payload.get("action") == "WORK" and start is not None and int(state.tick) - int(start) + 1 < SHIFT_TICKS


def meal_position_after(state: Any, work_pos: Any, subject: Any) -> Optional[tuple]:
    """Where the wage is spent: the inn nearest to the place of work among the inns the ``subject`` knows (S2a), or None when it knows none."""
    inn = nearest_inn(state, work_pos, subject)
    return None if inn is None else (inn.position[0], inn.position[1])


def shift_takeable(entity: Any, state: Any, work_pos: Any) -> bool:
    """True when a shift at ``work_pos`` can be taken now (row 27: a step is offered only if the subject can take it): the subject would reach the meal ALIVE and no
    present threat to life holds, by the same test that interrupts a held shift (``work_wake.held_work_is_threatened``).

    Hunger past the starvation line costs health slowly (decision 36, ``starvation.hp_loss_period``), so the line is not a veto: the ticks to the meal are the same
    whole-step sum the pull uses (``need_pull.step_travel_ticks``: the walk to the work, SHIFT_TICKS and the walk on to the meal, at the body's own pace); the ticks before the line are
    ``(STARVING_LINE - hunger) / rate`` (0 once past it); the health lost on the way is ``ticks_past_line / hp_loss_period``; the step is takeable while
    ``hp - that`` stays above 0. No new constant, no margin. One definition for the open step, the arrival action and the wake: a shift is never started that the
    next tick would interrupt."""
    return shift_survivable(entity, state, work_pos) and not held_work_is_threatened(entity, state)


def shift_survivable(entity: Any, state: Any, work_pos: Any) -> bool:
    """The health half of :func:`shift_takeable`, apart from any present threat: the subject would reach the meal ALIVE after the walk, the shift and the walk on. The SEARCH blocker reads it, so a known workplace counts as "a way to earn
    blocked only by a threat" only when the earn step would open once the threat is gone (S2b-i, rpg-planner rule)."""
    ticks_to_meal = step_travel_ticks(entity.navigation.position, work_pos, own_pace(entity), float(SHIFT_TICKS), meal_position_after(state, work_pos, entity))
    rate = need_rates(entity)[0]
    ticks_before_line = max(0.0, (STARVING_LINE - entity.biological.hunger) / rate) if rate > 0 else float("inf")
    ticks_past_line = max(0.0, ticks_to_meal - ticks_before_line)
    return bool(entity.combat.hp - ticks_past_line / hp_loss_period(entity.combat.max_hp) > 0)


def shift_startable(state: Any, entity: Any, building: Any) -> bool:
    """True when `entity` can start a paid shift at `building` now: it offers a shift, can pay one wage, serves the subject (owner decision 43) and the subject can finish the shift
    before the starvation line with no threat present (:func:`shift_takeable`). The ONE predicate for the open earn step (`work_in_reach`), the arrival action
    (`building_arrival`) and the held shift's own checks; no occupancy test, a tile in reach is a separate matter. No shift is started by a body the inn would serve a meal (`admits(EAT)`): it lacks a place that sells one, not coin."""
    return not admits(entity, "EAT") and offers_work(building) and _can_pay_shift(state, building) and serves(state, entity, building) and shift_takeable(entity, state, building.position)


def shift_done(update: Optional[EntityUpdate]) -> bool:
    """True when `update` ends a shift (completed, or no inn in reach): the held WORK task then ends."""
    return update is not None and update.interaction is not None and update.interaction.reset


def work_update(entity: Any, payload: Dict[str, Any], tick: int, context: Any) -> Dict[int, EntityUpdate]:
    """One tick of the shift: nothing until the SHIFT_TICKS-th tick since it began, then the inn's wage and the end of the shift."""
    inn = service_building(context, entity, "WORK") if context is not None else None
    if inn is None or not serves(context, entity, inn):
        return {entity.id: EntityUpdate(entity_id=entity.id, interaction=InteractionUpdate(reset=True))}
    if tick - int(payload.get(SHIFT_START, tick)) + 1 < SHIFT_TICKS:
        return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
    # A held action is built twice a tick (the worker's proposal, which keeps no transfer, then the routing phase), so one wage intent reaches the resolver; one shift is still paid once, by its transaction id (a second copy would be refused IDEMPOTENCY_VIOLATION).
    shift = f"wage:{entity.id}:{inn.id}:{payload.get(SHIFT_START, tick)}"
    holder, tax = tax_on(context, inn, WAGE_GOLD)
    maintenance = maintenance_open(inn)  # maintenance first: the capped, counted, treasury-backed shift; else commercial, from the purse alone
    backer = building_holder(context, inn) if maintenance else None
    holder = backer if backer is not None else holder
    wage = ResourceTransferIntent(source_id=inn.id, source_kind="WAGE", gold_delta=WAGE_GOLD, transfer_kind="WAGE", transaction_id=shift,
                                  treasury_faction=holder, treasury_gold=tax, treasury_pays=backer is not None, maintenance_shift=maintenance)
    return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0, resource_transfers=[wage], interaction=InteractionUpdate(reset=True))}
