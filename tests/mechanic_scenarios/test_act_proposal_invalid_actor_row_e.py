"""Row E: an INVALID actor's scheduled act leaves nothing behind (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; owner 7297622212: BLOCKER before merge).

A stunned, frozen, dead or inactive body is refused by actor_validity (`has_task` makes `has_any_proposal` True: every ENTITY_ACT update carries a TaskUpdate that the allowlist keeps, so the body is
still cleaned and rejected with one GLOBAL_PROPOSAL event) and by the routing's legality check. What the PROPOSAL kept on main (wear, quest, stamina, cooldowns, a service's transfers) is what this row
proves is gone. actor_validity.py is not touched by the fix. Real tick, local executor and worker route. Stunned bodies carry TUPLE wounds and scars (a list makes the read-only view drop the status).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import EquipSlot, InventoryComponent
from src.engine.work_shift import SHIFT_START, SHIFT_TICKS
from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import stack

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]


def _only_rejection(rec: S.Recorder, body_id: int) -> None:
    mine = [e for e in rec.global_proposals if e["actor"] == body_id]
    assert len(mine) == 1, f"one GLOBAL_PROPOSAL rejection for the invalid actor, saw {rec.global_proposals}"


def test_E_stunned_attack_leaves_no_wear_no_quest_no_stamina_no_cooldown(route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    hero = S.tuples(S.stunned(S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})))
    state = S.combat_state([hero, S.victim(10, (11.0, 10.0), 1000)])
    after = S.tick(state, route)._state
    a = after.entities[1]
    assert (a.equipment.durability[EquipSlot.MAIN_HAND], a.strategic.projects["hunt_goblins"].current_value) == (S.START_DURABILITY, 0.0)
    assert a.stamina.current == hero.stamina.current and dict(a.identity.cooldowns) == dict(hero.identity.cooldowns)
    assert after.entities[10].combat.hp == 1000, "a stunned body does not hit"
    _only_rejection(rec, 1)


def test_E_dead_actor_attack_leaves_no_wear_no_quest(route):
    hero = S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})
    hero = replace(hero, combat=replace(hero.combat, alive=False, hp=0), lifecycle=replace(hero.lifecycle, active=False))
    after = S.tick(S.combat_state([hero, S.victim(10, (11.0, 10.0), 1000)]), route)._state
    assert S.wear_and_quest(after, 1) == (S.START_DURABILITY, 0.0)
    assert after.entities[10].combat.hp == 1000


def test_E_stunned_eat_carried_delivers_no_ration_and_feeds_nothing(route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    e = S.human_body(S.world())
    st = S.staged(S.world(), {"inventory": InventoryComponent(gold=100, items=[stack("travel_ration", 3)]), "biological": replace(e.biological, hunger=80.0)}, tuple(map(float, e.navigation.position)))
    body = S.with_task(S.stunned(next(iter(st.entities.values()))), {"action": "EAT", "reason": "EAT_CARRIED"})
    after = S.tick(replace(st, entities={body.id: body}), route)._state
    b = after.entities[body.id]
    assert sum(s.quantity for s in b.inventory.items) == 3, "no ration delivered or eaten"
    assert b.biological.hunger > 79.0
    assert not rec.accepted_for(body.id)
    _only_rejection(rec, body.id)


def test_E_stunned_sell_delivers_no_sale(route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    st, bid, eid = S.service_scene("shop", "SELL", stun=True, items=[stack("iron_ore", 3)])
    after = S.tick(st, route)._state
    b = after.entities[eid]
    assert (b.inventory.gold, sum(s.quantity for s in b.inventory.items)) == (200, 3), "nothing sold, nothing paid"
    assert after.buildings[bid].inventory.gold == st.buildings[bid].inventory.gold
    assert not rec.accepted_for(eid)
    _only_rejection(rec, eid)


def test_E_stunned_work_at_its_paying_tick_pays_no_wage(route, monkeypatch):
    from src.engine.building_services import offers_work

    rec = S.Recorder().install(monkeypatch)
    state = S.world()
    b = next(x for x in sorted(state.buildings.values(), key=lambda x: x.id) if offers_work(x))
    e = S.human_body(state)
    st = S.staged(state, {"inventory": InventoryComponent(gold=200)}, (float(b.position[0]), float(b.position[1])))
    st = replace(st, tick=300)
    body = S.with_task(S.stunned(next(iter(st.entities.values()))), {"action": "WORK", SHIFT_START: 300 - SHIFT_TICKS + 1})
    after = S.tick(replace(st, entities={body.id: body}), route)._state
    assert after.entities[body.id].inventory.gold == 200, "no wage"
    assert not rec.accepted_for(body.id)
    _only_rejection(rec, body.id)
