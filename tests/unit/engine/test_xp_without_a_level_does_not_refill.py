"""Direct rows: gaining XP, or any identity update, without a level rise does not refill hp and stamina (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA).

Every row hands ONE `EntityUpdate` to `EvolutionSystem.evaluate` (which writes `evolution_level_set` = the current level on any update with an identity update) and then to the
authoritative per-entity apply (`ApplyPath._apply_entity_update`), on a body at hp 10 and stamina 30.0 (so "refilled to max" and "left as the act left it" cannot be confused). The row's
trigger is in its test name; "direct" because no act stages it (the real-tick rows are in tests/mechanic_scenarios/test_xp_without_a_level_does_not_refill_through_the_real_tick.py).
The PREDICTED outcome on main (apply.py:699: any `evolution_level_set` plus a stats-dirty cause refills) is in each row's docstring and in test_plan.md; a result that differs is a STOP to the designer.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import EquipSlot, WoundState
from src.core.updates import AttributeUpdate, CombatUpdate, EntityUpdate, EquipmentUpdate, IdentityUpdate, RewardUpdate, WoundUpdate
from src.engine.apply import ApplyPath
from src.progression.leveling import LevelingService
from tests.helpers import xp_refill_scenes as X

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

WEAR = EquipmentUpdate(durability_delta={EquipSlot.MAIN_HAND: -1.0})
WOUND = WoundUpdate(wounds_add=[WoundState(id="w1", kind="SLASH", severity=0.1, tick_inflicted=5)])


def _left_as_it_was(after):
    assert X.hp_stamina(after) == (X.HP_BEFORE, X.STAMINA_BEFORE), "refilled: hp/stamina moved to (or toward) max without a level rise"
    assert after.identity.evolution_level == 1


def _upd(**kw) -> EntityUpdate:
    return EntityUpdate(entity_id=1, **kw)


# ---- XP without a level, with each stats-dirty cause (rows 1, 5, 6 of the plan) ----

def test_kill_xp_via_identity_with_weapon_wear_does_not_refill():
    """Kill XP arrives as IdentityUpdate(evolution_points_delta) (conservation.py:216). PREDICTION main: refill to max (hp = max, stamina = max)."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(evolution_points_delta=10), equipment=WEAR)))


def test_quest_xp_via_reward_with_an_equipment_change_does_not_refill():
    """Quest XP arrives as RewardUpdate(xp_gain) (quests.py:258), zeroed by EvolutionSystem (evolution.py:76-79) but the identity update it writes carries the level. PREDICTION main: refill to max."""
    after = X.through_evolution_and_apply(X.body(), _upd(reward=RewardUpdate(xp_gain=10), equipment=WEAR))
    _left_as_it_was(after)
    assert after.identity.evolution_points == 10, "the XP itself is kept"


def test_xp_with_a_wound_keeps_the_wounds_hp():
    """Row 5. PREDICTION main: refill to max (the hit's result is overwritten)."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(evolution_points_delta=10), wound_update=WOUND)))


def test_xp_with_an_attribute_change_does_not_refill():
    """The scout's P4. PREDICTION main: refill to max."""
    after = X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(evolution_points_delta=10), attributes=AttributeUpdate(strength_delta=1)))
    assert X.hp_stamina(after) == (X.HP_BEFORE, X.STAMINA_BEFORE)


# ---- the other identity updates (rows 10), no level, each with ONE stats-dirty cause ----

def test_landed_skill_cooldown_direct_with_wear_does_not_refill():
    """PREDICTION main: refill to max (the executed S1 showed the stamina half)."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(cooldown_updates={"power_strike": 8}), equipment=WEAR)))


def test_role_change_direct_with_an_equipment_change_does_not_refill():
    """PREDICTION main: refill to max."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(role_set=1), equipment=WEAR)))


def test_recipe_learned_direct_with_a_wound_does_not_refill():
    """PREDICTION main: refill to max."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(recipes_learned=["iron_sword"]), wound_update=WOUND)))


def test_territory_maturity_direct_with_wear_does_not_refill():
    """The flag ENABLE_CREATURE_TERRITORY_LIFECYCLE is OFF in the gate worlds, so only this row carries the trigger. PREDICTION main: refill to max."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(territory_maturity_delta=0.5), equipment=WEAR)))


