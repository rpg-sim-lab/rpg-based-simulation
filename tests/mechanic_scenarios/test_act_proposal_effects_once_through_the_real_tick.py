"""An attack's effects land ONCE (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; designer 8020e8fb, 300e4b2e, 8adecba1, CURRENT RULE, red-tests review v2).

An ENTITY_ACT work item runs `execute_action` as a PROPOSAL on the tick-start state, then ActionRoutingPhase runs it again on the sliding state. Every effect the proposal kept was counted twice on
main (executed on bb1e4a661: weapon wear -2.0 and HUNT quest +2 for a kill; a SKILL never lands; AOE quest +2). Each row runs through the REAL tick, once on the local executor and once on the worker
route (worker_logic.default_simulation_worker). The state is at tick 5 and every body starts at stamina 50.0; an idle control body (id 99) regenerates identically, so `control - actor` is what the act
drained (at tick 0 regeneration hides a drain). The expected outcome of every test on main, with the reason, is in test_plan.md ("Expected outcome on main").

K  a landed ATTACK that kills: wear -1.0, HUNT +1 (no stamina: the kill's XP refills an armed body, see the K docstring).   N  a landed non-kill: wear -1.0, quest 0, stamina 5.0 once.   A  AOE_ATTACK that kills: quest +1, stamina 10.0 once.
R2 attackers 1 and 2, 1 kills, 2 is refused on the dead target: 2 changes nothing (main: -1.0 and +1).
S1 a ready SKILL lands once (hp, cooldown, wear; S1u: the same skill UNARMED, the single stamina drain).   S2 the same held skill, readiness and stamina refilled, is refused with SKILL_ON_COOLDOWN and costs nothing.   S3 it lands again when the cooldown ends.
C1 a conclusive kill with ENABLE_COMBAT_ENGAGEMENT ON: the attacker learns the opponent once.   C2 memory_update's own write (subjective.time.urgency) is in the final bundle.   C3 a refused swing teaches nothing.
D  the defender's armour: a landed hit changes its TORSO leather_armor durability by 0.0 on main AND branch (src/core/items.py:53, data/content/world/items.yaml:26).
AP ALLOCATE_AP spends ONE point and adds ONE attribute point (main: -2/+2 for a 1-point allocation; atk +2 once).  Not emitted by any decision today (text search): a unit-level reachability row.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.skills import skill_row
from src.core.state import EquipSlot
from src.core.treasury import total_coin
from src.engine.rpg_depth import StaminaService
from src.progression.combat_xp import kill_xp
from tests.helpers import act_proposal_scenes as S
from src.core.state import TaskComponent
from src.engine.scheduler import DeterministicScheduler

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]

ATK = {"action": "ATTACK", "target_id": 10}
SKILL = {"action": "SKILL", "skill_id": "power_strike", "target_id": 10}


def _one_tick(entities, route, **kw):
    return S.tick(S.combat_state(entities, **kw), route)._state


def test_K_a_killing_attack_wears_the_weapon_once_and_advances_the_hunt_once(route):
    """Stamina is NOT asserted here: the kill's XP refills an armed body's hp and stamina to max (apply.py:657-690: stats dirty from the weapon wear and `evolution_level_set` set on every XP gain, evolution.py:121), a finding about main with its own repro and ticket. N, A and R2 carry the drain."""
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route)
    wear, quest = S.wear_and_quest(after, 1)
    assert after.entities[10].combat.alive is False or 10 not in after.entities, "the row needs a kill"
    assert (wear - S.START_DURABILITY, quest) == (-1.0, 1.0)  # one tuple so every part shows in the message; main (-2.0, 2.0)


def test_N_a_landed_non_kill_wears_the_weapon_once_and_advances_no_quest(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1000)], route)
    wear, quest = S.wear_and_quest(after, 1)
    assert after.entities[10].combat.hp < 1000, "the row needs a landed hit"
    assert (wear - S.START_DURABILITY, quest, S.stamina_spent(after, 1)) == (-1.0, 0.0, 5.0)  # main (-2.0, 0.0, 10.0)


def test_A_an_aoe_kill_advances_the_hunt_once_and_drains_ten_stamina_once(route):
    payload = {"action": "AOE_ATTACK", "target_pos": (11.0, 10.0), "radius": 1}
    after = _one_tick([S.attacker(1, (10.0, 10.0), payload), S.victim(10, (11.0, 10.0), 1)], route)
    _, quest = S.wear_and_quest(after, 1)
    assert (quest, S.stamina_spent(after, 1)) == (1.0, 10.0)  # main (2.0, 20.0)


def test_A2_an_aoe_kill_of_the_target_and_of_a_splash_victim_pays_xp_and_creates_no_coin(route):
    """No kill creates coin (EXCH-02; owner #1093 8025134361, item 3). On main the world's coin rose by level x 5 per kill."""
    payload = {"action": "AOE_ATTACK", "target_pos": (11.0, 10.0), "radius": 1}
    target, splashed = S.victim(10, (11.0, 10.0), 1), S.victim(11, (12.0, 10.0), 1)
    before = S.combat_state([S.attacker(1, (10.0, 10.0), payload), target, splashed])
    after = S.tick(before, route)._state
    assert [e for e in (10, 11) if e in after.entities and after.entities[e].combat.alive] == [], "the row needs both kills"
    killer = after.entities[1]
    expected_xp = sum(kill_xp(before.entities[1], v).amount for v in (target, splashed))
    assert (total_coin(after) - total_coin(before), killer.identity.evolution_points) == (0, expected_xp)


def test_R2_the_attacker_refused_on_the_dead_target_changes_nothing(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.attacker(2, (12.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route)
    w1, q1 = S.wear_and_quest(after, 1)
    w2, q2 = S.wear_and_quest(after, 2)
    # attacker 2 (this row's own claim) is asserted FIRST: on main attacker 1 also fails (-2.0, 2.0), which is K's cause, and must not hide this row's point
    assert (w2 - S.START_DURABILITY, q2, S.stamina_spent(after, 2)) == (0.0, 0.0, 0.0), "main: the refused swing kept the proposal's wear (-1.0), quest step (+1) and stamina"
    assert (w1 - S.START_DURABILITY, q1) == (-1.0, 1.0)


def test_S1_a_ready_skill_lands_once(route):
    """hp, cooldown and wear only. Stamina is NOT asserted for an ARMED user: EvolutionSystem runs on ANY identity update (evolution.py:37) and a skill's identity update is its cooldown, so `evolution_level_set` is set with no XP and
    the weapon wear makes the stats dirty: any identity update + a stat recalculation refills hp and stamina to max (apply.py:657-690; the same finding as K, own ticket). S1u carries the single drain with an UNARMED user."""
    start = S.attacker(1, (10.0, 10.0), dict(SKILL), with_skill=True)
    after = _one_tick([start, S.victim(10, (11.0, 10.0), 1000)], route)
    a = after.entities[1]
    assert after.entities[10].combat.hp < 1000, "the skill must land (on main it never did)"
    assert "power_strike" in a.identity.cooldowns
    assert a.equipment.durability[EquipSlot.MAIN_HAND] - S.START_DURABILITY == -1.0


def test_S1u_the_same_skill_by_an_unarmed_body_lands_once_and_drains_stamina_once(route):
    """No weapon, so no wear and no dirty stats: no refill. Lands once, the cooldown is set, stamina is spent exactly once (the skill's cost). On main the skill never lands (RED)."""
    start = S.attacker(1, (10.0, 10.0), dict(SKILL), with_skill=True, armed=False)
    one_drain = StaminaService.drain_skill(start.stamina, skill_row("power_strike").cost)
    after = _one_tick([start, S.victim(10, (11.0, 10.0), 1000)], route)
    a = after.entities[1]
    assert after.entities[10].combat.hp < 1000, "the skill must land (on main it never did)"
    assert "power_strike" in a.identity.cooldowns
    assert S.stamina_spent(after, 1) == one_drain, "stamina drained once"


def _refill(state, eid):
    """The attacker's readiness and stamina back to full, and the control's stamina to full, so a refusal cannot be a readiness or stamina refusal. The skill is staged again: a held skill is chosen again
    after each swing, so the brain may have replaced it; and no blow or started fight wakes the attacker off it."""
    ents = dict(state.entities)
    a = ents[eid]
    a = replace(a, combat=replace(a.combat, readiness=100.0, last_hit_tick=None), stamina=replace(a.stamina, current=100.0),
                task=TaskComponent(work_kind="ENTITY_ACT", payload=dict(SKILL)), strategic=replace(a.strategic, current_project_id=None, current_objective_id=None))
    assert not DeterministicScheduler._is_fight_woken(a, state, "ENTITY_ACT"), "setup: the held skill is what runs"
    ents[eid] = a
    c = ents[S.CONTROL_ID]
    ents[S.CONTROL_ID] = replace(c, stamina=replace(c.stamina, current=100.0))
    return replace(state, entities=ents)


def test_S2_the_same_skill_again_before_its_cooldown_is_refused_for_the_cooldown_and_costs_nothing(route):
    state = S.combat_state([S.attacker(1, (10.0, 10.0), dict(SKILL), with_skill=True), S.victim(10, (11.0, 10.0), 100000)])
    mid = S.tick(state, route)._state
    hp_mid, wear_mid = mid.entities[10].combat.hp, mid.entities[1].equipment.durability[EquipSlot.MAIN_HAND]
    again = S.tick(_refill(mid, 1), route)._state
    assert again.entities[10].combat.hp >= hp_mid, "refused: no second hit while the cooldown runs (the victim may heal 1 a tick, so no lower hp)"
    assert "SKILL_ON_COOLDOWN" in str(again.entities[1].navigation.last_failure_reason), "refused for the cooldown, not for readiness"
    assert again.entities[1].equipment.durability[EquipSlot.MAIN_HAND] == wear_mid, "no wear for a refused use"
    assert S.stamina_spent(again, 1) == 0.0, "no stamina cost for a refused use"


def test_S3_the_same_held_skill_lands_again_exactly_when_the_cooldown_ends(route):
    """The skill is ready again 60 ticks after it lands (skills.yaml; ready = current_tick + cooldown, refused while `current_tick < ready`). Tick 1 is state tick 5, so it is ready at state tick 65: the clock is
    moved after the first tick so that steps 2, 3 and 4 run at state ticks 63, 64 and 65, and the landings are exactly steps 1 and 4. A miss is a STOP."""
    state = S.combat_state([S.attacker(1, (10.0, 10.0), dict(SKILL), with_skill=True), S.victim(10, (11.0, 10.0), 100000)])
    hits = []
    hp = state.entities[10].combat.hp
    for n in range(1, 5):
        if n == 2:
            state = replace(state, tick=state.tick + skill_row("power_strike").cooldown - 3)
        state = S.tick(state if n == 1 else _refill(state, 1), route)._state
        now = state.entities[10].combat.hp
        if now < hp:
            hits.append(n)
        hp = now
    assert hits == [1, 4], f"landed on ticks {hits}"


def test_C1_a_conclusive_kill_teaches_the_attacker_once(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route, combat_learning=True)
    assert S.opponent_samples(after, 1, 10) == 1, "main learns it twice: the proposal's bundle and the routing's"


def _with_deadline(body):
    """A deadline on the attacker so `calculate_urgencies` has something to write: at state tick 5, expiry 50, urgency = 1.0 - (45 / 100) * 0.9 = 0.595 (domains/time/service.py); `{}` without it."""
    from src.core.cognition import DeadlineEntry

    time = replace(body.cognition.subjective.time, deadlines={"d": DeadlineEntry(target_id="d", expiry_tick=50)})
    return replace(body, cognition=replace(body.cognition, subjective=replace(body.cognition.subjective, time=time)))


def test_C2_memory_updates_own_write_survives_the_combat_learning_bundle(route):
    """ENABLE_MEMORY_UPDATE defaults OFF, so it is ON in both runs. memory_update (runs first) read-through-merges the staged bundle and writes `subjective.time.urgency`; the routing then sets the
    combat-learning bundle. With the proposal's bundle gone the final urgency must equal the learning-OFF run's. The urgency must also have CHANGED from its start, else the row is NOT PRODUCED."""
    def run(learning):
        state = S.combat_state([_with_deadline(S.attacker(1, (10.0, 10.0), ATK)), S.victim(10, (11.0, 10.0), 1)], combat_learning=learning, memory_update=True)
        before = state.entities[1].cognition.subjective.time.urgency
        return before, S.tick(state, route)._state.entities[1].cognition.subjective.time.urgency

    before_on, on = run(True)
    before_off, off = run(False)
    assert on != before_on, "NOT PRODUCED: memory_update did not change the urgency, so the row proves nothing"
    assert on == off


def test_C3_a_refused_swing_on_a_dead_target_teaches_the_refused_attacker_nothing(route):
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), S.attacker(2, (12.0, 10.0), ATK), S.victim(10, (11.0, 10.0), 1)], route, combat_learning=True)
    assert S.opponent_samples(after, 2, 10) == 0, "main: the refused swing's proposal bundle taught a win that did not happen"
    assert S.opponent_samples(after, 1, 10) == 1


