import pytest
from dataclasses import replace
from src.core.approach_memory import ApproachMemory
from src.core.state import AuthoritativeState, TaskComponent, RegionState
from src.engine.tactical import TacticalDecisionSystem
from src.core.builder import V2EntityBuilder
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME

def create_mock_entity(eid, faction, hp=100, pos=(10.0, 10.0)):
    return V2EntityBuilder(eid).kind("hero").identity(faction=faction).combat(hp=hp).location(*pos).combat(readiness=100.0).build()

def _chasing(no_gain):
    """The task of a body that has closed on body 2 from (10, 10) without a new nearest distance for ``no_gain`` decisions; 1 tile is the nearest it ever was."""
    return TaskComponent("ENTITY_MOVE", {"target_id": 2}, ApproachMemory(2, 4, (10.0, 14.0), (10.0, 10.0), nearest=1, no_gain=no_gain))


def test_stalemate_break():
    attacker = create_mock_entity(1, 1)
    target = create_mock_entity(2, 2, pos=(10, 14))  # a chase, not a melee pair
    
    # Pre-set the count at the limit: one more decision without a new nearest distance passes it
    attacker = choosing(replace(attacker, task=_chasing(no_gain=10)), 2)

    region = RegionState(id="field", name="Field", bounds=(5, 5, 30, 30))
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 2: target}, regions={"field": region})

    # Should break stalemate by wandering to a nearby point inside the entity's own region
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.payload_set["reason"] == "STALEMATE_BREAK"
    wander_to = update.task.payload_set["target_position"]
    assert update.navigation.target_set == wander_to
    assert 5 <= wander_to[0] <= 30 and 5 <= wander_to[1] <= 30
    assert wander_to != (0.0, 0.0)

def test_the_count_of_a_pursuit_goes_on():
    attacker = create_mock_entity(1, 1)
    target = create_mock_entity(2, 2, pos=(10, 14))  # pursuit still counts toward a stalemate

    attacker = choosing(replace(attacker, task=_chasing(no_gain=5)), 2)

    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 2: target})

    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.approach_set.no_gain == 6


def _melee_pair(stale, readiness=100.0):
    attacker = create_mock_entity(1, 1)
    attacker = replace(attacker, combat=replace(attacker.combat, readiness=readiness), task=_chasing(no_gain=stale))
    attacker = choosing(attacker, 2)
    target = create_mock_entity(2, 2, pos=(10, 11))
    region = RegionState(id="field", name="Field", bounds=(5, 5, 30, 30))
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 2: target}, regions={"field": region})
    return state, attacker


def test_adjacent_pair_never_trips_stalemate_break_and_a_swing_resets_the_counter():
    """CONFLICT-04: trading blows is an outcome (tactical contract section 5), not a stalemate."""
    state, attacker = _melee_pair(stale=11)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.payload_set["action"] == "ATTACK"
    assert update.task.approach_set is None  # the blow ends the count with the chase


def test_adjacent_fighter_between_blows_holds_a_queued_swing_instead_of_stepping():
    """CONFLICT-04: readiness under 100 beside an engaged hostile holds (no PURSUE step, so no opportunity attack)."""
    state, attacker = _melee_pair(stale=7, readiness=40.0)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.work_kind_set == "ENTITY_ACT"
    assert update.task.payload_set["action"] == "ATTACK"
    assert update.task.payload_set["reason"] == "HOLD_BETWEEN_BLOWS"
    assert update.task.approach_set is None  # the blow ends the count with the chase
    assert update.navigation is None or update.navigation.target_set is None


def test_non_adjacent_target_still_pursues_when_not_ready():
    state, attacker = _melee_pair(stale=0, readiness=40.0)
    far = create_mock_entity(2, 2, pos=(10, 14))
    state = replace(state, entities={1: attacker, 2: far})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.work_kind_set == "ENTITY_MOVE"
