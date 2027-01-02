"""A building service is delivered and paid ONCE (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; owner 7296111331 'Same branch', designer 95023cce, 7c86751e).

An ENTITY_ACT service (EAT, REST, SELL, WORK, REPAIR, a corpse meal) is built twice: as the worker's PROPOSAL and again by the routing. On main (EXECUTED: kept-twice rows bfa7930d, stage rows cabc8d8d, strip rows
d45eb2bf): EAT carried 2 intents, 2 rations; EAT at an inn 2 intents, charged 10 in total; REST 2 intents, charged 20; REPAIR 2 intents, charged 60; SELL 1 intent (the proposal's copy; the routing made 0);
WORK 2 WAGE intents, the 2nd refused IDEMPOTENCY_VIOLATION, paid once; corpse meal 2 intents, the 2nd refused. On the branch each has ONE resolver intent, ONE accepted result and ONE price, and the branch
rows must not depend on the idempotency guard (no refused copy at all). Real tick, local executor and worker route; counts are the resolver's input intents and its ACCEPTED results, never intents alone.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.world_records import CorpseState
from src.core.state import EquipSlot, InventoryComponent
from src.engine.building_services import offers_work
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import stack
from tests.helpers.meal import on_last_tick

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]


def _run(state, route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    after = S.tick(state, route)._state
    return rec, after


def _units(body) -> int:
    return sum(s.quantity for s in body.inventory.items)


def _one_delivery(rec: S.Recorder, body_id: int, kind: str) -> None:
    mine = [i for i in rec.inputs if i["entity"] == body_id and i["transfer_kind"].upper().endswith(kind)]
    assert len(mine) == 1, f"{kind}: one resolver intent, saw {mine}"
    assert len(rec.accepted_for(body_id)) == 1
    assert not [r for r in rec.results if r["entity"] == body_id and not r["accepted"]], "no refused copy: the row must not lean on a guard"


def test_EAT_carried_eats_one_ration_once(route, monkeypatch):
    e = S.human_body(S.world())
    st = S.staged(S.world(), {"inventory": InventoryComponent(gold=100, items=[stack("travel_ration", 3)]), "biological": replace(e.biological, hunger=80.0)}, tuple(map(float, e.navigation.position)))
    body = next(iter(st.entities.values()))
    body = on_last_tick(st, body, ActionTarget(TargetSort.SELF, body.id))
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "EAT")
    assert _units(after.entities[body.id]) == 2


def _at_the_end_of_an_inn_meal(gold: int = 200):
    st, bid, eid = S.service_scene("inn", "EAT", gold=gold, bio={"hunger": 80.0})
    st = replace(st, tick=301)  # off the upkeep period, which tops up a building's purse
    body = on_last_tick(st, st.entities[eid], ActionTarget(TargetSort.BUILDING, bid))
    return replace(st, entities={eid: body}), bid, eid


def test_EAT_at_an_inn_is_charged_once(route, monkeypatch):
    st, bid, eid = _at_the_end_of_an_inn_meal()
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "EAT")
    paid = 200 - after.entities[eid].inventory.gold
    assert paid == 5, "main charged 10 for two copies"
    assert after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold == 5


@pytest.mark.parametrize("dx", (1.0, 0.0), ids=("beside_the_inn", "on_the_inns_tile"))
def test_REST_at_an_inn_is_charged_once(route, monkeypatch, dx):
    st, bid, eid = S.service_scene("inn", "REST", dx=dx, bio={"sleep_debt": 80.0})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "REST")
    assert 200 - after.entities[eid].inventory.gold == 10, "main charged 20 for two copies"


def test_REPAIR_is_charged_once(route, monkeypatch):
    # TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR: a repair takes 40 ticks; the last one pays half the sword's value (80) for the 60 missing points
    st, bid, eid = S.service_scene("blacksmith", "REPAIR")
    st = replace(st, tick=301)  # off the upkeep period, which tops up a building's purse
    body = next(iter(st.entities.values()))
    body = replace(body, equipment=replace(body.equipment, slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: 40.0}),
                   action=ActionRecord("repair", ActionTarget(TargetSort.BUILDING, bid), 301 - 40 + 1, 301), task=replace(body.task, payload={}))
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, eid, "REPAIR")
    assert 200 - after.entities[eid].inventory.gold == 24
    assert after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold == 24
    assert after.entities[eid].equipment.durability[EquipSlot.MAIN_HAND] == 100.0


def test_S1_SELL_is_one_sale_made_by_the_routing_alone(route, monkeypatch):
    """S1: the strip leaves the sale to the routing: one intent, accepted, three units out, the shop paying 3p and the seller receiving 3p less the place tax. The price is read from the state (the test registry
    prices iron_ore at 1, the catalog at 12 -> 9 in the executed repro): p and the tax are read before the tick and p again after it (a price that moved mid-test is a failure of its own)."""
    from src.engine.place_tax import tax_on
    from src.engine.shop import shop_price

    st, bid, eid = S.service_scene("shop", "SELL", items=[stack("iron_ore", 3)])
    p = shop_price(st, st.buildings[bid], "iron_ore", is_buy=False)
    tax = tax_on(st, st.buildings[bid], 3 * p)[1]
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "SELL")
    b = after.entities[eid]
    assert (b.inventory.gold - 200, _units(b) - 3) == (3 * p - tax, -3)
    assert (after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold, _units(after.buildings[bid]) - _units(st.buildings[bid])) == (-3 * p, 3)
    assert shop_price(after, after.buildings[bid], "iron_ore", is_buy=False) == p


def test_WORK_at_its_paying_tick_pays_one_wage_with_no_refused_copy(route, monkeypatch):
    state = S.world()
    b = next(x for x in sorted(state.buildings.values(), key=lambda x: x.id) if offers_work(x))
    st = S.staged(state, {"inventory": InventoryComponent(gold=200)}, (float(b.position[0]), float(b.position[1])))
    st = replace(st, tick=300)
    body = replace(next(iter(st.entities.values())), action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, b.id), 300 - 200 + 1, 300))
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "WAGE")
    assert after.entities[body.id].inventory.gold - 200 == 6


def test_corpse_meal_is_one_meal_with_no_refused_copy(route, monkeypatch):
    e = S.human_body(S.world())
    pos = tuple(map(float, e.navigation.position))
    st = S.staged(S.world(), {"inventory": InventoryComponent(gold=100), "biological": replace(e.biological, hunger=80.0)}, pos)
    st = replace(st, corpses={**dict(st.corpses), 900: CorpseState(id=900, original_entity_id=999, position=pos, items=[stack("travel_ration", 1)], decay_tick=10_000)})
    body = on_last_tick(st, next(iter(st.entities.values())), ActionTarget(TargetSort.CORPSE, 900))
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "EAT")
    assert 80.0 - after.entities[body.id].biological.hunger == pytest.approx(29.95, abs=0.1), "one meal of 30 (main: the second copy was refused)"


def test_coin_for_one_service_only_a_meal_is_served_once_and_not_refused_after_being_paid_for(route, monkeypatch):
    """The cross effect: with exactly 5 gold (one meal), main by reading has ONE intent, accepted, and the RED is the failure code: the proposal's meal spent the coin on the routing's working body and the routing REFUSES its own (INSUFFICIENT_GOLD). On the branch: one accepted meal, no refusal, no failure reason."""
    st, bid, eid = _at_the_end_of_an_inn_meal(gold=5)
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "EAT")
    b = after.entities[eid]
    assert b.inventory.gold == 0
    assert b.navigation.last_failure_reason is None
    assert b.biological.hunger == pytest.approx(20.05, abs=0.1), "one inn meal relieves 60 (80 -> about 20.05)"


def test_N1_a_healthy_rest_from_beside_the_inn_records_no_false_rejection_and_no_failure_code(route, monkeypatch):
    """N1 (disclosed behaviour change; owner fyi 7300011852). A real lodger stands BESIDE the inn, so the bed claim's own move (`new_position` onto the building's tile) is not pruned by the compactor and
    the trust boundary writes a GLOBAL_PROPOSAL rejection (UNTRUSTED_DIRECT_MOVEMENT) and `navigation.failure_reason` on main. The strip drops the proposal's `new_position` earlier: 0 rejections and no
    failure code; the body lodges either way. (information/phase.py:130 can turn the code into a claim_failed_search observation: a belief path, no frequency claim.)"""
    st, bid, eid = S.service_scene("inn", "REST", dx=1.0, gold=20)
    rec, after = _run(st, route, monkeypatch)
    b = after.entities[eid]
    assert b.navigation.lodged_in == bid, "it lodges on main and on the branch"
    assert [e for e in rec.global_proposals if e["actor"] == eid] == [], "main: one GLOBAL_PROPOSAL (UNTRUSTED_DIRECT_MOVEMENT)"
    assert b.navigation.last_failure_reason is None, "main: UNTRUSTED_DIRECT_MOVEMENT"


@pytest.mark.parametrize("dx", (1.0, 0.0), ids=("beside_the_inn", "on_the_inns_tile"))
def test_R_control_a_healthy_rest_lodges_once_for_ten(route, monkeypatch, dx):
    """R control (BLOCKER on the branch): ONE claim, ONE accepted REST, gold 20 -> 10, inn +10, hp +5 plus the same untraced +1 if it repeats (a different remainder is reported, not judged)."""
    st, bid, eid = S.service_scene("inn", "REST", dx=dx, gold=20)
    body = next(iter(st.entities.values()))
    body = replace(body, combat=replace(body.combat, hp=50))
    st = replace(st, entities={eid: body})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "REST")
    b = after.entities[eid]
    assert (b.navigation.lodged_in, b.inventory.gold) == (bid, 10)
    assert after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold == 10
    assert b.combat.hp - 50 in (5, 6)
