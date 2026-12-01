"""An attack's effects land ONCE (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; designer 8020e8fb, 300e4b2e, 8adecba1, CURRENT RULE).

An ENTITY_ACT work item runs `execute_action` as a PROPOSAL on the tick-start state, then ActionRoutingPhase runs it again on the sliding state. Every effect the proposal kept was counted
twice on main (executed on bb1e4a661: weapon wear -2.0 and HUNT quest +2 for a kill; a SKILL never lands; AOE quest +2). Each row runs through the REAL tick, once on the local executor and once
on the worker route (worker_logic.default_simulation_worker), and is RED on main.

K  a landed ordinary ATTACK that kills: MAIN_HAND wear -1.0 and HUNT progress +1 (ch02 section 3).      N  a landed non-kill: wear -1.0, quest 0.
A  AOE_ATTACK that kills: quest +1.                                                                         R2 attackers 1 and 2 both swing, 1 kills, 2 is refused on the dead target: 2 changes nothing.
S1 a ready SKILL lands once: hp lost, cooldown set, stamina drained ONCE, wear -1.0.                         S2 the same skill again before its cooldown is refused and costs no wear and no stamina.
C1 a conclusive kill with ENABLE_COMBAT_ENGAGEMENT ON: the attacker learns the opponent ONCE (main: twice).  C3 a refused swing on a dead target teaches the refused attacker nothing.
(C2, memory_update's own write surviving in the final bundle, is NOT written here: it needs the memory_update field read, listed in the report.)
"""
from __future__ import annotations

import pytest

from src.core.skills import SKILL_REGISTRY
from src.core.state import EquipSlot
from src.engine.rpg_depth import StaminaService
from tests.helpers import act_proposal_scenes as S

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]

ATK = {"action": "ATTACK", "target_id": 10}


def _one_tick(entities, route, **kw):
    return S.tick(S.combat_state(entities, **kw), route)._state


def test_K_a_killing_attack_wears_the_weapon_once_and_advances_the_hunt_once(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route)
    wear, quest = S.wear_and_quest(after, 1)
    assert after.entities[10].combat.alive is False or 10 not in after.entities, "the row needs a kill"
    assert (wear - S.START_DURABILITY, quest) == (-1.0, 1.0)


def test_N_a_landed_non_kill_wears_the_weapon_once_and_advances_no_quest(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1000)], route)
    wear, quest = S.wear_and_quest(after, 1)
    assert after.entities[10].combat.hp < 1000, "the row needs a landed hit"
    assert (wear - S.START_DURABILITY, quest) == (-1.0, 0.0)


def test_A_an_aoe_kill_advances_the_hunt_once(route):
    payload = {"action": "AOE_ATTACK", "target_pos": (11.0, 10.0), "radius": 1}
    after = _one_tick([S.attacker(1, (10.0, 10.0), payload), S.victim(10, (11.0, 10.0), 1)], route)
    _, quest = S.wear_and_quest(after, 1)
    assert quest == 1.0


def test_R2_the_attacker_refused_on_the_dead_target_changes_nothing(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.attacker(2, (12.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route)
    w1, q1 = S.wear_and_quest(after, 1)
    w2, q2 = S.wear_and_quest(after, 2)
    assert (w1 - S.START_DURABILITY, q1) == (-1.0, 1.0)
    assert (w2 - S.START_DURABILITY, q2) == (0.0, 0.0), "a swing the routing refuses must leave no wear and no quest step"


def test_S1_a_ready_skill_lands_once(route):
    skill = {"action": "SKILL", "skill_id": "power_strike", "target_id": 10}
    start = S.attacker(1, (10.0, 10.0), dict(skill), with_skill=True)
    one_drain = StaminaService.drain_skill(start.stamina, SKILL_REGISTRY["power_strike"].cost)
    after = _one_tick([start, S.victim(10, (11.0, 10.0), 1000)], route)
    a = after.entities[1]
    assert after.entities[10].combat.hp < 1000, "the skill must land (on main it never did)"
    assert "power_strike" in a.identity.cooldowns
    assert start.stamina.current - a.stamina.current == one_drain, "stamina drained once"
    assert a.equipment.durability[EquipSlot.MAIN_HAND] - S.START_DURABILITY == -1.0


def test_S2_the_same_skill_again_before_its_cooldown_is_refused_and_costs_nothing(route):
    skill = {"action": "SKILL", "skill_id": "power_strike", "target_id": 10}
    state = S.combat_state([S.attacker(1, (10.0, 10.0), dict(skill), with_skill=True), S.victim(10, (11.0, 10.0), 100000)])
    kernel = S.tick(state, route, ticks=1)
    mid = kernel._state
    stamina_mid, wear_mid, hp_mid = mid.entities[1].stamina.current, mid.entities[1].equipment.durability[EquipSlot.MAIN_HAND], mid.entities[10].combat.hp
    again = S.tick(mid, route, ticks=1)._state
    a = again.entities[1]
    assert again.entities[10].combat.hp == hp_mid, "refused: no second hit while the cooldown runs"
    assert a.equipment.durability[EquipSlot.MAIN_HAND] == wear_mid, "no wear for a refused use"
    assert a.stamina.current >= stamina_mid, "no stamina cost for a refused use"


def test_C1_a_conclusive_kill_teaches_the_attacker_once(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route, combat_learning=True)
    assert S.opponent_samples(after, 1, 10) == 1, "main learns it twice: the proposal's bundle and the routing's"


def test_C3_a_refused_swing_on_a_dead_target_teaches_the_refused_attacker_nothing(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.attacker(2, (12.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route, combat_learning=True)
    assert S.opponent_samples(after, 2, 10) == 0
    assert S.opponent_samples(after, 1, 10) == 1
