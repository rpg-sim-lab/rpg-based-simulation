"""A dead body takes no passive heal, no passive drain and is never rewritten alive (TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN).

The passive branch of ``apply.py`` ran for an inactive body on the lifecycle cadence, ``natural_healing.hp_gain`` refuses only hp <= 0 or full, and the write was
``alive=(new_hp > 0)``: a body killed at hp 1 healed to 2 about every 96 generations and read ``combat.alive`` True again with its death record still set.
Each dead-body case has a living control that the same setup heals, so the test could fail (a pass-through wrap of ``apply.hp_gain`` counts the heal
opportunities, so the rows are not vacuous). The (b) rows go DIRECT into ``ApplyPath.apply_generation`` (reachability through refine is not shown: two tries
did not exercise it; the direct-apply row is the evidence)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.dirty import DirtySet
from src.core.death_cause import DeathCause, DeathRecord
from src.core.state import AuthoritativeState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine import apply as apply_mod
from src.engine.apply import ApplyPath
from src.engine.starvation import STARVING_LINE
from src.observability.hard_law_monitor import HardLawMonitor

DEAD_BODY_LAW = "LAW-DEAD-BODY-READS-ALIVE"


def _body(eid: int = 1, hp: int = 1, max_hp: int = 100, alive: bool = True, hunger: float = 0.0, active: bool = True):
    return (V2EntityBuilder(eid).kind("hero").location(10.0, 11.0)
            .combat(hp=hp, max_hp=max_hp, alive=alive, readiness=100.0).biological(hunger=hunger).lifecycle(active=active).build())


def _dead(eid: int = 1, hp: int = 1, max_hp: int = 100, hunger: float = 0.0, cause: DeathCause = DeathCause.COMBAT):
    """The state a lethal hit leaves when the body is left at hp 1: dead, inactive, a death record set."""
    b = _body(eid, hp=hp, max_hp=max_hp, alive=False, hunger=hunger, active=False)
    life = replace(b.lifecycle, death_reason=cause.value, death_record=DeathRecord(cause=cause, tick=9, last_attacker_id=2))
    return replace(b, lifecycle=life)


def _state(*entities, tick: int = 10) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in entities})


def _run(state: AuthoritativeState, generations: int, first=None):
    for g in range(generations):
        raw = first if (first is not None and g == 0) else StateUpdate()
        state = ApplyPath.apply_generation(state, raw, next_tick=state.tick + 1, next_world_time=state.world_time + 1)
    return state


@pytest.fixture
def heals(monkeypatch):
    """Heal opportunities that returned a gain, by entity id (a pass-through wrap of apply.hp_gain)."""
    seen: list[int] = []
    original = apply_mod.hp_gain

    def wrapped(combat, bio, resting, life_ordinal, entity_id):
        gain = original(combat, bio, resting, life_ordinal, entity_id)
        if gain:
            seen.append(entity_id)
        return gain

    monkeypatch.setattr(apply_mod, "hp_gain", wrapped)
    return seen


# 96 life-due ordinals is one awake heal period at max_hp 100 (9600 / 100); 10 at max_hp 1000; run two periods and more.
@pytest.mark.parametrize("max_hp, generations", [(100, 300), (1000, 30)])
def test_a_dead_body_at_hp_1_is_never_healed_back_alive(max_hp, generations, heals):
    state = _run(_state(_dead(1, 1, max_hp), _body(2, hp=1, max_hp=max_hp)), generations)
    dead, living = state.entities[1], state.entities[2]
    assert heals.count(2) > 0, "the living control had no heal opportunity: the row is vacuous"
    assert 1 not in heals
    assert dead.combat.alive is False and dead.combat.hp == 1
    assert dead.lifecycle.death_record is not None and dead.lifecycle.active is False
    assert living.combat.hp > 1 and living.combat.alive is True


def test_a_living_hurt_body_heals_on_the_same_ticks_as_before(heals):
    state = _run(_state(_body(2, hp=1)), 300)
    assert heals.count(2) >= 3
    assert state.entities[2].combat.hp == 1 + heals.count(2)


def test_a_dead_body_takes_no_starving_drain_and_gets_no_second_record():
    start = _dead(1, hp=50, hunger=100.0)
    record = start.lifecycle.death_record
    state = _run(_state(start), 400)
    dead = state.entities[1]
    assert dead.combat.hp == 50 and dead.combat.alive is False
    assert dead.lifecycle.death_record == record
    assert dead.lifecycle.passive_death_cause == start.lifecycle.passive_death_cause


def test_a_starving_living_body_still_dies_exactly_once_with_the_passive_cause():
    start = _body(1, hp=2, hunger=100.0)
    assert start.biological.hunger >= STARVING_LINE
    state = start_state = _state(start)
    causes = set()
    for _ in range(600):
        state = _run(state, 1)
        causes.add((state.entities[1].lifecycle.passive_death_cause, state.entities[1].lifecycle.passive_death_cause_tick))
    body = state.entities[1]
    assert body.combat.hp == 0 and body.combat.alive is False
    assert body.lifecycle.passive_death_cause is not None
    stamped = {c for c in causes if c[0] is not None}
    assert len(stamped) == 1, f"the passive cause was written more than once: {stamped}"
    assert start_state is not state


def test_a_body_built_inactive_still_activates_on_a_life_due_tick():
    """The 2.59 construction-time reactivation (initial_active=False) is unchanged: alive, hp > 0, no record."""
    b = _body(1, hp=10, alive=True, active=False)
    state = _run(_state(b), 3)
    assert state.entities[1].lifecycle.active is True and state.entities[1].combat.alive is True


# (b) the patch: a bare positive hp_delta on a dead body at hp 1 (DIRECT into apply_generation)
def _hp_update(eid: int, **kw):
    return StateUpdate(entity_updates={eid: EntityUpdate(entity_id=eid, combat=CombatUpdate(hp_delta=1, **kw))})


def test_a_bare_hp_delta_does_not_read_a_dead_body_alive():
    state = _run(_state(_dead(1, 1)), 1, first=_hp_update(1))
    dead = state.entities[1]
    assert dead.combat.alive is False and dead.lifecycle.death_record is not None


def test_a_bare_hp_delta_on_a_living_body_leaves_it_alive():
    state = _run(_state(_body(1, hp=1)), 1, first=_hp_update(1))
    assert state.entities[1].combat.hp == 2 and state.entities[1].combat.alive is True


@pytest.mark.parametrize("claim", [False, True])
def test_no_alive_claim_brings_a_dead_body_back(claim):
    """`alive_set` says what one writer's own loss left. A later resurrection feature needs its own declared path and must not use this flag."""
    assert _run(_state(_dead(1, 1)), 1, first=_hp_update(1, alive_set=claim)).entities[1].combat.alive is False


