"""EXCH-02 (owner decision 34): a shift of work at an inn. The WORK task asks; the action step runs it on the body's record, pays WAGE_GOLD once, out of
the inn's own purse, on its last tick, or the part done when stopped early; a short purse pays nothing."""
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.content import actions
from src.core.action_record import ActionClearReason, ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.conservation import ResourceTransactionResolver
from src.core.enums import Faction, ReasonCode
from src.core.treasury import treasury_key
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent
from src.engine.domain.action_router import ActionRouter
from src.engine.building_services import offers_work
from src.core.cognition import RefusalPurpose
from src.engine.known_places import arrival_refusals
from src.engine.serves import serves
from src.core.state import TaskComponent
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.work_shift import WAGE_GOLD, shift_payable, shift_ticks

SHIFT_TICKS = 200  # the row's length (data/content/actions/action_rows.yaml)


# 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): ``nearest_work`` (the true-map finder that read each building's purse and whether it serves the subject at decision time) is gone: a subject finds work from its KNOWN
# places by the sign, and the purse, the pay and the faction are read at the DOOR. This helper is the removed finder's rule written with the door's own public predicates (``offers_work``, ``shift_payable``, ``serves``), so every case this file
# covered (purse, closed, poor employer, a kind that is not served, treasury backing, a hall whose maintenance is done) is still asserted, now as the door's verdict. Ties keep the lower id.
def _hireable(state, entity):
    px, py = entity.navigation.position
    found = [(abs(b.position[0] - px) + abs(b.position[1] - py), b.id, b) for b in state.buildings.values() if offers_work(b) and shift_payable(state, b) and serves(state, entity, b)]
    return min(found, key=lambda t: t[:2])[2] if found else None


def _world(inn_gold=100, pos=(5.0, 6.0), tick=1):
    inn = BuildingState(id=10, kind="inn", position=(5.0, 5.0), functional=True, inventory=InventoryComponent(gold=inn_gold), hires_for_pay=True, maintenance_shifts_needed=1)
    ent = V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(*pos).inventory(gold=0).social(public_reputation=0.0).build()
    return AuthoritativeState(tick=tick, seed=1, entities={1: ent}, buildings={10: inn}, town_tiles={(5, 5), (5, 6)}), ent, inn


def _shift(state, done, *, since=1, **entity_update):
    """One run of the action step on the subject's shift at the inn, ``done`` ticks after it began: (the body's staged update)."""
    ent = replace(state.entities[1], action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), since, since + SHIFT_TICKS - 1))
    staged = replace(state, tick=since + done, entities={1: ent})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, **entity_update)} if entity_update else {})
    return BodyActionPhase.run(staged, update).entity_updates.get(1)


def _wage(state, done=SHIFT_TICKS - 1, **kwargs):
    (wage,) = _shift(state, done, **kwargs).resource_transfers
    return wage


def test_no_wage_before_the_shift_is_done_and_the_wage_on_its_last_tick():
    state, ent, inn = _world()
    before = _shift(state, SHIFT_TICKS - 2, since=100)  # only the stamina of one tick
    assert not before.resource_transfers and before.action is None
    last = _shift(state, SHIFT_TICKS - 1, since=100)
    (wage,) = last.resource_transfers
    assert wage.source_kind == "WAGE" and wage.source_id == 10 and wage.gold_delta == WAGE_GOLD
    assert last.action.clear_reason is ActionClearReason.FINISHED and wage.transaction_id == "wage:1:10:100"  # one shift is paid once


def test_the_router_only_asks_and_the_action_step_starts_the_shift():
    state, ent, inn = _world()
    out = ActionRouter.execute_action(ent, {"action": "WORK", "target_id": 10}, 7, None, state)[1]
    assert not out.resource_transfers
    asking = replace(ent, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": 10}))
    started = BodyActionPhase.run(replace(state, tick=7, entities={1: asking}), StateUpdate()).entity_updates[1]
    assert started.action.set_record == ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), 7, 7 + SHIFT_TICKS - 1)
    assert started.task.payload_set == {}


def test_the_wage_comes_out_of_the_inns_purse_and_a_short_purse_pays_nothing():
    state, ent, inn = _world(inn_gold=100)
    wage = _wage(state)
    paid = ResourceTransactionResolver.resolve(state, ent, wage, reservations={})
    assert paid.accepted and paid.inventory_update.gold_delta == WAGE_GOLD and paid.building_update.inventory.gold_delta == -WAGE_GOLD
    short, ent2, _ = _world(inn_gold=WAGE_GOLD - 1)
    refused = ResourceTransactionResolver.resolve(short, ent2, wage, reservations={})
    assert not refused.accepted and refused.reason == ReasonCode.LIQUIDITY_EXHAUSTED


