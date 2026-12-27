"""The walk over unseen cells as an errand: its second target form, its brief and ends, the cells it marks, and the option that starts it."""
from __future__ import annotations

import dataclasses
import pickle
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.curiosity_scorer import CuriosityScorer
from src.ai.goals.live_record_route import retarget_search_objective
from src.content.errand_settings import errand_settings
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.calendar import NIGHT_START_TICK
from src.core.cognition import KnownPlace
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState, PersonalityComponent, RegionState
from src.core.strategic import (
    SEARCH_TARGET_ID,
    SUSPENSION_TTL_TICKS,
    UNEXPLORED_TARGET_ID,
    ErrandSearch,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    suspend_record,
)
from src.core.updates import StateUpdate
from src.engine import known_places
from src.engine import search_cells as sc
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.ground_walk import ground_remains
from src.engine.known_places import KnownPlacesPhase
from src.engine.news import can_ask, nothing_to_tell
from src.strategy.errand import ErrandWorld, errand_closed, resting
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers.clock import DAY_WORLD_TIME
from tests.unit.strategic.experience_fixture import refuse

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

S = perception_settings()
HERE = (52.0, 52.0)       # the centre of cell (6, 6)
CELL = (6, 6)
LEG = (76.0, 52.0)
TICK = S.place_perception_every_ticks * 100 - 1    # body 1 perceives places on this tick
EVERY_CELL = tuple((cx, cy) for cx in range(13) for cy in range(13))
CURIOUS, INCURIOUS = "profit_seeker", "disciplined_protector"


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import (
        configure_behavior_consumers,
        reset_behavior_consumers,
    )

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _walk(leg=LEG, *, known_before=(), until=TICK + 1200):
    objective = ObjectiveState(id="curiosity_unexplored", kind=ObjectiveKind.REACH_LOCATION, target=UNEXPLORED_TARGET_ID, target_position=leg,
                               status=ObjectiveStatus.ACTIVE, errand_act="explore", errand_search=ErrandSearch(("building",), tuple(known_before), until))
    return ProjectState(id="proj_curiosity_1", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id)


def _body(*, project=None, swept=(), places=(), profile=CURIOUS, bravery=0.0, kind="human"):
    body = V2EntityBuilder(1).kind(kind).location(*HERE).identity(properties={"drive_profile_id": profile}).build()
    body = replace(body, identity=replace(body.identity, personality=PersonalityComponent(bravery=bravery)))
    if places:
        body = known_places.with_known_places(body, places, 8)
    memory = body.cognition.memory
    body = replace(body, cognition=replace(body.cognition, memory=replace(memory, spatial=replace(memory.spatial, swept_cells={c: TICK - 1 for c in swept}))))
    if project is not None:
        body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=project.active_objective_id))
    return body


def _state(body, tick=TICK, world_time=DAY_WORLD_TIME):
    region = RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")
    return AuthoritativeState(tick=tick, seed=1, world_time=world_time, entities={body.id: body}, regions={"r": region})


def _closed(body, tick=TICK):
    project = next(iter(body.strategic.projects.values()))
    return errand_closed(_state(body, tick), body, project, world=ErrandWorld(ground_remains, can_ask, nothing_to_tell))


def _score(body, **world):
    return CuriosityScorer().score(body, _state(body, **world))


def test_a_walk_goes_on_while_a_cell_remains_and_is_gone_once_the_area_is_searched_out():
    assert _closed(_body(project=_walk())) is None
    assert _closed(_body(project=_walk(), swept=EVERY_CELL)).ended_by == ProjectEnd.PLACE_GONE


def test_a_place_found_on_the_last_cell_finishes_the_walk():
    place = KnownPlace("building:7", "inn", (30.0, 30.0), TICK)
    assert _closed(_body(project=_walk(), swept=EVERY_CELL, places=[place])).ended_by == ProjectEnd.ARRIVED


