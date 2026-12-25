"""TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP.

ch02: every hit in a tick is judged against the health the body has left after the hits already resolved in that tick, in phase order; a body whose
health reaches 0 is dead in that tick, by the hit that took it there. The movement phase's opportunity attack on a mover is judged on the mover's tick-start
body WITH its merged update applied (`defender`), and a hostile the merged updates already left dead strikes nobody (LIVE: a mover killed earlier in the same
pass strikes nobody later in it). Real pipeline: `AuthoritativeApplyPipeline.refine` then `ApplyPath.apply_generation`.

Rows (hp numbers are the measured window of the repro on main 6d7b8f93c: the actions hit is 4, the opportunity group 8, so hp 9 to 12 died only together):
A: victim V flees (opportunity attacker G) and X hits it in the actions phase. E1 to E4, E1x: a hostile killed this tick does not strike or get paid.
"""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState
from src.core.update_models.body import TaskUpdate
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline import AuthoritativeApplyPipeline

V, X, G, Y = 1, 2, 3, 4
TARGET = (10.0, 20.0)


def body(eid, pos, faction, hp, moving=False, style=None, evolution_points=None, attack_range=1):
    b = (V2EntityBuilder(eid).kind("hero" if faction == Faction.HERO_GUILD else "goblin").location(*pos).identity(faction=faction)
         .combat(hp=hp, max_hp=100, alive=True, readiness=100.0, attack_range=attack_range, **({"action_style": style} if style is not None else {})).lifecycle(active=True))
    if evolution_points is not None:
        b = b.identity(evolution_points=evolution_points)
    if moving:
        b = b.navigation(target=TARGET, movement_mode=MovementMode.RETREAT).task(work_kind="ENTITY_MOVE", payload={"target_position": TARGET, "reason": "PANIC_RETREAT"})
    return b.build()


def attack(eid, target):
    return EntityUpdate(entity_id=eid, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": target}))


def mover(eid):
    return EntityUpdate(entity_id=eid, navigation=NavigationUpdate(target_set=TARGET, movement_mode_set=MovementMode.RETREAT),
                        task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": TARGET, "reason": "PANIC_RETREAT"}))


def generation(state, raw):
    refined = AuthoritativeApplyPipeline.refine(state, raw)
    return refined, ApplyPath.apply_generation(state, refined, next_tick=state.tick + 1, next_world_time=state.world_time + 1)


def kill_rewards(refined):
    """(recipient id, ...) of every KILL_REWARD intent still in the refined update (the xp is consumed later: the points on the bodies are the other evidence)."""
    return [eid for eid, upd in refined.entity_updates.items() for t in (upd.resource_transfers or ()) if str(t.transfer_kind).upper() == "KILL_REWARD"]


@pytest.fixture
def built_kill_rewards(monkeypatch):
    """Every KILL_REWARD ResourceTransferIntent BUILT during the test: one per death is the law (the repro counted them the same way)."""
    from src.core.update_models.resources import ResourceTransferIntent
    built = []
    original = ResourceTransferIntent.__init__

    def init(self, *a, **k):
        if str(k.get("transfer_kind")).upper() == "KILL_REWARD":
            built.append(k.get("source_id"))
        original(self, *a, **k)

    monkeypatch.setattr(ResourceTransferIntent, "__init__", init)
    return built


def row_a(hp, with_actions_hit=True):
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, hp, moving=True), G: body(G, (10.0, 10.0), Faction.MONSTER_HORDE, 100), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100)}
    raw = {V: mover(V)}
    if with_actions_hit:
        raw[X] = attack(X, V)
    return AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates=raw)


@pytest.mark.parametrize("hp", [9, 10, 11, 12])
def test_two_hits_only_lethal_together_end_the_body_as_a_defeat_in_the_same_generation(hp, built_kill_rewards):
    state, raw = row_a(hp)
    refined, after = generation(state, raw)
    v = after.entities[V]
    assert v.combat.hp <= 0 and not v.combat.alive, "hp 0 with alive True is the defect"
    assert v.lifecycle.death_record is not None and v.lifecycle.death_record.cause.value == "DEFEAT", "one death record, class DEFEAT (the opportunity group took the last hp)"
    assert not v.lifecycle.active
    assert len(after.corpses) == 1, "one corpse"
    # X (id 2) stands next to V too, so it is in the opportunity group as well as the actions hitter; the group's primary attacker is its first body (movement.py,
    # `combat_update.attacker_id`), i.e. X, and the one reward is paid to it (the death record's last_attacker_id is X). G, the other group member, is paid nothing.
    assert built_kill_rewards == [V], "exactly one kill reward, for the victim's death"
    assert after.entities[X].identity.evolution_points == 8 and after.entities[G].identity.evolution_points == 0   # kill_xp_bonus 8 (fight-XP shape values, owner #1045 7407486804)
    assert v.lifecycle.death_record.last_attacker_id == X
    reference_state, reference_raw = row_a(8)  # the hp 8 row: the group alone is lethal today; the mover's final position is the same step rule
    _, reference_after = generation(reference_state, reference_raw)
    assert v.navigation.position == reference_after.entities[V].navigation.position