def test_a_subject_away_from_an_inn_has_no_shift_and_the_task_ends():
    state, ent, inn = _world(pos=(5.0, 9.0))
    asking = replace(ent, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": 10}))
    out = BodyActionPhase.run(replace(state, entities={1: asking}), StateUpdate()).entity_updates[1]
    assert out.task.payload_set == {} and out.action is None and not out.resource_transfers


@pytest.mark.parametrize("done,coins", [(33, 0), (34, 1), (100, 3), (120, 3), (199, 5)])
def test_a_shift_stopped_early_pays_the_part_done_in_whole_coins(done, coins):
    state, ent, inn = _world()
    stopped = _shift(state, done, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "REST"}))
    assert stopped.action.clear_reason is ActionClearReason.CHOSE_OTHER
    assert [t.gold_delta for t in stopped.resource_transfers] == ([coins] if coins else [])


@pytest.mark.parametrize("damage,done,coins,reason", [(50, SHIFT_TICKS - 1, 5, ActionClearReason.HIT), (1, SHIFT_TICKS - 1, 6, ActionClearReason.FINISHED)])
def test_a_hit_in_the_last_tick_stops_the_shift_only_when_it_is_hard(damage, done, coins, reason):
    state, ent, inn = _world()
    out = _shift(state, done, combat=CombatUpdate(damage_taken=damage))
    assert out.action.clear_reason is reason and [t.gold_delta for t in out.resource_transfers] == [coins]


def test_a_dead_worker_and_a_building_that_is_gone_pay_nothing_and_a_closed_one_pays_the_part():
    state, ent, inn = _world()
    assert not _shift(state, 100, combat=CombatUpdate(alive_set=False)).resource_transfers
    assert not _shift(replace(state, buildings={}), 100).resource_transfers
    assert _shift(replace(state, buildings={10: replace(inn, maintenance_shifts_needed=0, hires_for_pay=False)}), 100).resource_transfers[0].gold_delta == 3


def test_a_part_is_backed_by_the_treasury_like_a_whole_wage_but_is_no_upkeep_shift():
    state, ent = _held_world(inn_gold=0)
    state = replace(state, global_resources={treasury_key(int(Faction.HERO_GUILD)): 100.0})
    part =_wage(state, 120, moved_this_tick=True)
    assert part.gold_delta == 3 and part.treasury_pays and not part.maintenance_shift and part.treasury_faction == _wage(state).treasury_faction
    result = ResourceTransactionResolver.resolve(state, ent, part)
    assert result.accepted and result.building_update.maintenance_shifts_done_delta == 0


def test_the_part_and_the_length_follow_the_row_in_data(monkeypatch):
    cat = actions.warmed_catalog()
    row = cat.action_rows["paid_shift"].model_copy(update={"ticks": 100, "part_worth": 0.5})
    changed = SimpleNamespace(action_rows={**cat.action_rows, "paid_shift": row}, action_settings=cat.action_settings, resources=cat.resources)
    monkeypatch.setattr(actions, "warmed_catalog", lambda: changed)
    state, ent, inn = _world()
    assert shift_ticks(ent) == 100
    half = replace(ent, action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), 1, 100))
    stop = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, moved_this_tick=True)})
    out = BodyActionPhase.run(replace(state, tick=81, entities={1: half}), stop).entity_updates[1]
    assert out.resource_transfers[0].gold_delta == 2  # floor(6 x 80/100 x 0.5)


def test_work_opens_only_where_an_inn_could_pay_a_wage():
    state, ent, inn = _world(inn_gold=WAGE_GOLD)
    assert _hireable(state, ent) is inn
    from tests.unit.engine.test_hiring_and_shop_places_are_known_places import walking_to
    # TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: one refusal per service, and the body's own matter writes nothing, so the walker is hungry (a fed body looks for no work)
    walker = replace(walking_to(ent, 10), biological=replace(ent.biological, hunger=60.0))
    assert arrival_refusals(state, walker) == {("building:10", RefusalPurpose.WORK): None}       # the door lets a purse that covers the wage through
    poor, ent2, _ = _world(inn_gold=WAGE_GOLD - 1)
    assert _hireable(poor, ent2) is None
    assert arrival_refusals(poor, replace(walking_to(ent2, 10), biological=walker.biological)) == {("building:10", RefusalPurpose.WORK): int(poor.tick)}  # a purse one coin short is refused at the door, with the tick
    closed = replace(state, buildings={10: replace(inn, functional=False)})
    assert _hireable(closed, ent) is None
    assert not offers_work(closed.buildings[10])                                       # a closed building offers no shift (the door gives it no verdict; asserted on the predicate, the state's building index being the original state's)


def test_only_a_kind_that_keeps_coin_and_trades_is_served_or_hired():
    from src.engine.serves import keeps_coin, serves
    state, ent, inn = _world()
    assert keeps_coin(ent) and serves(state, ent, inn)
    wolf = replace(ent, kind="wolf", identity=replace(ent.identity, properties={"species_id": "wolf"}))
    assert not keeps_coin(wolf) and not serves(state, wolf, inn)
    assert _hireable(state, wolf) is None
    from src.engine.door_answer import DoorAnswer, door_answer
    assert door_answer(state, wolf, inn, RefusalPurpose.WORK) is DoorAnswer.OWN_MATTER   # a body that keeps no coin is not "refused" (TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE): nothing is remembered