def test_a_visit_that_bids_higher_means_the_cells_are_not_walked(monkeypatch):
    def walked(*args):
        raise AssertionError("the cells were ranked")

    monkeypatch.setattr("src.ai.goals.curiosity_scorer.next_leg", walked)
    bid = _score(_body(places=[KnownPlace("building:7", "inn", (52.0, 70.0), 0)]))
    assert (bid.target_id, bid.errand_act) == ("building:7", "look")


def test_a_refused_leg_does_not_end_the_walk():
    body = refuse(_body(project=_walk()), (int(LEG[0]), int(LEG[1])), purpose=objective_walk_purpose(GoalKind.CURIOSITY), until=TICK + 10_000)
    assert _closed(body) is None


def test_a_place_it_did_not_know_finishes_the_walk_and_one_it_knew_does_not():
    place = KnownPlace("building:7", "inn", (30.0, 30.0), TICK)
    assert _closed(_body(project=_walk(known_before=("building:7",)), places=[place])) is None
    ended = _closed(_body(project=_walk(), places=[place]))
    assert (ended.status, ended.ended_by) == (ProjectStatus.COMPLETED, ProjectEnd.ARRIVED)


def test_a_walk_is_spent_at_its_tick_suspended_ticks_included_and_then_rests():
    suspended = suspend_record(_walk(until=TICK + 10), TICK + 10 - SUSPENSION_TTL_TICKS + 1)
    update = StrategicIntelligenceSystem.resume_project(_body(project=suspended), suspended.id)
    (project,) = update.projects_add_or_update
    assert (project.status, project.suspended_since, update.current_project_id_set) == (ProjectStatus.ACTIVE, None, suspended.id)
    assert _closed(_body(project=project), TICK + 9) is None
    ended = _closed(_body(project=project), TICK + 10)
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.TIME_SPENT)
    body = _body(project=ended)
    assert resting(body, GoalKind.CURIOSITY, "explore", UNEXPLORED_TARGET_ID, TICK + 10 + errand_settings().rest_ticks - 1)
    assert _score(body, tick=TICK + 11).utility == 0.0


@pytest.mark.parametrize("kind, goes_on", [("human", False), ("wolf", True)])
def test_a_walk_ends_at_dusk_for_a_body_that_cannot_see_to_search_and_goes_on_for_one_that_can(kind, goes_on):
    body = _body(project=_walk(), kind=kind)
    assert _closed(body) is None
    ended = errand_closed(_state(body, world_time=NIGHT_START_TICK), body, _walk(), world=ErrandWorld(ground_remains, can_ask, nothing_to_tell))
    if goes_on:
        assert ended is None
        return
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE)
    assert resting(_body(project=ended), GoalKind.CURIOSITY, "explore", UNEXPLORED_TARGET_ID, TICK + 1)


def test_the_walk_goes_toward_where_the_body_knows_least_not_to_the_nearest_unseen_cell():
    north = (CELL[0], CELL[1] - 1)    # the first of the four nearest unseen cells in the food search's order
    known_north = [(CELL[0], cy) for cy in (1, 2, 3)]
    leg = _score(_body(swept=[CELL, *known_north])).target_pos
    assert sc.cell_of(leg, S.search_cell_tiles) == (CELL[0] - 1, CELL[1]) != north


def test_a_search_with_no_brief_is_an_error_that_names_the_project():
    project = _walk()
    bare = replace(project, objectives=[replace(project.objectives[0], errand_search=None)])
    body = _body(project=bare)
    with pytest.raises(ValueError, match=project.id):
        _closed(body)
    with pytest.raises(ValueError, match=project.id):
        _score(body)


def test_the_leg_moves_under_the_one_target_id_and_the_brief_is_kept():
    project = _walk()
    candidate = replace(_score(_body()), target_pos=(12.0, 12.0))
    update = retarget_search_objective(_body(project=project), project, candidate)
    moved = update.projects_add_or_update[0].objectives[0]
    assert moved.target_position == (12.0, 12.0) and moved.errand_search == project.objectives[0].errand_search


