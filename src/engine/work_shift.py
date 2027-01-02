"""A shift of work at a building for a wage (EXCH-02, owner decision 34: a wage for work at a shop, inn or smithy, paid from the payer's own purse).

A subject that cannot afford a meal and has nothing a shop would buy can work a shift at the inn: the WORK task asks, and the action step
(``pipeline_phases.body_actions``) starts an action record on the row ``paid_shift``. At its last tick the inn pays WAGE_GOLD out of its OWN purse
as one typed ``WAGE`` transfer; a short purse pays nothing (the resolver rejects it) and the worker has worked unpaid. A shift stopped early (a hard
hit, also in the last tick; a collapse; another choice; a move away; a building that no longer serves or offers work) pays the part done, cut down
to whole coins, by the row's ``when_stopped: part``; a dead worker and a building that is gone pay nothing. The inn's coin is credited by the meals
and beds it sells, so the loop closes through the inn's purse.

Values follow the fiction (owner decision 33): the row's 200 ticks at 36 seconds a tick (Bible 05) is a two-hour kitchen and yard shift; its 6 gold
is a meal (5) and a coin.
"""
from __future__ import annotations

from dataclasses import replace
from math import floor
from typing import Any, Callable, Optional

from src.content.actions import action_ticks, known_action
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, RefusalPurpose
from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus
from src.core.treasury import can_pay
from src.core.updates import ResourceTransferIntent, StrategicUpdate
from src.engine.biological_needs import need_rates
from src.engine.building_services import maintenance_open, offers_work
from src.engine.known_places import known_place, refused_for
from src.engine.need_pull import step_travel_ticks
from src.engine.place_tax import building_holder, tax_on
from src.engine.serves import serves
from src.engine.service_admission import admits
from src.engine.sleep_debt import debt_change_per_tick, must_collapse
from src.engine.starvation import STARVING_LINE, hp_loss_period
from src.engine.walking_clock import own_pace
from src.engine.way_in_range import way_in_range
from src.engine.work_wake import held_work_is_threatened

SHIFT_ACTION = "paid_shift"  # the row of ``data/content/actions`` a shift runs on
WAGE_GOLD = 6


def shift_ticks(entity: Any) -> int:
    """How many ticks a shift takes this body, by its row."""
    return action_ticks(SHIFT_ACTION, entity.attributes)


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


def usable_for_meal(state: Any, subject: Any, place: KnownPlace) -> bool:
    """True when the known inn ``place`` can be the subject's inn for a meal: not refused for a meal inside the recheck time, and inside the subject's range (owner decision D57). Read from the subject's own record."""
    return not refused_for(place, RefusalPurpose.MEAL, int(state.tick), perception_settings()) and way_in_range(subject, place.position)


def nearest_inn(state: Any, pos: Any, subject: Any, accept: Callable[[KnownPlace], bool]) -> Optional[Any]:
    """The inn the ``subject`` KNOWS that passes ``accept`` and is nearest to ``pos``, or None; ``accept`` filters the candidates before the nearest is taken. The ONE selection of "the inn": the wage's meal (`meal_position_after`) and "an inn in reach" (`inn_in_reach`, read by the way set, the hunger scorer, the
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
        if place is None or place.place_kind != "inn" or not place.seen_state.open or not accept(place):
            continue
        dist = abs(place.position[0] - pos[0]) + abs(place.position[1] - pos[1])
        if dist < best:
            inn, best = building, dist
    return inn


def inn_in_reach(state: Any, entity: Any, accept: Optional[Callable[[KnownPlace], bool]] = None) -> Optional[Any]:
    """The nearest known inn usable for a meal (:func:`usable_for_meal`), or None: a farther inn stands in for a nearer one that is out of range or refused the body a meal. ``accept`` is the caller's further test on a candidate."""
    return nearest_inn(state, entity.navigation.position, entity, lambda place: usable_for_meal(state, entity, place) and (accept is None or accept(place)))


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


def shift_held(entity: Any) -> bool:
    """True while the body is at work: its action record runs a row of sort ``work``. The task says nothing of it."""
    record = entity.action
    row = None if record is None else known_action(record.action)
    return row is not None and row.sort == "work"


def meal_position_after(state: Any, work_pos: Any, subject: Any) -> Optional[tuple]:
    """Where the wage is spent: the inn nearest to the place of work among the known inns usable for a meal (:func:`usable_for_meal`), or None when there is none."""
    inn = nearest_inn(state, work_pos, subject, lambda place: usable_for_meal(state, subject, place))
    return None if inn is None else (inn.position[0], inn.position[1])


