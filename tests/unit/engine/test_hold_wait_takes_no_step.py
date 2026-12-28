"""A typed wait takes no step on its own tick and none in the gap before the next decision (TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP, P1-b and P2).

The movement phase reads the tick-START entity, so a wait decided this tick used to walk the target stored before it (an opportunity attack
per step). The wait (HOLD_CHOKEPOINT) now clears the stored target in the same update that sets HOLD, and
``MovementCandidateSelector.movement_target`` returns no target for a pending update that clears the target and sets none. P1-b depends on P2:
the first test pins both halves.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.candidate_selector import MovementCandidateSelector as MCS
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_hold import held_swing_update
from tests.helpers.judgement import clock

GOAL = (40.0, 40.0)


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _fighter(eid, pos, faction):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (V2EntityBuilder(eid).kind("hero" if role == EntityRole.HERO else "monster").location(*pos)
            .identity(role=role, faction=faction).combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True)
            .lifecycle(active=True).build())


def _walker():
    e = _fighter(1, (10.0, 10.0), Faction.HERO_GUILD)
    return replace(e, navigation=replace(e.navigation, target=GOAL, movement_mode=MovementMode.WANDER), task=TaskComponent(work_kind="ENTITY_ACT", payload={}))


def _hostile():
    return replace(_fighter(2, (10.0, 11.0), Faction.MONSTER_HORDE), task=TaskComponent(work_kind="ENTITY_ACT", payload={}))


def _state(w, h):
    return AuthoritativeState(tick=5, seed=1, entities={1: w, 2: h}, regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})


def _chokepoint_decision():
    """The holder with a stored target at the chokepoint, a chosen fight out of its reach, and the decision the tactical pass emits for it."""
    from tests.unit.combat.test_chokepoint_hold import F, H, _staged, _with_a_chosen_fight, assert_the_target_is_hostile_and_a_target

    state = _with_a_chosen_fight(_staged())
    assert_the_target_is_hostile_and_a_target(state)
    holder = replace(state.entities[F], navigation=replace(state.entities[F].navigation, target=GOAL))
    object.__setattr__(state, "entities", {**state.entities, F: holder})
    return state, holder, state.entities[H], TacticalDecisionSystem.evaluate_entity_intent(state, holder, [state.entities[H]], 0.0)


def _as_the_actions_phase_leaves_it(update):
    """The real order: action_routing runs before movement_routing and empties a successful HOLD's payload (pipeline_phases/actions.py)."""
    return replace(update, task=replace(update.task, payload_set={}))


def test_p1b_depends_on_p2_a_wait_without_target_clear_still_walks_and_with_it_does_not():
    _, holder, hostile, update = _chokepoint_decision()
    update = _as_the_actions_phase_leaves_it(update)
    assert update.navigation.movement_mode_set == MovementMode.HOLD and update.navigation.target_clear is True  # P2
    ents = {holder.id: holder, hostile.id: hostile}
    assert MCS.movement_target(holder, update, ents, context=clock()) is None  # P1-b: the update clears the stored target, nothing is left to walk
    without = replace(update, navigation=replace(update.navigation, target_clear=False))
    assert MCS.movement_target(holder, without, ents, context=clock()) == GOAL  # P1-b alone does nothing: the walk happens (the entry-tick step)


def test_the_chokepoint_hold_clears_the_stored_target_too():
    _, _, _, update = _chokepoint_decision()
    assert update.task.payload_set["reason"] == "HOLD_CHOKEPOINT"
    assert update.navigation.movement_mode_set == MovementMode.HOLD and update.navigation.target_clear is True


def test_in_the_gap_after_the_wait_the_cleared_target_offers_no_move():
    after = replace(_walker(), navigation=replace(_walker().navigation, target=None, movement_mode=MovementMode.HOLD))  # the wait applied
    assert MCS.movement_target(after, None, {1: after, 2: _hostile()}, context=clock()) is None


def test_a_decided_move_with_a_target_this_tick_still_moves_from_hold():
    w = replace(_walker(), navigation=replace(_walker().navigation, movement_mode=MovementMode.HOLD))
    decided = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=GOAL, movement_mode_set=MovementMode.WANDER),
                           task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": GOAL, "reason": "KEEP_WALKING"}))
    assert MCS.movement_target(w, decided, {1: w, 2: _hostile()}, context=clock()) == GOAL


def test_an_attack_emission_takes_no_stored_step_on_its_own_tick():
    """The extra side effect of P1-b: an ATTACK / SKILL decision carries target_clear, so its tick no longer walks a stored target."""
    w = replace(_walker(), combat=replace(_walker().combat, readiness=50.0))
    h = replace(_hostile(), navigation=replace(_hostile().navigation, position=(10.0, 11.0)))
    held = held_swing_update(_state(w, h), w, h, None, {})
    assert held is not None and held.navigation.target_clear is True
    assert MCS.movement_target(w, held, {1: w, 2: h}, context=clock()) is None


def test_an_update_that_sets_a_target_and_clears_is_not_treated_as_a_clear():
    w = _walker()
    both = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=(1.0, 1.0), target_clear=True))
    assert MCS.movement_target(w, both, {1: w, 2: _hostile()}, context=clock()) == (1.0, 1.0)


def test_a_hold_action_success_does_not_reset_the_mode_in_the_actions_phase():
    """The wait's task ends in its own tick; its HOLD stays until the next walk decision (it is not reset by the task end)."""
    from src.core.updates import StateUpdate
    from src.engine.pipeline_phases.actions import ActionRoutingPhase

    state, holder, _, decision = _chokepoint_decision()
    refined = ActionRoutingPhase.route(state, StateUpdate(entity_updates={holder.id: decision}))
    held = refined.entity_updates[holder.id]
    assert held.task.payload_set == {}  # the task ended in its own tick
    assert held.navigation.movement_mode_set == MovementMode.HOLD and held.navigation.target_clear is True