def test_only_a_ground_errand_puts_the_brief_in_the_canonical_objective_and_it_survives_a_pickle():
    project = _walk()
    assert project.canonical_objectives()[0]["errand_search"]["classes"] == ("building",)
    plain = replace(project, objectives=[replace(project.objectives[0], errand_search=None)])
    assert "errand_search" not in plain.canonical_objectives()[0]
    assert pickle.loads(pickle.dumps(project)).objectives[0] == project.objectives[0]


def test_an_objective_from_before_the_brief_restores_to_none():
    project = _walk()
    objective = replace(project.objectives[0], errand_search=None)
    old = type(objective).__new__(type(objective))
    type(objective).__setstate__(old, tuple(getattr(objective, f.name) for f in dataclasses.fields(objective) if f.name != "errand_search"))
    state = _state(_body(project=replace(project, objectives=[old])))
    fill_missing_fields(state, [r for r in FIELD_RULES if r.field == "errand_search"])
    assert state.entities[1].strategic.projects[project.id].objectives[0] == objective


def _marked(body, **world):
    """The cells the known-places phase leaves marked for ``body``."""
    update = KnownPlacesPhase.apply(_state(body, **world), StateUpdate()).entity_updates.get(body.id)
    spatial = body.cognition.memory.spatial if update is None else update.cognition_bundle_set.memory.spatial
    return dict(spatial.swept_cells)


def _hungry_leg_after(marks):
    obj = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=HERE, status=ObjectiveStatus.ACTIVE)
    body = _body(project=ProjectState(id="proj_hunger", kind=GoalKind.HUNGER, objectives=[obj], active_objective_id=obj.id))
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=marks))))
    return sc.next_search_target(_state(body), body, S)[0]


def test_a_curious_walker_marks_the_cell_it_stands_in_and_a_body_with_no_errand_does_not():
    assert _marked(_body(project=_walk())) == {CELL: TICK}
    assert _marked(_body()) == {}


def test_a_hungry_body_skips_a_cell_a_curious_walk_marked_and_not_one_walked_at_night_without_sight():
    assert sc.cell_of(_hungry_leg_after({}), S.search_cell_tiles) == CELL
    assert sc.cell_of(_hungry_leg_after(_marked(_body(project=_walk()))), S.search_cell_tiles) != CELL
    night = _marked(_body(project=_walk()), world_time=0)
    assert night == {} and sc.cell_of(_hungry_leg_after(night), S.search_cell_tiles) == CELL
    assert _score(_body(), world_time=0).utility == 0.0


def test_a_body_that_knows_nothing_bids_to_walk_and_a_braver_one_bids_more():
    timid, brave = _score(_body(bravery=0.0)), _score(_body(bravery=1.0))
    assert (timid.target_id, timid.errand_act) == (UNEXPLORED_TARGET_ID, "explore")
    assert timid.errand_search == ErrandSearch(("building",), (), TICK + 1200)
    assert brave.utility - timid.utility == pytest.approx(10.0)
    assert _score(_body(profile=INCURIOUS)).utility == 0.0


def test_the_choice_of_leg_is_the_same_twice():
    assert _score(_body()).target_pos == _score(_body()).target_pos


def test_the_walk_under_way_holds_its_leg_until_the_cell_is_swept_or_the_way_refused():
    assert _score(_body(project=_walk())).target_pos == LEG
    swept = _score(_body(project=_walk(), swept=[sc.cell_of(LEG, S.search_cell_tiles)]))
    assert swept.target_id == UNEXPLORED_TARGET_ID and swept.target_pos != LEG
    refused = refuse(_body(project=_walk()), (int(LEG[0]), int(LEG[1])), purpose=objective_walk_purpose(GoalKind.CURIOSITY), until=TICK + 10_000)
    assert _score(refused).target_pos != LEG
