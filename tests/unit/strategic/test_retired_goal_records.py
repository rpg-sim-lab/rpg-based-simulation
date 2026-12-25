"""TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING: a live record of a retired project kind, which only an old save holds, is ended
by the expiry pass, and its body chooses again in the same pass.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals import GoalRegistry
from src.ai.goals.base import GoalScore
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    end_record,
    expire_suspended,
    suspend_record,
)
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

T0 = 1000
HERE = (10.0, 10.0)


def _project(kind=ProjectKind.STABILIZE, pid="p1") -> ProjectState:
    objective = ObjectiveState(id=f"o_{pid}", kind=ObjectiveKind.INVESTIGATE, target="swamp", target_position=(30.0, 30.0), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=pid, kind=kind, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id, score=2.9, created_tick=T0 - 100)


@pytest.mark.parametrize("record", [_project(), suspend_record(_project(), T0 - 1)], ids=["active", "suspended"])
def test_a_live_record_of_the_retired_kind_is_ended(record):
    (ended,) = expire_suspended({record.id: record}, T0)
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.GOAL_RETIRED)


def test_an_ended_record_of_the_retired_kind_is_left_as_it_ended():
    ended = end_record(_project(), ProjectStatus.COMPLETED, ProjectEnd.THREAT_CLEARED)
    assert expire_suspended({ended.id: ended}, T0) == []


def test_a_live_record_of_another_kind_is_not_ended():
    assert expire_suspended({"p1": _project(ProjectKind.EXPLORATION)}, T0) == []


@pytest.mark.parametrize("candidates", [True, False], ids=["another_goal", "no_candidate"])
def test_a_body_whose_current_project_is_retired_holds_the_next_goal_after_the_same_pass(monkeypatch, candidates):
    score = GoalScore(kind=GoalKind.HARVESTING, utility=80.0, target_id="7", target_pos=HERE)
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: (score,) if candidates else ()))
    project = _project()
    body = V2EntityBuilder(1).kind("hero").location(*HERE).build()
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=project.active_objective_id))
    state = AuthoritativeState(tick=T0, seed=1, world_time=T0, entities={1: body})

    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(state, body, force=True)
    after = ApplyPath.apply_partial(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=update)})).entities[1].strategic

    assert (after.projects["p1"].status, after.projects["p1"].ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.GOAL_RETIRED)
    held = after.projects.get(after.current_project_id) if after.current_project_id else None
    assert (None if held is None else held.kind) == (GoalKind.HARVESTING if candidates else None)