def test_wound_with_a_bare_identity_update_direct_keeps_the_wounds_hp():
    """A wound plus an identity update that is dirty by itself in no other way. PREDICTION main: refill to max."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=IdentityUpdate(role_set=1), wound_update=WOUND)))


# ---- controls: no stats-dirty cause, the refill block is not reached (green on main) ----

@pytest.mark.parametrize("identity", [IdentityUpdate(role_set=1), IdentityUpdate(recipes_learned=["iron_sword"]), IdentityUpdate(territory_maturity_delta=0.5), IdentityUpdate(evolution_points_delta=10)],
                         ids=["role", "recipe", "territory", "xp"])
def test_control_an_identity_update_with_no_stats_dirty_cause_never_refilled(identity):
    """PREDICTION main: no refill, stats_dirty is False (apply.py:652-665)."""
    _left_as_it_was(X.through_evolution_and_apply(X.body(), _upd(identity=identity)))


# ---- dirty-test identity fields without a rise (row 14): each hand-made, no producer on a no-rise path was found ----

@pytest.mark.parametrize("identity", [IdentityUpdate(learned_skills=["power_strike"]), IdentityUpdate(class_id_set="warrior"), IdentityUpdate(traits_add=["brave"]),
                                      IdentityUpdate(breakthroughs_add=["iron_will"])], ids=["learned_skills", "class_id_set", "traits_add", "breakthroughs_add"])
def test_direct_a_dirty_test_identity_field_at_an_equal_level_does_not_refill(identity):
    """Pins the dirty-test field, not a path that fires in a run (NOT counted in the ticket's triggers found on main). PREDICTION main: refill to max."""
    after = X.through_evolution_and_apply(X.body(), _upd(identity=identity))
    assert after.stamina.current == X.STAMINA_BEFORE
    assert after.combat.hp == min(X.HP_BEFORE, after.combat.max_hp)


# ---- level rows: a real level rise adds the rise of the maximum to health and refills stamina (divergence 2.323) ----

def _derived_body(*, points: int = 0, full: bool = False):
    """A body whose maximum health is the one its attributes and gear give (one pass through the apply's recompute), so a level's rise is the level's own."""
    b = ApplyPath._apply_entity_update(X.body(points=points), _upd(equipment=EquipmentUpdate()))
    return replace(b, combat=replace(b.combat, hp=b.combat.max_hp)) if full else b


def _levelled(levels: int = 1, full: bool = False):
    """(before, after) of a body whose XP carries it ``levels`` levels in one tick."""
    need = sum(LevelingService.get_xp_required(n) for n in range(1, levels + 1))
    before = _derived_body(points=need - 5, full=full)
    after = X.through_evolution_and_apply(before, _upd(identity=IdentityUpdate(evolution_points_delta=10), equipment=WEAR))
    assert after.identity.evolution_level == 1 + levels
    return before, after


def test_a_wounded_body_that_levels_gains_only_the_added_health():
    before, after = _levelled()
    rise = after.combat.max_hp - before.combat.max_hp
    assert rise > 0
    assert after.combat.hp == X.HP_BEFORE + rise
    assert after.stamina.current == after.stamina.max_stamina


def test_two_levels_in_one_tick_give_the_sum_of_both():
    before, one = _levelled()
    _, two = _levelled(levels=2)
    rise = two.combat.max_hp - before.combat.max_hp
    assert rise > one.combat.max_hp - before.combat.max_hp > 0
    assert two.combat.hp == X.HP_BEFORE + rise


def test_a_body_at_full_health_is_still_full_after_a_level():
    before, after = _levelled(full=True)
    assert after.combat.hp == after.combat.max_hp > before.combat.max_hp


def test_a_body_killed_in_the_tick_it_levels_stays_dead():
    need = LevelingService.get_xp_required(1)
    killed = CombatUpdate(damage_taken=X.HP_BEFORE, hp_delta=-X.HP_BEFORE, alive_set=False)
    after = X.through_evolution_and_apply(X.body(points=need - 5), _upd(identity=IdentityUpdate(evolution_points_delta=10), combat=killed))
    assert after.identity.evolution_level == 2
    assert (after.combat.hp, after.combat.alive) == (0, False)


def test_a_level_that_adds_no_maximum_health_leaves_health_unchanged():
    """The attributes this tick loses cancel the level's growth, so the recompute gives no rise."""
    before, plain = _levelled()
    grown = plain.attributes
    cancel = AttributeUpdate(vitality_delta=before.attributes.vitality - grown.vitality, endurance_delta=before.attributes.endurance - grown.endurance)
    need = LevelingService.get_xp_required(1)
    after = X.through_evolution_and_apply(_derived_body(points=need - 5), _upd(identity=IdentityUpdate(evolution_points_delta=10), attributes=cancel))
    assert after.identity.evolution_level == 2 and after.combat.max_hp == before.combat.max_hp
    assert after.combat.hp == X.HP_BEFORE


# ---- already full / the AP rule (rows 7, 12) ----

def test_an_already_full_body_is_unchanged_by_xp_with_wear():
    """Row 7 (max unchanged). Green on main and after."""
    full = X.body()
    # the first call below is SET-UP only (it refills on main); the row is the second call
    state_after = X.through_evolution_and_apply(full, _upd(identity=IdentityUpdate(evolution_points_delta=10), equipment=WEAR))
    # bring it to full by the apply's own max, then repeat: a full body stays full and a level stays 1
    topped = replace(state_after, combat=replace(state_after.combat, hp=state_after.combat.max_hp), stamina=replace(state_after.stamina, current=state_after.stamina.max_stamina))
    again = X.through_evolution_and_apply(topped, _upd(identity=IdentityUpdate(evolution_points_delta=10), equipment=WEAR))
    assert X.hp_stamina(again) == X.hp_stamina(topped) and again.identity.evolution_level == 1


def test_an_ap_spend_adds_its_own_hp_delta_and_never_refills_by_itself():
    """Row 12 (designer, Q5): hp after = hp before + the act's own hp_delta, clamped to the new max; ALLOCATE_AP vitality stages +10 per point. PREDICTION main: refill to max."""
    e = X.body(ap=3)
    after = X.through_evolution_and_apply(e, _upd(identity=IdentityUpdate(unspent_ap_delta=-1), attributes=AttributeUpdate(vitality_delta=1), combat=CombatUpdate(hp_delta=10)))
    assert after.combat.hp == min(after.combat.max_hp, X.HP_BEFORE + 10)
    assert after.stamina.current == X.STAMINA_BEFORE


def test_a_max_hp_that_rises_with_no_hp_delta_leaves_hp_where_it_is():
    """Row 12, second half. PREDICTION main: refill to max."""
    after = X.through_evolution_and_apply(X.body(ap=3), _upd(identity=IdentityUpdate(unspent_ap_delta=-1), attributes=AttributeUpdate(vitality_delta=1)))
    assert after.combat.hp == X.HP_BEFORE