def shift_takeable(entity: Any, state: Any, work_pos: Any) -> bool:
    """True when a shift at ``work_pos`` can be taken now (row 27: a step is offered only if the subject can take it): the subject would reach the meal ALIVE and no
    present threat to life holds, by the same test that interrupts a held shift (``work_wake.held_work_is_threatened``).

    Hunger past the starvation line costs health slowly (decision 36, ``starvation.hp_loss_period``), so the line is not a veto: the ticks to the meal are the same
    whole-step sum the pull uses (``need_pull.step_travel_ticks``: the walk to the work, `shift_ticks` and the walk on to the meal, at the body's own pace); the ticks before the line are
    ``(STARVING_LINE - hunger) / rate`` (0 once past it); the health lost on the way is ``ticks_past_line / hp_loss_period``; the step is takeable while
    ``hp - that`` stays above 0. No new constant, no margin. One definition for the open step, the arrival action and the wake: a shift is never started that the
    next tick would interrupt. A shift also stops when the body collapses, so it is takeable only when the body stays awake to its end (:func:`_awake_to_the_end`); else it sleeps first."""
    return shift_survivable(entity, state, work_pos) and _awake_to_the_end(entity, work_pos) and not held_work_is_threatened(entity, state)


def _awake_to_the_end(entity: Any, work_pos: Any) -> bool:
    """True when the sleep debt stays under the collapse line for the walk to the work and the whole shift."""
    ticks = step_travel_ticks(entity.navigation.position, work_pos, own_pace(entity), float(shift_ticks(entity)))
    return not must_collapse(entity.biological.sleep_debt + ticks * debt_change_per_tick(need_rates(entity)[1], asleep=False))


def shift_survivable(entity: Any, state: Any, work_pos: Any) -> bool:
    """The health half of :func:`shift_takeable`, apart from any present threat: the subject would reach the meal ALIVE after the walk, the shift and the walk on. The SEARCH blocker reads it, so a known workplace counts as "a way to earn
    blocked only by a threat" only when the earn step would open once the threat is gone (S2b-i, rpg-planner rule)."""
    ticks_to_meal = step_travel_ticks(entity.navigation.position, work_pos, own_pace(entity), float(shift_ticks(entity)), meal_position_after(state, work_pos, entity))
    rate = need_rates(entity)[0]
    ticks_before_line = max(0.0, (STARVING_LINE - entity.biological.hunger) / rate) if rate > 0 else float("inf")
    ticks_past_line = max(0.0, ticks_to_meal - ticks_before_line)
    return bool(entity.combat.hp - ticks_past_line / hp_loss_period(entity.combat.max_hp) > 0)


def shift_startable(state: Any, entity: Any, building: Any) -> bool:
    """True when `entity` can start a paid shift at `building` now: it offers a shift, can pay one wage, serves the subject (owner decision 43) and the subject can finish the shift
    before the starvation line with no threat present (:func:`shift_takeable`). The ONE predicate for the open earn step (`work_in_reach`), the arrival action
    (`building_arrival`) and the held shift's own checks; no occupancy test, a tile in reach is a separate matter. No shift is started by a body the inn would serve a meal (`admits(EAT)`): it lacks a place that sells one, not coin."""
    return not admits(entity, "EAT") and offers_work(building) and _can_pay_shift(state, building) and serves(state, entity, building) and shift_takeable(entity, state, building.position)


def shift_offered(state: Any, entity: Any, building: Any) -> bool:
    """True while `building` still offers work and serves this body: what a running shift needs to go on."""
    return offers_work(building) and serves(state, entity, building)


def shift_wage(context: Any, entity: Any, building: Any, since_tick: int, share: Optional[float] = None) -> Optional[ResourceTransferIntent]:
    """The wage of one shift as a transfer: whole when ``share`` is None, else that share of it cut down to whole coins (None when that is no coin).
    Same payer either way; only a whole shift counts as the building's upkeep. One shift is paid once, by its transaction id."""
    coins = WAGE_GOLD if share is None else floor(round(WAGE_GOLD * share, 6))
    if coins <= 0:
        return None
    holder, tax = tax_on(context, building, coins)
    maintenance = maintenance_open(building)  # maintenance first: the capped, counted, treasury-backed shift; else commercial, from the purse alone
    backer = building_holder(context, building) if maintenance else None
    holder = backer if backer is not None else holder
    return ResourceTransferIntent(source_id=building.id, source_kind="WAGE", gold_delta=coins, transfer_kind="WAGE",
                                  transaction_id=f"wage:{entity.id}:{building.id}:{since_tick}", treasury_faction=holder, treasury_gold=tax,
                                  treasury_pays=backer is not None, maintenance_shift=maintenance and share is None)
