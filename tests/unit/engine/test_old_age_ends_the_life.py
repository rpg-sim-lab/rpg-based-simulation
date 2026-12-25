"""Old age ends the life through the lifecycle and the apply step's one health rule, and adds no hit of its own (ch02 "Death")."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.engine.apply as apply_mod
from src.core.death_cause import DeathCause
from src.core.enums import PassiveDeathCause
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.systems.lifecycle import LifecycleSystem
from tests.unit.engine.test_dead_body_takes_no_passive_heal import _body, _state

pytestmark = pytest.mark.domain("combat")


def _old(body):
    return replace(body, lifecycle=replace(body.lifecycle, age_ticks=body.lifecycle.max_age_ticks))


def _die(body, combat=None):
    state = _state(body)
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=combat)} if combat else {})
    refined = LifecycleSystem.resolve_lifecycle(state, update)
    return refined.entity_updates[1].combat, ApplyPath.apply_generation(state, refined, state.tick + 1, state.tick + 1).entities[1]


def test_old_age_writes_no_hit():
    written, body = _die(_old(_body(1, hp=50)))
    assert (written.alive_set, written.damage_taken, written.hp_delta, written.attacker_id, written.outcome_kind) == (False, 0, 0, None, "SURVIVE")
    assert (body.combat.alive, body.combat.hp, body.combat.last_attacker_id) == (False, 0, None)


def test_a_blow_on_the_death_tick_keeps_its_own_damage_and_the_death_stays_old_age():
    blow = CombatUpdate(damage_taken=5, hp_delta=-5, attacker_id=7)
    written, body = _die(_old(_body(1, hp=50)), blow)
    assert (written.damage_taken, written.hp_delta, written.attacker_id, written.alive_set) == (5, -5, 7, False)
    assert body.lifecycle.death_record.cause == DeathCause.OLD_AGE
    assert (body.combat.alive, body.combat.hp) == (False, 0)


@pytest.fixture
def drain_due(monkeypatch):
    """The starving drain takes its point on the tested tick (it is otherwise due once a period)."""
    monkeypatch.setattr(apply_mod, "hp_loss", lambda hunger, *_: 1 if hunger >= 100.0 else 0)


def test_a_starving_old_body_is_not_given_a_second_passive_cause(drain_due):
    b = _body(1, hp=1)
    _, body = _die(_old(replace(b, biological=replace(b.biological, hunger=100.0))))
    assert body.lifecycle.death_record.cause == DeathCause.OLD_AGE
    assert body.lifecycle.passive_death_cause is None


def test_a_killing_blow_on_the_death_tick_keeps_the_cause():
    blow = CombatUpdate(damage_taken=50, hp_delta=-50, attacker_id=7, alive_set=False, outcome_kind="KILL")
    written, body = _die(_old(_body(1, hp=50)), blow)
    assert written.outcome_kind == "KILL" and written.damage_taken == 50
    assert body.lifecycle.death_record.cause == DeathCause.COMBAT


def test_a_starving_body_that_is_not_old_still_dies_of_hunger(drain_due):
    b = _body(1, hp=1)
    state = _state(replace(b, biological=replace(b.biological, hunger=100.0)))
    after = ApplyPath.apply_generation(state, StateUpdate(), state.tick + 1, state.tick + 1).entities[1]
    assert after.combat.hp == 0 and after.lifecycle.passive_death_cause == PassiveDeathCause.STARVATION