def test_a_bare_hp_delta_that_zeroes_a_living_body_still_kills_it():
    state = _run(_state(_body(1, hp=1)), 1, first=StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(hp_delta=-1))}))
    assert state.entities[1].combat.hp == 0 and state.entities[1].combat.alive is False


# the law: a body with a death record reading combat.alive True, seen even when the body is inactive
def _dirty(*ids: int) -> DirtySet:
    return DirtySet(combat_entities=set(ids))


def _law(state, *ids):
    return [v for v in HardLawMonitor.check_entities(state, _dirty(*ids)) if v.law_id == DEAD_BODY_LAW]


def test_the_law_fires_on_an_inactive_body_with_a_record_that_reads_alive():
    bad = _dead(1, 2)
    bad = replace(bad, combat=replace(bad.combat, alive=True))  # the state main reaches at the first heal
    assert bad.lifecycle.active is False
    found = _law(_state(bad), 1)
    assert [v.entity_id for v in found] == [1]


def test_the_law_is_silent_on_a_dead_body_a_living_body_and_an_undirty_body():
    dead, living = _dead(1, 1), _body(2, hp=5)
    state = _state(dead, living)
    assert _law(state, 1, 2) == []
    bad = replace(dead, combat=replace(dead.combat, alive=True))
    assert _law(_state(bad), 2) == []  # not dirty: scoped like the other checks


def test_the_law_is_silent_after_the_fix_over_a_long_run(heals):
    state = _run(_state(_dead(1, 1), _body(2, hp=1)), 300)
    assert heals.count(2) > 0
    assert _law(state, 1, 2) == []


# The guard reads the state's stored alive (the prior state): the passive branch runs before the update's combat part is merged on top of it
# (apply.py _compute_entity_changes: passive changes first, then _apply_entity_update_to_dict). So a dead body's same-tick explicit combat update
# lands alone, with no passive heal beside it.
def _heal_due_generation(entity_id: int, max_hp: int) -> int:
    from src.core.state import BiologicalComponent, CombatComponent
    from src.engine.natural_healing import hp_gain
    for g in range(1, 5000):
        if hp_gain(CombatComponent(hp=1, max_hp=max_hp), BiologicalComponent(), False, (10 + g - 1), entity_id):
            return g
    raise AssertionError("no heal-due tick found")


