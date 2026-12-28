"""What becomes of a held action when the scene under it changes (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA): a held STRIKE
whose target lodges or dies, and a decided walk whose objective changes on the way."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.candidate_selector import CARRY_ON_DECIDED, MovementCandidateSelector
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_danger
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.clock import DAY_WORLD_TIME
from tests.unit.engine.decision.helpers import DAY, FOE, ME, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)

OLD_GOAL, NEW_GOAL = (10.0, 20.0), (10.0, 2.0)
TICK = 300


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    monkeypatch.setattr("src.engine.decision.danger_reading.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.power_judgement.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.decision.decide.power_settings", lambda: RULES)


def _alone(body):
    """``body`` with no project, group or pressing need of the compiled world's, so that only the staged scene moves it."""
    return replace(body, identity=replace(body.identity, group_id=None), biological=replace(body.biological, hunger=0.0, sleep_debt=0.0),
                   strategic=replace(body.strategic, projects={}, current_project_id="", current_objective_id=""))


def _striking(world, templates, monkeypatch):
    """A stronger, cornered body struck by an adjacent foe, holding its swing at it."""
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: None)
    me = _alone(struck(fighter(templates, ME, 10, band=2), FOE))
    held = HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (FOE,)), DAY - 1)
    me = replace(me, task=replace(me.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": FOE}, held_intent=held))
    return me, _alone(fighter(templates, FOE, 11))


def test_the_staged_body_goes_on_striking_a_living_target(world, templates, monkeypatch):
    """The control for the row below: without it the dropped swing could be a swing that was never offered."""
    me, foe = _striking(world, templates, monkeypatch)
    update = TacticalDecisionSystem.evaluate_entity_intent(scene(world, me, foe), me)
    assert update.task.payload_set["action"] in ("ATTACK", "SKILL") and update.task.payload_set["target_id"] == FOE
    assert not update.task.held_intent_clear


@pytest.mark.parametrize("gone", ["lodged", "dead"])
def test_a_held_strike_is_dropped_when_its_target_lodges_or_dies(world, templates, monkeypatch, gone):
    me, foe = _striking(world, templates, monkeypatch)
    if gone == "lodged":
        foe = replace(foe, navigation=replace(foe.navigation, lodged_in=1))
    else:
        foe = replace(foe, combat=replace(foe.combat, alive=False, hp=0))
    state = scene(world, me, foe)
    assert read_danger(me, state).threats == ()
    update = TacticalDecisionSystem.evaluate_entity_intent(state, me)
    assert (update.task.work_kind_set, update.task.payload_set, update.task.held_intent_clear) == ("ENTITY_ACT", {}, True)


def _walker():
    """A healthy human on a decided walk to ``OLD_GOAL`` whose project's objective now names ``NEW_GOAL``."""
    body = V2EntityBuilder(ME).kind("human").properties({"species_id": "human"}).location(10.0, 10.0).combat(hp=100, max_hp=100, alive=True).build()
    objective = ObjectiveState(id="step", kind=ObjectiveKind.REACH_LOCATION, target=str(NEW_GOAL), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.HARVESTING, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    body = replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))
    payload = {"reason": CARRY_ON_DECIDED, "target_position": OLD_GOAL, "weighed_ids": [FOE]}
    return replace(body, task=replace(body.task, work_kind="ENTITY_MOVE", payload=payload, held_intent=None),
                   navigation=replace(body.navigation, target=OLD_GOAL, movement_mode=MovementMode.WANDER, target_purpose=TargetPurpose("none", "PURSUE")))


def _walk_state(*bodies, tick=TICK):
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=tick, seed=1, entities={b.id: b for b in bodies})


def _decided(me, *others):
    state = _walk_state(me, *others)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, me)
    return update, MovementCandidateSelector.movement_target(me, update, state.entities, context=state)


def test_a_decided_walk_is_asked_again_on_the_bodys_ordinary_turn():
    me = _walker()
    assert DeterministicScheduler._is_decided_walk_turn(me, _walk_state(me, tick=9), "ENTITY_MOVE")
    assert not DeterministicScheduler._is_decided_walk_turn(me, _walk_state(me, tick=10), "ENTITY_MOVE")


def test_a_walking_body_whose_objective_changed_is_redirected():
    update, heading = _decided(_walker())
    assert (update.navigation.target_set, heading) == (NEW_GOAL, NEW_GOAL)


def test_beside_a_weighed_hostile_the_new_objective_is_a_new_decided_walk():
    me = _walker()
    foe = V2EntityBuilder(FOE).kind("monster").location(11.0, 10.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True).build()
    reading = read_danger(me, _walk_state(me, foe))
    assert reading.total > 0 and [t.standing.value for t in reading.threats] == ["NEAR"]
    update, heading = _decided(me, foe)
    assert (update.task.payload_set["reason"], update.task.payload_set["target_position"], update.task.payload_set["weighed_ids"]) == (CARRY_ON_DECIDED, NEW_GOAL, [FOE])
    assert heading == NEW_GOAL
