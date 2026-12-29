"""A body that keeps its distance goes on minding the one that follows it (chapter 04, "One comparison"; divergence 2.344).

Real kernel, default flags, midday. A townsperson holds "keep away" from a stronger hungry wolf five tiles behind it (west) that has just stepped closer, and has a curiosity errand that
lies west, past the wolf. It does not walk back towards the wolf while the wolf comes; with the rule switched off the errand walks it back. A pressing hunger with food carried still wins.
A neutral body walking behind changes nothing.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision import danger_reading
from src.engine.decision.danger_reading import read_danger
from src.engine.observed_acts import closed_the_distance
from src.engine.tile_distance import manhattan_tile_distance
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state, stack
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
SUBJECT, FOLLOWER = 1, 2
KINDS = ("human", "dwarf")
HOME = (20.0, 0.0)
GAP = 5
GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, -10, 120, 10))  # without a region there is no tile to back off to


def _wolf() -> EntityState:
    wolf = make_entity(FOLLOWER, kind="wolf", pos=(HOME[0] - GAP, 0.0), hp=200, max_hp=200, atk=25, def_stat=8, readiness=100, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    navigation = replace(wolf.navigation, last_position=(HOME[0] - GAP - 1, 0.0), last_moved_tick=1)  # it has just come a step closer
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=85.0), navigation=navigation)
    return _errand(wolf, (60.0, 0.0))  # its way lies past the body, so it keeps coming from behind


def _errand(body: EntityState, target: tuple[float, float]) -> EntityState:
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=f"{target[0]},{target[1]}", target_position=target,
                               status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1", score=20.0)
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _person(body_id: int, kind: str, pos: tuple[float, float], **extra) -> EntityState:
    return make_entity(body_id, kind=kind, pos=pos, hp=60, max_hp=60, atk=8, def_stat=0, readiness=100, attack_range=1,
                       properties={"faction_id": "town_council", "archetype_id": "village_worker"}, **extra)


def _keeping_away(body: EntityState) -> EntityState:
    held = HeldIntent(HeldAction.KEEP_AWAY, IntentSubject(SubjectKind.BODY, (FOLLOWER,)), 1)
    return replace(body, task=replace(body.task, held_intent=held))


def _world(*bodies: EntityState) -> AuthoritativeState:
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME, regions={GROUND.id: GROUND})


def _row(state: AuthoritativeState) -> tuple:
    """(tick, the subject's position, the follower's position, the follower's last step, the subject's food units)."""
    subject, other = state.entities[SUBJECT], state.entities[FOLLOWER]
    return (state.tick, subject.navigation.position, other.navigation.position,
            (other.navigation.last_position, other.navigation.last_moved_tick), sum(s.quantity for s in subject.inventory.items))


def _run(state: AuthoritativeState):
    return run_scenario(state, ticks=TICKS, observe=_row, trace=_row)


def _walked_back(run) -> list[int]:
    """Ticks in which the subject's own step brought it nearer a follower that had lately come closer to it."""
    subject, other = run.initial_state.entities[SUBJECT], run.initial_state.entities[FOLLOWER]
    before, found = (run.initial_state.tick, subject.navigation.position, other.navigation.position), []
    last_step = (other.navigation.last_position, other.navigation.last_moved_tick)
    for tick, pos, follower, step, _ in run.trace:
        seen = replace(other, navigation=replace(other.navigation, position=before[2], last_position=last_step[0], last_moved_tick=last_step[1]))
        me = replace(subject, navigation=replace(subject.navigation, position=before[1]))
        if closed_the_distance(seen, me, before[0], within=math.inf) and manhattan_tile_distance(pos, before[2]) < manhattan_tile_distance(before[1], before[2]):
            found.append(tick)
        before, last_step = (tick, pos, follower), step
    return found


@contextmanager
def _the_follower_is_forgotten():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(danger_reading, "_still_follows", lambda *a, **k: False)
        yield


def _trail(run) -> list:
    return [(tick, pos, other) for tick, pos, other, *_ in run.trace]


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_keeping_away_does_not_walk_back_towards_the_wolf_that_follows(kind):
    subject = _keeping_away(_errand(_person(SUBJECT, kind, HOME), (0.0, 0.0)))
    state = _world(subject, _wolf())
    threats = read_danger(state.entities[SUBJECT], state).threats
    assert [t.body.id for t in threats] == [FOLLOWER] and threats[0].band_gap < 0, "perceived, stronger and still coming"
    kept = _run(state)
    assert max(other[0] for _, _, other, *_ in kept.trace) > HOME[0] - GAP, ("the wolf followed", _trail(kept))
    assert not _walked_back(kept), (_walked_back(kept), _trail(kept))
    with _the_follower_is_forgotten():
        rule_off = _run(state)
    assert _walked_back(rule_off), ("with the rule off the errand walks it back, so the arm above can fail", _trail(rule_off))


@pytest.mark.parametrize("kind", KINDS)
def test_a_followed_body_with_a_pressing_hunger_still_eats(kind):
    body = _person(SUBJECT, kind, HOME, hunger=90.0, items=[stack("travel_ration", 3)])
    run = _run(_world(_keeping_away(_errand(body, (0.0, 0.0))), _wolf()))
    assert run.trace[-1][4] < 3, ("it never ate", _trail(run))


@pytest.mark.parametrize("kind", KINDS)
def test_a_neutral_body_walking_behind_changes_nothing(kind):
    subject = _errand(_person(SUBJECT, kind, HOME), (40.0, 0.0))
    behind = _errand(_person(FOLLOWER, "human" if kind == "dwarf" else "dwarf", (HOME[0] - GAP, 0.0)), (40.0, 0.0))
    state = _world(subject, behind)
    kept = _run(state)
    with _the_follower_is_forgotten():
        rule_off = _run(state)
    assert max(other[0] for _, _, other, *_ in kept.trace) > HOME[0] - GAP, "it walked behind"
    assert kept.trace == rule_off.trace
