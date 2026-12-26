"""TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE: every strategic pass that scores the goals stores
this pass's utility on the current goal project, whatever else the pass decides, and writes nothing else on that record."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.ai.goals.base import GoalScore
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    live_current_score,
)
from src.core.update_models.strategic import StrategicUpdate
from src.engine.patches import StrategicPatch
from src.systems.strategic_systems import intelligence
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

PID, STORED, LIVE = "p", 10.0, 77.0


def _project(pid: str = PID, kind: object = GoalKind.FATIGUE, status: ProjectStatus = ProjectStatus.ACTIVE, score: float = STORED) -> ProjectState:
    objective = ObjectiveState(id=f"o_{pid}", kind=ObjectiveKind.REACH_LOCATION, target="7", status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=pid, kind=kind, status=status, score=score, objectives=[objective], active_objective_id=objective.id)


def _entity(project: ProjectState) -> EntityState:
    entity = V2EntityBuilder(1).kind("hero").location(0.0, 0.0).cognition(max_active_projects=3).build()
    entity = replace(entity, biological=replace(entity.biological, sleep_debt=40.0))  # tired: a fatigue project on a rested body ends before any scoring
    strategic = replace(entity.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=f"o_{project.id}")
    return replace(entity, strategic=strategic)


def _score(kind: object, utility: float) -> GoalScore:
    return GoalScore(kind=kind, utility=utility, target_id="7", target_pos=(5.0, 5.0))


def _patched(entity: EntityState, update: StrategicUpdate) -> EntityState:
    changes: dict = {}
    StrategicPatch(entity_id=entity.id, strategic=update).apply(entity, changes)
    return replace(entity, strategic=changes.get("strategic", entity.strategic))


# --- the rule ------------------------------------------------------------------------------------------------------------

def test_the_refresh_names_the_current_goal_project_only_when_its_utility_differs() -> None:
    assert live_current_score(_entity(_project()), [_score(GoalKind.FATIGUE, LIVE)]) == (PID, LIVE)
    assert live_current_score(_entity(_project(score=LIVE)), [_score(GoalKind.FATIGUE, LIVE)]) is None
    assert live_current_score(_entity(_project()), [_score(GoalKind.HUNGER, LIVE)]) is None
    assert live_current_score(_entity(_project(kind=ProjectKind.TRAVEL, score=1.7)), [_score(GoalKind.FATIGUE, LIVE)]) is None


# --- the update and its patch ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("other", [
    StrategicUpdate(projects_add_or_update=[_project(status=ProjectStatus.COMPLETED)]),
    StrategicUpdate(projects_add_or_update=[_project(status=ProjectStatus.ABANDONED)]),
    StrategicUpdate(projects_remove=[PID]),
], ids=["completed", "abandoned", "removed"])
def test_a_project_ended_or_removed_in_the_same_tick_stays_ended(other: StrategicUpdate) -> None:
    refresh = StrategicUpdate(project_scores_set={PID: LIVE})
    for merged in (refresh.merge(other), other.merge(refresh)):
        after = _patched(_entity(_project()), merged).strategic.projects
        if other.projects_remove:
            assert PID not in after
        else:
            assert after[PID] == other.projects_add_or_update[0]


def test_an_objective_change_from_another_writer_survives_in_both_merge_orders() -> None:
    moved = replace(_project(), active_objective_id="o_other")
    other, refresh = StrategicUpdate(projects_add_or_update=[moved]), StrategicUpdate(project_scores_set={PID: LIVE})
    for merged in (refresh.merge(other), other.merge(refresh)):
        record = _patched(_entity(_project()), merged).strategic.projects[PID]
        assert (record.active_objective_id, record.score) == ("o_other", LIVE)


def test_the_later_refresh_wins_and_a_refresh_alone_is_not_a_noop() -> None:
    first, second = StrategicUpdate(project_scores_set={PID: 20.0, "q": 5.0}), StrategicUpdate(project_scores_set={PID: 30.0})
    assert first.merge(second).project_scores_set == {PID: 30.0, "q": 5.0}
    assert not first.is_noop() and StrategicUpdate().is_noop()


# --- every return of the pass --------------------------------------------------------------------------------------------

_HUNGRY = _score(GoalKind.HUNGER, 90.0)
_TIRED = _score(GoalKind.FATIGUE, LIVE)


def _evaluate(monkeypatch: pytest.MonkeyPatch, entity: EntityState, scores: list, **patches: Callable) -> StrategicUpdate:
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_args: scores)
    for name, value in patches.items():
        owner, _, attribute = name.rpartition("__")
        target = {"": intelligence, "system": StrategicIntelligenceSystem, "detour": intelligence.DetourSuggestionSystem}[owner]
        monkeypatch.setattr(target, attribute, staticmethod(value) if owner else value)
    state = AuthoritativeState(tick=500, seed=1, entities={entity.id: entity})
    return StrategicIntelligenceSystem.evaluate_strategic_intent(state, entity, force=True)


def _route(update: object = None, orphan: object = None) -> Callable:
    return lambda *_args, **_kwargs: SimpleNamespace(update=update, existing=False, orphan=orphan)


_NO_BANDWIDTH = SimpleNamespace(leads_remove=[], concerns_remove=[], overload_source_set=None, overload_tick_set=None)
# A pass that falls through the return under test reaches the bandwidth check, so this tells the two apart.
_TRIMS = lambda *_a: SimpleNamespace(leads_remove=["stale"], concerns_remove=[], overload_source_set="leads", overload_tick_set=500)  # noqa: E731
_CONTEST = {
    "route_live_record": _route(), "has_project_capacity": lambda *_a: True, "supersede_on_win": lambda up, *_a: up,
    "system__evaluate_project_switch": lambda *_a, **_k: None, "detour__enforce_bandwidth": lambda *_a: _NO_BANDWIDTH,
}

_RETURNS = {
    "route_update": ([_HUNGRY, _TIRED], {**_CONTEST, "route_live_record": _route(StrategicUpdate(current_project_id_set="routed"))},
                     lambda up: up.current_project_id_set == "routed"),
    "no_capacity": ([_HUNGRY, replace(_TIRED, target_id=None, target_pos=None)], {**_CONTEST, "has_project_capacity": lambda *_a: False, "detour__enforce_bandwidth": _TRIMS},
                    lambda up: not up.projects_add_or_update and not up.leads_remove),
    "switch": ([_HUNGRY, _TIRED], {**_CONTEST, "system__evaluate_project_switch": lambda *_a, **_k: StrategicUpdate(current_project_id_set="won")},
               lambda up: up.current_project_id_set == "won"),
    "orphan": ([_HUNGRY, _TIRED], {**_CONTEST, "route_live_record": _route(orphan=_project("gone", status=ProjectStatus.SUSPENDED)), "detour__enforce_bandwidth": _TRIMS},
               lambda up: not up.projects_add_or_update and not up.leads_remove),
    "bandwidth": ([_HUNGRY, _TIRED], {**_CONTEST, "detour__enforce_bandwidth": _TRIMS},
                  lambda up: up.leads_remove == ["stale"]),
    "memory": ([replace(_TIRED, target_id=None, target_pos=None)],
               {"detour__suppress_exhausted_leads": lambda *_a: StrategicUpdate(leads_remove=["old"])}, lambda up: up.leads_remove == ["old"]),
    "boredom_only": ([replace(_TIRED, target_id=None, target_pos=None)], {}, lambda up: bool(up.boredom_delta)),
}


@pytest.mark.parametrize("scores,patches,took_that_return", _RETURNS.values(), ids=list(_RETURNS))
def test_every_return_after_the_goals_are_scored_carries_the_refresh(
    monkeypatch: pytest.MonkeyPatch, scores: list, patches: dict, took_that_return: Callable,
) -> None:
    update = _evaluate(monkeypatch, _entity(_project()), scores, **patches)
    assert took_that_return(update), update
    assert update.project_scores_set == {PID: LIVE}


def test_a_pass_with_no_winner_carries_both_the_lead_cleanup_and_the_boredom(monkeypatch: pytest.MonkeyPatch) -> None:
    update = _evaluate(monkeypatch, _entity(_project()), [replace(_TIRED, target_id=None, target_pos=None)],
                       detour__suppress_exhausted_leads=lambda *_a: StrategicUpdate(leads_remove=["old"]))
    assert update.leads_remove == ["old"]
    assert update.boredom_delta


def test_the_empty_return_carries_the_refresh_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """A suspended current project earns no boredom, so a pass with no winner returns an otherwise empty update."""
    entity = _entity(_project(status=ProjectStatus.SUSPENDED))
    update = _evaluate(monkeypatch, entity, [replace(_TIRED, target_id=None, target_pos=None)])
    assert update == StrategicUpdate(project_scores_set={PID: LIVE})


@pytest.mark.parametrize("project,utility", [(_project(kind=ProjectKind.TRAVEL, score=1.7), LIVE), (_project(score=LIVE), LIVE)],
                         ids=["a_project_kind_keeps_its_creation_score", "an_unchanged_score"])
def test_nothing_is_written(monkeypatch: pytest.MonkeyPatch, project: ProjectState, utility: float) -> None:
    update = _evaluate(monkeypatch, _entity(project), [replace(_TIRED, utility=utility, target_id=None, target_pos=None)])
    assert update.project_scores_set == {}


def test_the_worker_fast_path_keeps_the_old_value(monkeypatch: pytest.MonkeyPatch) -> None:
    project = replace(_project(kind=GoalKind.HARVESTING), active_objective_id="node_1")
    entity = _entity(project)
    entity = replace(entity, navigation=replace(entity.navigation, target=(5.0, 5.0)))
    update = _evaluate(monkeypatch, entity, [_score(GoalKind.HARVESTING, LIVE)],
                       known_place=lambda *_a: SimpleNamespace(seen_state=SimpleNamespace(open=True)))
    assert update == StrategicUpdate()


@pytest.mark.parametrize("first,switches", [(GoalKind.ADVENTURE_ROUTE, False), (GoalKind.HARVESTING, True)], ids=["served_by_the_current", "unmapped_goal_left_out"])
def test_at_full_places_a_current_adventure_project_goes_on_only_when_the_top_goal_is_one_it_serves(
    monkeypatch: pytest.MonkeyPatch, first: GoalKind, switches: bool,
) -> None:
    """The adventure route's project is stored under a ProjectKind, so its goal has no record of its own kind: it needs no new place and no lower
    goal is tried. An unmapped goal is left out and the next one contests the current project; the unlocked switch check compares raw scores
    (30 of 100 against 1.7 of 2.9), so it wins."""
    travel = _project(kind=ProjectKind.TRAVEL, score=1.7)
    rest = _project("rest", status=ProjectStatus.SUSPENDED)
    entity = _entity(travel)
    strategic = replace(entity.strategic, projects={travel.id: travel, rest.id: rest, "other": _project("other", GoalKind.SOCIAL, ProjectStatus.SUSPENDED)})
    update = _evaluate(monkeypatch, replace(entity, strategic=strategic), [_score(first, 95.0), _score(GoalKind.FATIGUE, 30.0)])
    assert update.current_project_id_set == ("rest" if switches else None)
    assert sorted(p.id for p in update.projects_add_or_update) == (sorted([PID, "rest"]) if switches else [])


def test_an_escalated_need_below_a_served_goal_is_still_let_in(monkeypatch: pytest.MonkeyPatch) -> None:
    travel = _project(kind=ProjectKind.TRAVEL, score=1.7)
    entity = _entity(travel)
    entity = replace(entity, biological=replace(entity.biological, hunger=90.0))
    strategic = replace(entity.strategic, projects={travel.id: travel, "rest": _project("rest", status=ProjectStatus.SUSPENDED),
                                                    "other": _project("other", GoalKind.SOCIAL, ProjectStatus.SUSPENDED)})
    update = _evaluate(monkeypatch, replace(entity, strategic=strategic), [_score(GoalKind.ADVENTURE_ROUTE, 95.0), _score(GoalKind.HUNGER, 90.0)])
    assert update.current_project_id_set == "proj_hunger_500"
