"""A record with an aim of its own is not ended by another goal of its kind, and a detour returns to the project it interrupted.
(TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES)

Scene 1 holds a suspended record at another target than the one the body's own scorer bids for: a ``named_only`` record (a quest, the only such class) stays, a plain
record is superseded. Scene 2 holds two suspended projects and a detour that is done at once: the one suspended on the detour's own tick is resumed. The bodies are
the compiled ones, alone on calm land with nothing carried or remembered.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.ai.goals.scorers import HarvestScorer, SleepScorer
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.items import food_hunger_recovery
from src.core.quests import QuestState
from src.core.species import species_of
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    live_projects,
)
from src.engine import known_places
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_with_control
from tests.helpers.staging import at, at_time, stage

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
STEP = 16
TICKS = 40      # the strategic pass runs once in 20 ticks per body
RETURN_TICKS = 20
FAR_NODE = "999"
DETOUR_START = 100


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(state, kind) -> int:
    for body_id, body in sorted(state.entities.items()):
        if (species_of(body) == "wolf") if kind == "wolf" else (body.identity.properties.get("archetype_id") == "traveling_merchant"):
            return body_id
    raise LookupError(kind)


@lru_cache(maxsize=1)
def _sites() -> Tuple[Tuple[float, float], ...]:
    """A start tile with an open tile ``STEP`` east and ``STEP`` south of it: (start, east, south)."""
    state = _compiled()

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    xs = sorted({int(e.navigation.position[0]) for e in state.entities.values()})
    ys = sorted({int(e.navigation.position[1]) for e in state.entities.values()})
    for y in range(ys[0], ys[-1]):
        for x in range(xs[0], xs[-1]):
            corner = tuple((float(a), float(b)) for a, b in ((x, y), (x + STEP, y), (x, y + STEP)))
            if all(usable(p) for p in corner):
                return corner
    raise LookupError("no open corner in the world")


def _alone(body_id: int):
    """Only the subject, on calm land, with nothing built or growing, nothing remembered, nothing carried, at the start tile."""
    def apply(state):
        body = state.entities[body_id]
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                       biological=replace(body.biological, hunger=0.0, sleep_debt=0.0))
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body}, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={},
                       regions=calm, town_center=None)

    return stage(apply, empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]))


def _knowing(body_id: int, *places: KnownPlace):
    """The body knows exactly ``places``, seen at the start only."""
    def apply(state):
        body = known_places.with_known_places(state.entities[body_id], places, perception_settings().known_places_per_kind)
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _record(cls, pid, kind, status, target, place, *, since=None, created=0):
    objective = ObjectiveState(id=f"o_{pid}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=place, status=ObjectiveStatus.ACTIVE)
    extra = {"goal_value": 1.0} if cls is QuestState else {}
    return cls(id=pid, kind=kind, status=status, objectives=[objective], active_objective_id=objective.id, suspended_since=since, created_tick=created, **extra)


def _with_projects(state, body_id, projects, current=None):
    body = state.entities[body_id]
    active = next((p.active_objective_id for p in projects if p.id == current), None)
    strategic = replace(body.strategic, projects={p.id: p for p in projects}, current_project_id=current, current_objective_id=active)
    return replace(state, entities={**state.entities, body_id: replace(body, strategic=strategic)})


def _tired(body_id: int):
    def apply(state):
        body = state.entities[body_id]
        body = replace(body, biological=replace(body.biological, sleep_debt=70.0))
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _ore_beside(body_id: int):
    """A copy of a compiled open node that gives no food, two tiles east of the start, and the body knows it."""
    template = next(n for _, n in sorted(_compiled().resource_nodes.items())
                    if food_hunger_recovery(n.yields_item) <= 0.0 and n.remaining_charges > 0 and n.cooldown_remaining == 0)
    x, y = _sites()[0]
    node = replace(template, position=(x + 2.0, y))
    place = KnownPlace(f"node:{node.id}", node.kind, node.position, 0, known_places.node_sign(node, perception_settings()))

    def apply(state):
        return replace(state, resource_nodes={node.id: node})

    return stage(apply, _knowing(body_id, place))


SCENES = {
    "rest-merchant": ("merchant", GoalKind.FATIGUE, _tired, SleepScorer, str(900_001)),
    "rest-wolf": ("wolf", GoalKind.FATIGUE, _tired, SleepScorer, str(900_001)),
    "harvest-merchant": ("merchant", GoalKind.HARVESTING, _ore_beside, HarvestScorer, FAR_NODE),
}


@pytest.mark.parametrize("scene", SCENES)
def test_a_bid_for_another_target_does_not_end_a_record_only_a_named_bid_may_take(scene):
    species, kind, need, scorer, far_target = SCENES[scene]
    body_id = _subject(_compiled(), species)
    staged = stage(_alone(body_id), need(body_id))

    def holding(cls):
        def apply(state):
            held = _record(cls, "held", kind, ProjectStatus.SUSPENDED, far_target, _sites()[1], since=state.tick)
            return _with_projects(state, body_id, [held])

        return stage(staged, apply)

    def check_setup(state, arm):
        body = state.entities[body_id]
        assert list(live_projects(body.strategic.projects)) == ["held"] and body.strategic.current_project_id is None
        assert body.strategic.projects["held"].named_only is (arm == "treatment")
        bid = scorer().score(body, state)
        assert bid.utility > 0.0 and bid.target_id not in (None, far_target)
        return True

    result = run_with_control(_compiled, ticks=TICKS, seed=SEED, check_setup=check_setup, observe=lambda s: s.entities[body_id].strategic.projects,
                              stage_treatment=holding(QuestState), stage_control=holding(ProjectState))

    for arm in (result.treatment.observed, result.control.observed):
        assert [p for p in arm.values() if p.id != "held" and p.kind == kind], "the bid won"
    kept, ended = result.treatment.observed["held"], result.control.observed["held"]
    assert (kept.status, kept.ended_by) == (ProjectStatus.SUSPENDED, None)
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.SUPERSEDED_BY_TARGET)


@pytest.mark.parametrize("species", ("merchant", "wolf"))
def test_a_done_detour_returns_to_the_project_it_interrupted(species):
    body_id = _subject(_compiled(), species)

    def detoured(created):
        def apply(state):
            start, east, south = _sites()
            projects = [
                _record(ProjectState, "first", GoalKind.HARVESTING, ProjectStatus.SUSPENDED, FAR_NODE, east, since=90, created=90),
                _record(ProjectState, "second", GoalKind.SOCIAL, ProjectStatus.SUSPENDED, "someone", south, since=95, created=91),
                _record(ProjectState, "detour", "detour", ProjectStatus.ACTIVE, f"({int(start[0])}, {int(start[1])})", start, created=created),
            ]
            return _with_projects(replace(state, tick=DETOUR_START), body_id, projects, current="detour")

        return stage(_alone(body_id), apply)

    def check_setup(state, arm):
        strategic = state.entities[body_id].strategic
        assert state.tick == DETOUR_START and strategic.current_project_id == "detour" and list(strategic.projects) == ["first", "second", "detour"]
        assert state.entities[body_id].navigation.position == _sites()[0]
        return True

    result = run_with_control(_compiled, ticks=RETURN_TICKS, seed=SEED, check_setup=check_setup,
                              until=lambda s: s.entities[body_id].strategic.current_project_id not in (None, "detour"),
                              observe=lambda s: s.entities[body_id].strategic, stage_treatment=detoured(95), stage_control=detoured(90))

    for run, resumed, waiting in ((result.treatment, "second", "first"), (result.control, "first", "second")):
        strategic = run.observed
        assert strategic.current_project_id == resumed
        assert strategic.projects[resumed].status == ProjectStatus.ACTIVE
        assert strategic.projects[waiting].status == ProjectStatus.SUSPENDED