def test_a_building_whose_region_belongs_to_a_hostile_faction_does_not_serve():
    from src.core.enums import Faction
    from src.core.state import RegionState
    state, ent, inn = _world()
    owner = Faction.MONSTER_HORDE
    region = RegionState(id="r", name="r", bounds=(0, 0, 20, 20), owner_faction_id=int(owner))
    hostile = replace(state, regions={"r": region})
    human = replace(ent, identity=replace(ent.identity, faction=Faction.TOWN_GUARD if hasattr(Faction, "TOWN_GUARD") else Faction.HERO_GUILD,
                                          properties={"species_id": "human", "faction_id": "town_council"}))
    from src.engine.serves import serves
    assert not serves(hostile, human, inn)  # a monster horde region does not serve a town council member
    free = replace(state, regions={"r": replace(region, owner_faction_id=None)})
    assert serves(free, human, inn)  # a region with no owner serves anyone with the trait


def _held_world(inn_gold=100):
    from src.core.enums import Faction
    from src.core.state import RegionState
    state, ent, inn = _world(inn_gold=inn_gold)
    return replace(state, regions={"r": RegionState(id="r", name="R", bounds=(0, 0, 50, 50), owner_faction_id=int(Faction.HERO_GUILD))}), ent


def test_a_maintenance_shift_is_counted_and_asks_the_treasury_to_back_the_wage():
    """Maintenance first (ruling 66): while the building still needs shifts this period, the wage is treasury-backed and counted."""
    state, ent = _held_world()
    wage = _wage(state)
    assert wage.gold_delta == WAGE_GOLD == 6 and wage.treasury_pays and wage.maintenance_shift and wage.treasury_faction is not None


def test_a_commercial_shift_is_paid_from_the_purse_alone_once_maintenance_is_done():
    state, ent = _held_world()
    done = replace(state.buildings[10], maintenance_shifts_done=1)
    state = replace(state, buildings={**state.buildings, 10: done})
    wage = _wage(state)
    assert not wage.treasury_pays and not wage.maintenance_shift


def test_a_building_with_no_maintenance_need_and_no_commercial_work_offers_none():
    from src.engine.building_services import offers_work
    state, _, _ = _world()
    plain = replace(state.buildings[10], maintenance_shifts_needed=0, hires_for_pay=False)
    assert not offers_work(plain)
    assert offers_work(replace(plain, hires_for_pay=True)) and offers_work(replace(plain, maintenance_shifts_needed=1))


def test_the_conservation_cap_refuses_a_counted_shift_once_the_need_is_met():
    from src.core.conservation import ResourceTransactionResolver
    state, ent = _held_world()
    wage = _wage(state)
    assert ResourceTransactionResolver.resolve(state, ent, wage).building_update.maintenance_shifts_done_delta == 1
    full = replace(state, buildings={**state.buildings, 10: replace(state.buildings[10], maintenance_shifts_done=1)})
    assert not ResourceTransactionResolver.resolve(full, ent, wage).accepted


def _with_hall(state, *, hall_gold=0, treasury=100.0, done=0):
    """A town hall (not an inn) that needs 3 maintenance shifts, on ground held by the hero guild."""
    from src.core.enums import Faction
    from src.core.state import RegionState
    from src.core.treasury import treasury_key
    hall = BuildingState(id=20, kind="town_hall", position=(5.0, 9.0), functional=True, inventory=InventoryComponent(gold=hall_gold),
                         maintenance_shifts_needed=3, maintenance_shifts_done=done)
    region = RegionState(id="r", name="R", bounds=(0, 0, 50, 50), owner_faction_id=int(Faction.HERO_GUILD))
    return replace(state, buildings={**state.buildings, 20: hall}, regions={"r": region},
                   global_resources={treasury_key(int(Faction.HERO_GUILD)): treasury})


def test_work_is_found_at_a_non_inn_building_that_needs_maintenance_and_the_treasury_can_back_it():
    state, ent, inn = _world(inn_gold=0)  # the inn's purse is empty and its own maintenance is done: it cannot hire
    state = replace(state, buildings={10: replace(inn, maintenance_shifts_done=1)})
    state = _with_hall(state)
    assert _hireable(state, ent).kind == "town_hall"
    assert _hireable(_with_hall(state, treasury=0.0), ent) is None            # an empty treasury cannot back the wage, the hall's purse is empty
    assert _hireable(_with_hall(state, treasury=0.0, hall_gold=6), ent).kind == "town_hall"  # its own purse covers one wage
    assert _hireable(_with_hall(state, done=3), ent) is None                  # its maintenance for the period is done: it offers no more
