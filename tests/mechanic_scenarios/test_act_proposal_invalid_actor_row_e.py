"""Row E: an INVALID actor's scheduled act leaves nothing behind (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; owner 7297622212: BLOCKER before merge).

A stunned, frozen, dead or inactive body is refused by actor_validity (`has_task` makes `has_any_proposal` True: every ENTITY_ACT update carries a TaskUpdate that the allowlist keeps, so the body is
still cleaned and rejected with one GLOBAL_PROPOSAL event) and by the routing's legality check. What the PROPOSAL kept on main (wear, quest, stamina, cooldowns, a service's transfers) is what this row
proves is gone. actor_validity.py is not touched by the fix. Real tick, local executor and worker route. Stunned bodies carry TUPLE wounds and scars (a list makes the read-only view drop the status).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import EquipSlot, InventoryComponent
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import stack

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES), pytest.mark.usefixtures("blows_land_at_once")]


def _only_rejection(rec: S.Recorder, body_id: int) -> None:
    mine = [e for e in rec.global_proposals if e["actor"] == body_id]
    assert len(mine) == 1, f"one GLOBAL_PROPOSAL rejection for the invalid actor, saw {rec.global_proposals}"


def test_E_stunned_attack_on_a_would_be_kill_leaves_no_wear_no_quest_no_stamina_no_cooldown_no_learning(route, monkeypatch):
    """PRESERVATION (GREEN on main, with its reason): `execute_attack` calls `verify_attack_legality`, which refuses a stunned attacker (legality.py:280) on the worker's view, so the PROPOSAL itself is refused and carries nothing to leak. The victim is at 1 hp so a proposal that ran would be a kill. The row that shows row E biting is the killed-in-the-pass case and the stunned ALLOCATE_AP below."""
    rec = S.Recorder().install(monkeypatch)
    hero = S.tuples(S.stunned(S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})))
    state = S.combat_state([hero, S.victim(10, (11.0, 10.0), 1)], combat_learning=True)
    after = S.tick(state, route)._state
    a = after.entities[1]
    kept = (a.equipment.durability[EquipSlot.MAIN_HAND] - S.START_DURABILITY, a.strategic.projects["hunt_goblins"].current_value, S.stamina_spent(after, 1), S.opponent_samples(after, 1, 10))
    assert kept == (0.0, 0.0, 0.0, 0), "wear, quest, stamina, learning samples: preservation: a stunned attacker's proposal is refused at its source (legality.py:280), so nothing is kept on main or the branch"
    assert dict(a.identity.cooldowns) == dict(hero.identity.cooldowns)
    assert after.entities[10].combat.hp == 1 and after.entities[10].combat.alive, "a stunned body does not hit"
    _only_rejection(rec, 1)


def test_E_dead_at_tick_start_actor_is_never_scheduled_so_nothing_is_proposed(route):
    """Preservation: a body dead at tick start makes no proposal at all (it is not scheduled), on main and branch."""
    hero = S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})
    hero = replace(hero, combat=replace(hero.combat, alive=False, hp=0), lifecycle=replace(hero.lifecycle, active=False))
    after = S.tick(S.combat_state([hero, S.victim(10, (11.0, 10.0), 1)], combat_learning=True), route)._state
    assert S.wear_and_quest(after, 1) == (S.START_DURABILITY, 0.0)
    assert after.entities[10].combat.hp == 1


def test_E_an_actor_killed_earlier_in_the_same_routing_pass_leaves_no_wear_no_quest_no_stamina_no_learning(route):
    """The reachable dead case: body 1 (lower id, routed first) kills body 2, which holds a pending killing ATTACK on body 3. Body 2's proposal was built on the tick-start state, where it was alive."""
    from src.core.enums import Faction

    killer = S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 2})
    doomed = S.attacker(2, (11.0, 10.0), {"action": "ATTACK", "target_id": 3}, hp=1, quest_target="hero")
    doomed = replace(doomed, kind="goblin", identity=replace(doomed.identity, faction=Faction.MONSTER_HORDE))
    third = replace(S.victim(3, (12.0, 10.0), 1), kind="hero", identity=replace(S.victim(3, (12.0, 10.0), 1).identity, faction=Faction.HERO_GUILD))
    after = S.tick(S.combat_state([killer, doomed, third], combat_learning=True), route)._state
    assert 2 in after.entities and after.entities[2].combat.alive is False, "the row needs body 2 killed in this pass"
    assert 3 in after.entities and after.entities[3].combat.hp == 1, "the dead body's swing hit nobody"
    b2 = after.entities[2]
    kept = (b2.equipment.durability[EquipSlot.MAIN_HAND] - S.START_DURABILITY, b2.strategic.projects["hunt_goblins"].current_value, b2.stamina.current >= S.START_STAMINA, S.opponent_samples(after, 2, 3))
    assert kept == (0.0, 0.0, True, 0), "wear, quest (the hunt targets kind hero, body 3), stamina not spent, learning samples: main keeps the proposal's (-1.0, 1.0, False, 1)"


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


def test_E_stunned_work_at_its_paying_tick_pays_only_the_part_done(route, monkeypatch):
    """A collapse stops a shift before its end is looked at (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): 199 of 200 ticks pay 5 of 6, never the whole wage."""
    from src.engine.building_services import offers_work

    rec = S.Recorder().install(monkeypatch)
    state = S.world()
    b = next(x for x in sorted(state.buildings.values(), key=lambda x: x.id) if offers_work(x))
    e = S.human_body(state)
    st = S.staged(state, {"inventory": InventoryComponent(gold=200)}, (float(b.position[0]), float(b.position[1])))
    st = replace(st, tick=300)
    body = replace(S.stunned(next(iter(st.entities.values()))), action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, b.id), 300 - 200 + 1, 300))
    after = S.tick(replace(st, entities={body.id: body}), route)._state
    assert after.entities[body.id].inventory.gold == 205, "the part done, not the wage"
    assert after.entities[body.id].action is None


def test_E_stunned_allocate_ap_spends_no_point_and_adds_no_attribute(route, monkeypatch):
    """ALLOCATE_AP has no stun check and actor_validity cleans neither identity nor attributes, so on main a stunned body's proposal still spends a point and adds strength (by reading: unspent 3 -> 2, strength +1, one GLOBAL_PROPOSAL). Branch: unspent 3, strength +0."""
    rec = S.Recorder().install(monkeypatch)
    hero = S.tuples(S.stunned(S.attacker(1, (10.0, 10.0), {"action": "ALLOCATE_AP", "attribute": "strength", "amount": 1})))
    hero = replace(hero, identity=replace(hero.identity, unspent_ap=3))
    str0 = hero.attributes.strength
    after = S.tick(S.combat_state([hero]), route)._state
    a = after.entities[1]
    assert (a.identity.unspent_ap, a.attributes.strength - str0) == (3, 0)  # main (2, 1)
    _only_rejection(rec, 1)
