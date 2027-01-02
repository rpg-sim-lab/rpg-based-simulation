"""Gaining XP without a level does not refill an armed body (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA; plan 04841d62, test plan fa66e71f).

Every row is ONE real tick (`Kernel.tick_once`) on a compiled frontier human at half its DERIVED max_hp and stamina 50.0, on BOTH routes (local executor, worker route), the shape of the executed
compiled_refill_repro (#715 7300418150). The numbers EXECUTED on main (b7ae07560): A' hp 50 -> 100 (max), stamina 50 -> 100; B' and C' hp 50, stamina 42 (PRE-STRIP; 47.0 on b602b8305, red_first.out 12680996); D' level 2, hp 111 (new max), stamina 100.
A row with no executed number carries a PREDICTION in its docstring; a result that differs is a STOP to the designer.
A'  armed kill, XP 10, no level.    B' unarmed kill (control).    C' armed non-lethal hit (control).    D' armed kill that really raises the level (stamina refills; health rises with the maximum).
S   a landed ARMED skill: hp and stamina as the act left them (cooldown identity update + wear).    AP  ALLOCATE_AP at a body below max hp: never to max by itself.
Not staged by an act, so in the direct file only: quest XP with an equipment change, XP with a wound, role, recipe, territory, dirty-test identity fields. REPORTED, no test: a killer that dies in the tick.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.skills import skill_row
from src.core.state import EquipSlot
from src.engine.rpg_depth import StaminaService
from tests.helpers import act_proposal_scenes as S
from tests.helpers import xp_refill_scenes as X

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES), pytest.mark.usefixtures("blows_land_at_once")]


def _run(route, **scene):
    state, hid, gid = X.compiled_scene(**scene)
    before = state.entities[hid]
    after = S.tick(state, route)._state
    return before, after.entities[hid], after.entities.get(gid)


def test_A_prime_an_armed_kill_that_gains_xp_without_a_level_keeps_hp_and_spends_stamina(route):
    """PREDICTION (executed on main): main hp 100 = max and stamina 100 = max. After: hp unchanged (half of max), stamina equal to C' on the same route (the SAME armed attack without a kill: B1 amendment 2026-12-02 corrected back: C' reads 47.0 on b602b8305, red_first.out 12680996; the 42 was pre-strip b7ae07560), level 1, XP 10 (7 since levelling step 2's kill_xp; 33 at step 3's interim kill_xp_bonus 50; 5 at the fight-XP shape value 8), wear 1.0."""
    before, after, goblin = _run(route, armed=True, goblin_hp=1)
    assert goblin is None or goblin.combat.alive is False, "the row needs a kill"
    assert (after.identity.evolution_level, after.identity.evolution_points) == (1, 5)  # kill_xp: 8 x 1 x small/medium 1/1.5 = 5.3 -> 5 (fight-XP shape values, owner #1045 7407486804; step 2 owner #1045 7373111350 A)
    assert after.equipment.durability[EquipSlot.MAIN_HAND] == 99.0
    assert after.combat.hp == before.combat.hp, "hp refilled by XP alone"
    _, c_after, _ = _run(route, armed=True, goblin_hp=1000)
    assert after.stamina.current == c_after.stamina.current, "stamina differs from the same attack without a kill: the act's drain plus regeneration only (C' on b602b8305: 47.0)"
    assert after.stamina.current < after.stamina.max_stamina, "stamina never reaches max in this tick unless the arithmetic gives it"


def test_B_prime_an_unarmed_kill_is_the_control_and_is_green_on_main(route):
    """hp 50 (unchanged), stamina 45.0 = 50 - 5.0 attack drain; the blow empties the bar, so nothing comes back (it read 47.0 while 2.0 did). The 42 executed earlier is pre-strip (b7ae07560, double drain)."""
    before, after, _ = _run(route, armed=False, goblin_hp=1)
    assert (after.combat.hp, after.stamina.current) == (before.combat.hp, 45.0)


def test_C_prime_an_armed_non_lethal_hit_is_the_control_and_is_green_on_main(route):
    """hp 50 (unchanged), stamina 45.0 (the attack drain alone), max_hp unchanged."""
    before, after, _ = _run(route, armed=True, goblin_hp=1000)
    assert after.combat.max_hp == before.combat.max_hp, "the row needs an unchanged max_hp"
    assert (after.combat.hp, after.stamina.current) == (before.combat.hp, 45.0)


def test_D_prime_a_real_level_up_in_an_armed_kill_adds_the_rise_of_the_maximum_and_refills_stamina(route):
    """Level 2: hp = hp before + the rise of the maximum (the wound stays, divergence 2.323), stamina = max."""
    before, after, _ = _run(route, armed=True, goblin_hp=1, points=X.xp_for_a_level_minus(5))
    assert after.identity.evolution_level == 2
    rise = after.combat.max_hp - before.combat.max_hp
    assert rise > 0
    assert (after.combat.hp, after.stamina.current) == (before.combat.hp + rise, after.stamina.max_stamina)


def test_S_a_landed_armed_skill_leaves_hp_and_stamina_as_the_act_left_them(route):
    """The executed S1 stamina half: main 100 against 52 expected. PREDICTION main: refill to max (hp = max, stamina = max). After: stamina is the skill's single drain below a control body that only regenerates; hp is not max."""
    state, hid, gid = X.compiled_scene(armed=True, goblin_hp=100000, extra_identity={"learned_skills": {"power_strike"}})
    human = state.entities[hid]
    state = replace(state, entities={**state.entities, hid: replace(human, task=replace(human.task, payload={"action": "SKILL", "skill_id": "power_strike", "target_id": gid})),
                                     S.CONTROL_ID: S.idle_control()})
    before = state.entities[hid]
    ctl = state.entities[S.CONTROL_ID].stamina
    assert (ctl.regen_rate, ctl.rest_regen_rate, ctl.max_stamina) == (before.stamina.regen_rate, before.stamina.rest_regen_rate, before.stamina.max_stamina), "the idle control must regenerate like the compiled human, else stamina_spent carries the difference"
    after = S.tick(state, route)._state
    a = after.entities[hid]
    assert "power_strike" in a.identity.cooldowns, "the skill must land"
    drain = StaminaService.drain_skill(before.stamina, skill_row("power_strike").cost)
    assert before.stamina.current - a.stamina.current == drain, "stamina refilled or drained other than once"  # nothing comes back on the tick the bar is emptied
    assert a.combat.hp < a.combat.max_hp and a.combat.hp <= before.combat.hp + 1, "hp refilled"



def test_AP_an_attribute_point_spent_below_full_hp_never_refills_to_max(route):
    """Row 12 (designer Q5) at the real tick: ALLOCATE_AP stages its own hp_delta; hp after = hp before + that delta (+ at most the 1 natural heal), clamped to the new max; stamina is the act's
    drain and regeneration only. PREDICTION main: refill to max (the number is printed by the red-first run, not assumed)."""
    state, hid, gid = X.compiled_scene(armed=False, goblin_hp=1000, payload={"action": "ALLOCATE_AP", "attribute": "vitality", "amount": 1}, extra_identity={"unspent_ap": 3})
    before = state.entities[hid]
    after = S.tick(state, route)._state.entities[hid]
    assert after.identity.unspent_ap == before.identity.unspent_ap - 1, "the row needs a spent point"
    assert after.combat.hp < after.combat.max_hp, "refilled to max by an AP spend"
    assert after.combat.hp - before.combat.hp <= 10 + 1
    assert after.stamina.current < after.stamina.max_stamina