def test_a_ranged_actions_hitter_outside_the_group_is_paid_nothing_and_the_group_primary_gets_the_one_reward(built_kill_rewards):
    """The owner's text: nothing for the actions hitter. R hits V from range 3 (not adjacent, so not in the opportunity group); G (adjacent) is the group's only body and its primary."""
    R = 5
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, 7, moving=True), G: body(G, (10.0, 10.0), Faction.MONSTER_HORDE, 100),  # R hits for 4, G alone for 4: hp 7 dies only together
            R: body(R, (10.0, 14.0), Faction.MONSTER_HORDE, 100, attack_range=5)}
    state = AuthoritativeState(tick=10, seed=42, entities=ents)
    refined, after = generation(state, StateUpdate(entity_updates={V: mover(V), R: attack(R, V)}))
    v = after.entities[V]
    assert not v.combat.alive and v.combat.hp <= 0 and v.lifecycle.death_record is not None and v.lifecycle.death_record.cause.value == "DEFEAT"
    assert built_kill_rewards == [V]
    assert after.entities[G].identity.evolution_points == 8 and after.entities[R].identity.evolution_points == 0   # kill_xp_bonus 8
    assert v.lifecycle.death_record.last_attacker_id == G


def test_the_boundaries_hp_8_is_a_defeat_and_hp_13_lives_at_1():
    for hp, alive, final_hp in ((8, False, 0), (13, True, 1)):
        refined, after = generation(*row_a(hp))
        v = after.entities[V]
        assert v.combat.alive is alive and v.combat.hp == final_hp, (hp, v.combat.alive, v.combat.hp)
        assert (v.lifecycle.death_record is not None) is (not alive)


def test_without_an_actions_hit_the_opportunity_group_alone_leaves_the_body_alive_as_before():
    refined, after = generation(*row_a(12, with_actions_hit=False))
    v = after.entities[V]
    assert v.combat.alive and v.combat.hp == 4 and v.lifecycle.death_record is None and not kill_rewards(refined)


@pytest.mark.parametrize("hp", range(1, 17))
def test_two_actions_phase_attackers_never_leave_a_body_at_zero_hp_alive(hp):
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, hp), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100), Y: body(Y, (9.0, 11.0), Faction.MONSTER_HORDE, 100)}
    _, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={X: attack(X, V), Y: attack(Y, V)}))
    v = after.entities[V]
    assert not (v.combat.hp <= 0 and v.combat.alive)


def test_a_lethal_actions_hit_still_takes_no_step():
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, 4, moving=True), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100)}
    refined, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={V: mover(V), X: attack(X, V)}))
    v = after.entities[V]
    assert not v.combat.alive and v.navigation.position == (10.0, 11.0)
    assert after.entities[X].identity.evolution_points == 8, "X's kill is paid once (8 points), by the actions pass"


def test_an_evasive_flight_draws_no_opportunity_attack():
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, 100, moving=True, style=2), G: body(G, (10.0, 10.0), Faction.MONSTER_HORDE, 100)}
    _, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={V: mover(V)}))
    assert after.entities[V].combat.hp == 100


# --- the dead striker (E1 to E4, E1x) ---------------------------------------------------------------------------------------------------------------

def e_state(mover_hp, with_x, h_hp, extra_hostile=False):
    ents = {1: body(1, (10.0, 11.0), Faction.HERO_GUILD, mover_hp, moving=True), 3: body(3, (10.0, 10.0), Faction.MONSTER_HORDE, h_hp)}
    if with_x:
        ents[2] = body(2, (9.0, 10.0), Faction.HERO_GUILD, 100)
    if extra_hostile:
        ents[6] = body(6, (9.0, 11.0), Faction.MONSTER_HORDE, 100)
    raw = {1: mover(1)}
    if with_x:
        raw[2] = attack(2, 3)
    return AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates=raw)


def test_E1_a_hostile_killed_this_tick_does_not_strike_the_mover():
    _, after = generation(*e_state(100, True, 1))
    assert 3 not in (after.entities[1].combat.last_hit_attackers or ())
    assert after.entities[1].combat.hp == 100