def test_D_a_landed_hit_wears_no_armour_on_main_or_branch(route):
    """Catalog item: leather_armor, TORSO (src/core/items.py:53, data/content/world/items.yaml:26): a preservation row, 0.0 on both."""
    vic = S.victim(10, (11.0, 10.0), 1000)
    vic = replace(vic, equipment=replace(vic.equipment, slots={EquipSlot.TORSO: "leather_armor"}, durability={EquipSlot.TORSO: 100.0}))
    after = _one_tick([S.attacker(1, (10.0, 10.0), ATK), vic], route)
    assert after.entities[10].combat.hp < 1000, "the row needs a landed hit"
    assert after.entities[10].equipment.durability[EquipSlot.TORSO] == 100.0


def test_AP_allocate_ap_spends_one_point_and_adds_one_attribute_point(route):
    hero = S.attacker(1, (10.0, 10.0), {"action": "ALLOCATE_AP", "attribute": "strength", "amount": 1})
    hero = replace(hero, identity=replace(hero.identity, unspent_ap=3))
    str0, atk0 = hero.attributes.strength, hero.combat.atk
    after = _one_tick([hero], route)
    a = after.entities[1]
    assert (a.identity.unspent_ap, a.attributes.strength - str0) == (2, 1), "main: unspent 1 and strength +2 (the proposal's deltas are summed). atk is not asserted: a derived-stat recalculation (apply.py:645-690) can overwrite the delta"
    print("ALLOCATE_AP atk delta (reported, not asserted):", a.combat.atk - atk0)
