"""A paused goal comes back only when it beats the running one (divergence 2.322), through the real kernel.

The two goals are scripted: the scored competition is replaced by two goals (social, guild) whose worth is a function of the tick, so their difference is exact. Everything after the scoring is the
real strategic pass, the real switch check and the real apply path. The social goal is taken first, the guild goal then gets far ahead once (social is paused), and after that the two worths cross every
20 ticks by 4, under the retention margin of 9.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Callable

import pytest

from src.ai.goals.base import GoalScore
from src.core.species import species_of
from src.core.state import AuthoritativeState
from src.core.strategic import (
    OWN_LAND_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.systems.strategic_systems import intelligence
from tests.helpers.scenario import compile_world, run_scenario

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD = "frontier_living_world"
SEED = 42
TICKS = 400
#: The tick from which changes are counted: the first goal is taken and then paused once before it.
CROSSING_FROM = 60
FAR = 2000.0

Worths = Callable[[int], tuple[float, float]]  # tick -> (social, guild)


def _crossing(tick: int) -> tuple[float, float]:
    if tick < 30:
        return 60.0, 40.0
    if tick < CROSSING_FROM:
        return 60.0, 80.0
    return (64.0, 60.0) if (tick // 20) % 2 == 0 else (60.0, 64.0)


def _paused_goal_gets_far_ahead(tick: int) -> tuple[float, float]:
    return (90.0, 60.0) if 100 <= tick < 140 else _crossing(tick)


def _script(monkeypatch: pytest.MonkeyPatch, worths: Worths, home: tuple[float, float]) -> None:
    def scored(entity: Any, state: Any, all_scores: list[Any]) -> list[Any]:
        social, guild = worths(state.tick)
        goals = [GoalScore(GoalKind.SOCIAL, social, "hall", (home[0] + FAR, home[1])),
                 GoalScore(GoalKind.GUILD, guild, "post", (home[0], home[1] + FAR))]
        return sorted(goals, key=lambda g: (-g.utility, g.kind))

    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", scored)


def _alone(species: str) -> tuple[AuthoritativeState, int]:
    """One body of the species on its own ground: nothing else to see, eat or visit."""
    state = compile_world(WORLD, SEED)
    body = next(e for _, e in sorted(state.entities.items()) if species_of(e) == species)
    body = replace(body, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0))
    return replace(state, entities={body.id: body}, buildings={}, building_tiles={}, resource_nodes={}), body.id


def _current(body: Any) -> str | None:
    project = body.strategic.projects.get(body.strategic.current_project_id or "")
    return None if project is None else str(project.kind.value)


def _trace(monkeypatch: pytest.MonkeyPatch, species: str, worths: Worths) -> list[Any]:
    """The body after each tick."""
    state, body_id = _alone(species)
    _script(monkeypatch, worths, state.entities[body_id].navigation.position)
    run = run_scenario(state, ticks=TICKS, seed=SEED, observe=lambda _: None, trace=lambda s: s.entities[body_id])
    return list(run.trace)


def _changes(bodies: list[Any], start: int) -> list[tuple[int, str, str]]:
    """(tick, from, to) of each change of the current goal from ``start`` on."""
    held = [(tick, _current(body)) for tick, body in enumerate(bodies) if tick >= start and _current(body) is not None]
    return [(tick, before, after) for (_, before), (tick, after) in zip(held, held[1:]) if before != after]


@pytest.mark.parametrize("species", ["human", "wolf"])
def test_two_goals_crossing_under_the_margin_do_not_change_places(monkeypatch: pytest.MonkeyPatch, species: str) -> None:
    """A person and an animal; before divergence 2.322 the paused goal came back once, at its first higher bid."""
    bodies = _trace(monkeypatch, species, _crossing)

    assert all(body.combat.alive for body in bodies), "setup: the body lives through the run"
    assert _current(bodies[28]) == "social" and _current(bodies[CROSSING_FROM - 2]) == "guild", f"setup: social is taken, then paused for guild: {_changes(bodies, 0)}"
    changes = _changes(bodies, CROSSING_FROM - 2)
    assert len(changes) == 0, f"{len(changes)} changes of the current goal: {changes}"


def _walk(pid: str, kind: GoalKind, target: str, place: tuple[float, float], status: ProjectStatus) -> ProjectState:
    objective = ObjectiveState(id=f"o_{pid}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=place, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=pid, kind=kind, status=status, objectives=[objective], active_objective_id=objective.id, score=40.0,
                        suspended_since=0 if status == ProjectStatus.SUSPENDED else None)


@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_paused_goal_under_the_margin_is_taken_up_when_the_running_one_ends(monkeypatch: pytest.MonkeyPatch, species: str) -> None:
    """The running walk over the body's own land is short (it ends on arrival); the paused social goal bids 4 over it, under the margin, and waits for it to end."""
    state, body_id = _alone(species)
    body = state.entities[body_id]
    x, y = body.navigation.position
    records = [_walk("run", GoalKind.OWN_LAND, OWN_LAND_TARGET_ID, (x, y + 6.0), ProjectStatus.ACTIVE),
               _walk("sus", GoalKind.SOCIAL, "hall", (x + FAR, y), ProjectStatus.SUSPENDED)]
    body = replace(body, strategic=replace(body.strategic, projects={p.id: p for p in records}, current_project_id="run", current_objective_id="o_run"))
    social = GoalScore(GoalKind.SOCIAL, 44.0, "hall", (x + FAR, y))
    own_land = GoalScore(GoalKind.OWN_LAND, 40.0, OWN_LAND_TARGET_ID, (x, y + 6.0))
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates",
                        lambda entity, *_: [social] if entity.strategic.projects["run"].status == ProjectStatus.COMPLETED else [social, own_land])
    run = run_scenario(replace(state, entities={body_id: body}), ticks=100, seed=SEED, observe=lambda _: None, trace=lambda s: s.entities[body_id])
    bodies = list(run.trace)

    ended = next((tick for tick, b in enumerate(bodies) if b.strategic.projects["run"].status == ProjectStatus.COMPLETED), None)
    assert ended is not None, f"setup: the running walk ends within the run: {bodies[-1].strategic.projects['run']}"
    assert all(b.strategic.current_project_id != "sus" for b in bodies[:ended]), "the paused goal does not take the running one's place"
    assert bodies[-1].strategic.current_project_id == "sus", f"ended at {ended}, current {bodies[-1].strategic.current_project_id}"


@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_paused_goal_far_enough_ahead_is_taken_up_again(monkeypatch: pytest.MonkeyPatch, species: str) -> None:
    """The paused goal bids 30 over the running one for a while: the body goes back and the other is paused."""
    bodies = _trace(monkeypatch, species, _paused_goal_gets_far_ahead)

    assert _current(bodies[90]) == "guild", "setup: the guild goal runs before the paused one gets ahead"
    assert _current(bodies[130]) == "social", f"changes: {_changes(bodies, CROSSING_FROM)}"
    left = [p for p in bodies[130].strategic.projects.values() if p.kind == GoalKind.GUILD]
    assert [(p.status, p.suspended_since is not None) for p in left] == [(ProjectStatus.SUSPENDED, True)], "the goal that lost its place is paused with its clock"
