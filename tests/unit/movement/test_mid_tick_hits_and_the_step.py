"""Hits of one tick and the mover's step (Bible ch02, A Kill Is Final Within The Tick): a body the actions pass left dead takes no step, two hits never
leave it at zero hp alive, and a step beside an enemy adds no hit of its own. The helpers here are shared with the mid-tick heal tests."""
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
from src.engine.pipeline_phases.actions import blows_by_readiness
from tests.helpers.swing import one_tick_swings

V, X, G, Y = 1, 2, 3, 4
TARGET = (10.0, 20.0)


@pytest.fixture(autouse=True)
def _short_swings():
    """These ask what a hit of this tick does to the step, not when a swing lands."""
    with one_tick_swings():
        yield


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


def test_a_mover_hit_this_tick_takes_only_that_hit_and_steps_away():
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, 12, moving=True), G: body(G, (10.0, 10.0), Faction.MONSTER_HORDE, 100), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100)}
    _, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={V: mover(V), X: attack(X, V)}))
    v = after.entities[V]
    assert v.combat.alive and v.navigation.position != (10.0, 11.0)
    assert tuple(v.combat.last_hit_attackers) == (X,), "the body beside it that did not attack struck nothing"


@pytest.mark.parametrize("hp", range(1, 17))
def test_two_actions_phase_attackers_never_leave_a_body_at_zero_hp_alive(hp):
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, hp), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100), Y: body(Y, (9.0, 11.0), Faction.MONSTER_HORDE, 100)}
    _, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={X: attack(X, V), Y: attack(Y, V)}))
    v = after.entities[V]
    assert not (v.combat.hp <= 0 and v.combat.alive)


def _struck_by(hp, *attackers):
    """The victim at (10, 11) with ``hp``, struck in one tick by the hostiles of ``attackers`` standing east (X) and south (Y) of it."""
    at = {X: (11.0, 11.0), Y: (10.0, 12.0)}
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, hp), **{a: body(a, at[a], Faction.MONSTER_HORDE, 100) for a in attackers}}
    return generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={a: attack(a, V) for a in attackers}))[1]


def test_two_hits_only_lethal_together_give_one_death_one_corpse_and_one_reward():
    hp = 6
    for alone in (X, Y):
        assert _struck_by(hp, alone).entities[V].combat.alive, "setup: each blow alone is survivable"
    after = _struck_by(hp, X, Y)
    v = after.entities[V]
    assert not v.combat.alive and not v.lifecycle.active
    assert len(after.corpses) == 1
    # both bars are full, so the seeded draw says who strikes second and takes the last health
    bars = {a: body(a, (11.0, 11.0), Faction.MONSTER_HORDE, 100) for a in (X, Y)}
    last = blows_by_readiness([(a, attack(a, V)) for a in (X, Y)], bars, 100.0, 10, 42)[-1][0]
    assert v.lifecycle.death_record is not None and v.lifecycle.death_record.last_attacker_id == last
    assert (after.entities[X].identity.evolution_points, after.entities[Y].identity.evolution_points) == ((8, 0) if last == X else (0, 8))


def test_a_lethal_actions_hit_still_takes_no_step():
    ents = {V: body(V, (10.0, 11.0), Faction.HERO_GUILD, 4, moving=True), X: body(X, (11.0, 11.0), Faction.MONSTER_HORDE, 100)}
    _, after = generation(AuthoritativeState(tick=10, seed=42, entities=ents), StateUpdate(entity_updates={V: mover(V), X: attack(X, V)}))
    v = after.entities[V]
    assert not v.combat.alive and v.navigation.position == (10.0, 11.0)
    assert after.entities[X].identity.evolution_points == 8, "X's kill is paid once (8 points), by the actions pass"