def test_a_same_tick_combat_update_on_a_dead_body_lands_alone_with_no_passive_heal_beside_it():
    g = _heal_due_generation(1, 100)
    state = _run(_state(_dead(1, 1)), g - 1)
    assert state.entities[1].combat.hp == 1
    state = _run(state, 1, first=StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(hp_delta=3))}))
    dead = state.entities[1]
    assert dead.combat.hp == 4 and dead.combat.alive is False  # +3 from the update only; main also added the passive +1 and read it alive


def test_the_same_tick_control_a_living_body_gets_the_passive_heal_and_the_update():
    g = _heal_due_generation(2, 100)
    state = _run(_state(_body(2, hp=1)), g - 1)
    state = _run(state, 1, first=StateUpdate(entity_updates={2: EntityUpdate(entity_id=2, combat=CombatUpdate(hp_delta=3))}))
    assert state.entities[2].combat.hp == 5 and state.entities[2].combat.alive is True


# OLD_AGE is excluded from the law: resolve_lifecycle deactivates an old-age body and records its death but never writes combat.alive, so a record with alive True
# is the ORDINARY old-age state (a separate post-M1 finding, TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE); every other cause with alive True is flagged.
def test_an_old_age_death_through_the_pipeline_is_not_flagged():
    from src.systems.lifecycle import LifecycleSystem

    b = _body(1, hp=50)
    b = replace(b, lifecycle=replace(b.lifecycle, age_ticks=b.lifecycle.max_age_ticks))
    state = _state(b)
    refined = LifecycleSystem.resolve_lifecycle(state, StateUpdate())
    after = ApplyPath.apply_generation(state, refined, state.tick + 1, state.tick + 1)
    body = after.entities[1]
    assert body.lifecycle.death_record is not None and body.lifecycle.death_record.cause == DeathCause.OLD_AGE
    assert body.combat.alive is True and body.lifecycle.active is False   # the ordinary old-age state this law must not call a violation
    assert _law(after, 1) == []


@pytest.mark.parametrize("cause", [DeathCause.COMBAT, DeathCause.DEFEAT, DeathCause.HAZARD, DeathCause.STARVATION, DeathCause.SLEEP_DEPRIVATION])
def test_every_other_cause_with_a_record_and_alive_true_is_flagged(cause):
    bad = _dead(1, 2, cause=cause)
    bad = replace(bad, combat=replace(bad.combat, alive=True))
    assert [v.entity_id for v in _law(_state(bad), 1)] == [1]


def test_an_old_age_record_reading_alive_is_the_only_cause_the_law_skips():
    skipped = [c for c in DeathCause if not _law(_state(replace(_dead(1, 2, cause=c), combat=replace(_dead(1, 2, cause=c).combat, alive=True))), 1)]
    assert skipped == [DeathCause.OLD_AGE]


# The passive health step is one helper (apply._passive_health_step): for a living body its calls are those of the inline code it was lifted from.
def test_the_helper_calls_hp_gain_once_for_a_living_body_never_for_a_dead_one_and_not_when_it_drains(monkeypatch):
    calls: list[int] = []
    original = apply_mod.hp_gain

    def counting(combat, bio, resting, life_ordinal, entity_id):
        calls.append(entity_id)
        return original(combat, bio, resting, life_ordinal, entity_id)

    monkeypatch.setattr(apply_mod, "hp_gain", counting)
    living, dead, starving = _body(2, hp=50), _dead(1, 50), _body(3, hp=50, hunger=100.0)
    outs = {b.id: apply_mod._passive_health_step(b, b.combat, b.biological, 10, 1) for b in (living, dead, starving)}
    assert all(isinstance(o, tuple) and len(o) == 2 for o in outs.values())
    assert calls.count(2) == 1, "one hp_gain call for a living body"
    assert 1 not in calls, "no hp_gain call for a dead body"
    assert outs[1] == (50, 0), "a dead body keeps its hp and takes no drain"
    new_hp, drain = outs[3]
    assert new_hp == max(0, 50 - drain) or drain == 0   # the drain schedule is staggered: a drain tick calls no hp_gain, a quiet one calls it once (hp_gain itself refuses at the starving line)
    assert (3 in calls) == (drain == 0)