def test_E2_control_a_living_hostile_still_strikes_the_mover():
    _, after = generation(*e_state(100, False, 100))
    assert 3 in (after.entities[1].combat.last_hit_attackers or ()) and after.entities[1].combat.hp < 100


def test_E3_only_the_living_hostile_strikes_when_one_of_two_is_killed():
    _, after = generation(*e_state(100, True, 1, extra_hostile=True))
    hit_by = list(after.entities[1].combat.last_hit_attackers or ())
    assert 3 not in hit_by and 6 in hit_by


def test_E1x_a_dead_striker_is_paid_nothing_and_the_mover_lives():
    refined, after = generation(*e_state(4, True, 1))
    assert after.entities[1].combat.alive and after.entities[1].combat.hp == 4
    assert 3 not in kill_rewards(refined), "no KILL_REWARD with the dead hostile as the killer"
    assert after.entities[2].identity.evolution_points == 8, "only X's own kill of the hostile pays"   # kill_xp_bonus 8
    assert after.entities[3].identity.evolution_points == 0, "the dead striker's points do not move"


def e4_state(m1_hp, m2_moves=True):
    ents = {1: body(1, (10.0, 11.0), Faction.MONSTER_HORDE, m1_hp, moving=True), 2: body(2, (9.0, 11.0), Faction.HERO_GUILD, 100, moving=m2_moves), 3: body(3, (10.0, 10.0), Faction.HERO_GUILD, 100)}
    raw = {1: mover(1)}
    if m2_moves:
        raw[2] = mover(2)
    return AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates=raw)


def test_E4_a_mover_defeated_earlier_in_the_same_pass_does_not_strike_a_later_mover():
    _, after = generation(*e4_state(1))
    assert not after.entities[1].combat.alive, "M1 is defeated by its own step"
    assert after.entities[2].combat.hp == 100 and 1 not in (after.entities[2].combat.last_hit_attackers or ())


def test_E4c_control_a_surviving_mover_still_strikes_a_later_mover():
    _, after = generation(*e4_state(100))
    assert after.entities[1].combat.alive and 1 in (after.entities[2].combat.last_hit_attackers or ()) and after.entities[2].combat.hp < 100


def test_E4n_control_a_defeated_mover_with_no_later_mover_touches_nobody():
    _, after = generation(*e4_state(1, m2_moves=False))
    assert after.entities[2].combat.hp == 100


# --- mutants: each must FAIL the tests named, proving they bite ---------------------------------------------------------------------------------

def test_mutant_the_tick_start_defender_brings_the_defect_back(monkeypatch, built_kill_rewards):
    """Hand the tick-start entity again (`defender` None): row A at hp 12 is no longer a defeat. The apply step still ends the body (its losses take its health),
    but the hit that killed it did not know, so the death has no record and the killer no reward."""
    from src.engine.movement import MovementSystem, SlidingTick
    real = MovementSystem.resolve_move
    monkeypatch.setattr(MovementSystem, "resolve_move", staticmethod(lambda state, entity, target, mode=None, sliding=None: real(state, entity, target, mode=mode, sliding=SlidingTick(None, sliding.dead if sliding else frozenset()))))
    _, after = generation(*row_a(12))
    v = after.entities[V]
    assert not v.combat.alive and v.lifecycle.death_record is None and built_kill_rewards == [], "the mutant must reproduce a kill nobody recorded or was paid for"


def test_mutant_a_frozen_dead_set_fails_only_the_same_pass_row(monkeypatch):
    """Never add to `dead_this_tick` inside the pass (a set built once): E4 shows the dead mover striking again, E1 still holds."""
    from src.engine.movement import MovementSystem
    real = MovementSystem.resolve_move
    seen = {}

    def frozen(state, entity, target, mode=None, sliding=None):
        seen.setdefault("first", sliding)
        return real(state, entity, target, mode=mode, sliding=seen["first"] if sliding is None else type(sliding)(sliding.defender, seen["first"].dead))

    monkeypatch.setattr(MovementSystem, "resolve_move", staticmethod(frozen))
    _, after = generation(*e4_state(1))
    assert 1 in (after.entities[2].combat.last_hit_attackers or ()), "the frozen set lets the dead M1 strike M2 (E4 red)"
    seen.clear()
    _, after_e1 = generation(*e_state(100, True, 1))
    assert 3 not in (after_e1.entities[1].combat.last_hit_attackers or ()), "E1 (dead before the pass) is unaffected by the mutant"
