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
from src.engine.work_shift import SHIFT_START, SHIFT_TICKS
from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import stack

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
    body = S.with_task(next(iter(st.entities.values())), {"action": "EAT", "reason": "EAT_CARRIED"})
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "EAT")
    assert _units(after.entities[body.id]) == 2


def test_EAT_at_an_inn_is_charged_once(route, monkeypatch):
    st, bid, eid = S.service_scene("inn", "EAT", bio={"hunger": 80.0})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "EAT")
    paid = 200 - after.entities[eid].inventory.gold
    assert paid == 5, "main charged 10 for two copies"
    assert after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold == 5


def test_REST_at_an_inn_is_charged_once(route, monkeypatch):
    st, bid, eid = S.service_scene("inn", "REST", bio={"rest_pressure": 80.0})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "REST")
    assert 200 - after.entities[eid].inventory.gold == 10, "main charged 20 for two copies"


def test_REPAIR_is_charged_once(route, monkeypatch):
    st, bid, eid = S.service_scene("blacksmith", "REPAIR")
    body = next(iter(st.entities.values()))
    body = replace(body, equipment=replace(body.equipment, slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: 40.0}))
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, eid, "REPAIR")
    assert 200 - after.entities[eid].inventory.gold == 30, "main charged 60 for two copies"


def test_S1_SELL_is_one_sale_made_by_the_routing_alone(route, monkeypatch):
    """S1: the strip leaves the sale to the routing: one intent, accepted, gold +25, three units out, shop -27/+3 (on main the surviving copy was the PROPOSAL's)."""
    st, bid, eid = S.service_scene("shop", "SELL", items=[stack("iron_ore", 3)])
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "SELL")
    b = after.entities[eid]
    assert (b.inventory.gold - 200, _units(b) - 3) == (25, -3)
    assert (after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold, _units(after.buildings[bid]) - _units(st.buildings[bid])) == (-27, 3)


def test_WORK_at_its_paying_tick_pays_one_wage_with_no_refused_copy(route, monkeypatch):
    state = S.world()
    b = next(x for x in sorted(state.buildings.values(), key=lambda x: x.id) if offers_work(x))
    st = S.staged(state, {"inventory": InventoryComponent(gold=200)}, (float(b.position[0]), float(b.position[1])))
    st = replace(st, tick=300)
    body = S.with_task(next(iter(st.entities.values())), {"action": "WORK", SHIFT_START: 300 - SHIFT_TICKS + 1})
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "WAGE")
    assert after.entities[body.id].inventory.gold - 200 == 6


def test_corpse_meal_is_one_meal_with_no_refused_copy(route, monkeypatch):
    e = S.human_body(S.world())
    pos = tuple(map(float, e.navigation.position))
    st = S.staged(S.world(), {"inventory": InventoryComponent(gold=100), "biological": replace(e.biological, hunger=80.0)}, pos)
    st = replace(st, corpses={**dict(st.corpses), 900: CorpseState(id=900, original_entity_id=999, position=pos, items=[stack("travel_ration", 1)], decay_tick=10_000)})
    body = S.with_task(next(iter(st.entities.values())), {"action": "EAT", "corpse_id": 900})
    rec, after = _run(replace(st, entities={body.id: body}), route, monkeypatch)
    _one_delivery(rec, body.id, "EAT")
    assert 80.0 - after.entities[body.id].biological.hunger == pytest.approx(29.95, abs=0.1), "one meal of 30 (main: the second copy was refused)"


def test_coin_for_one_service_only_pays_it_once_and_is_not_refused(route, monkeypatch):
    """A body with coin for ONE bed: the proposal no longer spends it before the routing's own judgement."""
    st, bid, eid = S.service_scene("inn", "REST", gold=10, bio={"rest_pressure": 80.0})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "REST")
    assert after.entities[eid].inventory.gold == 0


def test_R_control_a_healthy_rest_lodges_once_for_ten(route, monkeypatch):
    """R control (BLOCKER on the branch): ONE claim, ONE accepted REST, gold 20 -> 10, inn +10, hp +5 plus the same untraced +1 if it repeats (a different remainder is reported, not judged)."""
    st, bid, eid = S.service_scene("inn", "REST", gold=20)
    body = next(iter(st.entities.values()))
    body = replace(body, combat=replace(body.combat, hp=50))
    st = replace(st, entities={eid: body})
    rec, after = _run(st, route, monkeypatch)
    _one_delivery(rec, eid, "REST")
    b = after.entities[eid]
    assert (b.navigation.lodged_in, b.inventory.gold) == (bid, 10)
    assert after.buildings[bid].inventory.gold - st.buildings[bid].inventory.gold == 10
    assert b.combat.hp - 50 in (5, 6)
