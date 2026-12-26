"""A territorial body walks rounds of its own land, comes home when it is off it, and moves home when the land stops feeding it (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND).

Three kinds: a wolf, a cave spider (a smaller land) and a goblin, each the compiled body, alone in its world. Land is data (a territory drive and a size word), so no kind is named by the rule.
Regions are calm, so no terrain harms the body."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from src.content.own_land_settings import own_land_settings
from src.core.arrival import has_arrived
from src.core.calendar import TICKS_PER_DAY
from src.core.species import species_of
from src.core.strategic import GoalKind
from src.engine.own_land import aim_point, is_on_own_land, land_of, territory_drive
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import at

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
NOON = TICKS_PER_DAY // 2
NO_LAND_PROFILE = "cautious_commoner"   # a drive profile with no territory
KINDS = ("wolf", "spider", "goblin")


FED_WINDOW = 420  # past the second point of the rounds; TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH restores 600 (two periods)
FED_STEP = 70     # a fed body's hunger is put back to 0 this often: a goblin is hungry enough to look for food in under one period


def _alone(kind, *, off=0.0, world_time=None, hunger=0.0, sleep_debt=0.0, profile=None):
    """The compiled world with only the first body of ``kind``, ``off`` tiles from its home toward the middle of the map."""
    state = compile_world(WORLD, SEED)
    body = next(e for e in sorted(state.entities.values(), key=lambda e: e.id) if species_of(e) == kind)
    hx, hy = body.navigation.home_position
    xs = [e.navigation.position[0] for e in state.entities.values()]
    step = 1.0 if hx < sum(xs) / len(xs) else -1.0
    properties = dict(body.identity.properties)
    if profile:
        properties["drive_profile_id"] = profile
    memory = body.cognition.memory
    memory = replace(memory, spatial=replace(memory.spatial, known_places={}))   # the places are removed below: a body that still knew them would walk to what is gone
    body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                   identity=replace(body.identity, properties=properties),
                   biological=replace(body.biological, hunger=hunger, sleep_debt=sleep_debt))
    calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
    state = replace(state, entities={body.id: body}, buildings={}, building_tiles={}, resource_nodes={}, regions=calm,
                    world_time=state.world_time if world_time is None else world_time)
    return at(body.id, (hx + step * off, hy))(state), body.id


def _walk(state, body_id, ticks):
    """The run with, per tick, the body's position and the point its own-land walk is for (None when it holds no such walk)."""
    def read(s):
        body = s.entities[body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        target = None
        if project is not None and project.kind == GoalKind.OWN_LAND:
            target = project.objectives[0].target_position
        return (body.navigation.position, target)

    return run_scenario(state, ticks=ticks, seed=SEED, observe=lambda s: s.entities[body_id], trace=read)


def _walk_fed(state, body_id):
    """``_walk`` over ``FED_WINDOW``, the body never hungry. Returns the trace of the whole window."""
    trace = []
    for _ in range(FED_WINDOW // FED_STEP):
        run = _walk(state, body_id, FED_STEP)
        trace.extend(run.trace)
        fed = replace(run.observed, biological=replace(run.observed.biological, hunger=0.0))
        state = replace(run.final_state, entities={**run.final_state.entities, body_id: fed})
    return trace


def _points_reached(trace):
    """The distinct points its own-land walks arrived at, a point taken in place of an unusable one included."""
    reached, aim = set(), None
    for position, target in trace:
        aim = target or aim
        if aim is not None and has_arrived(position, aim):
            reached.add(aim)
    return reached


@pytest.mark.parametrize("kind", KINDS)
def test_a_fed_body_walks_round_its_land_and_stays_on_it(kind):
    """Two points of the rounds, the body never hungry. The window is short and the floor two points: later a fed wolf takes up gathering stone and blocks on it, which is not the land's rule (TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED)."""
    state, body_id = _alone(kind)
    body = state.entities[body_id]
    assert land_of(body) is not None
    trace = _walk_fed(state, body_id)
    assert len(_points_reached(trace)) >= 2
    assert all(is_on_own_land(body, position) for position, _ in trace)


@pytest.mark.parametrize("kind", KINDS)
def test_control_without_the_territory_drive_it_walks_no_rounds(kind):
    """The same fed window: no own-land walk, so none of its points counts as reached. Places passed say nothing, a body with no land still walks on other goals."""
    state, body_id = _alone(kind, profile=NO_LAND_PROFILE)
    assert territory_drive(state.entities[body_id]) == 0.0
    trace = _walk_fed(state, body_id)
    assert all(target is None for _, target in trace), "no walk of the rounds"
    assert not _points_reached(trace)


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_far_off_its_land_comes_home(kind):
    radius = land_of(_alone(kind)[0].entities[_alone(kind)[1]])[1]
    state, body_id = _alone(kind, off=2 * radius)
    body = state.entities[body_id]
    assert not is_on_own_land(body, body.navigation.position)
    run = _walk(state, body_id, 600)
    assert any(is_on_own_land(body, position) for position, _ in run.trace)


@pytest.mark.parametrize("kind", KINDS)
def test_a_tired_body_sleeps_at_its_rest_time_rather_than_walk_its_rounds(kind):
    rest = NOON
    radius = land_of(_alone(kind)[0].entities[_alone(kind)[1]])[1]
    tired, body_id = _alone(kind, off=2 * radius, world_time=rest, sleep_debt=95.0)
    fresh, _ = _alone(kind, off=2 * radius, world_time=rest)
    body = tired.entities[body_id]
    start = body.navigation.position
    assert not any(is_on_own_land(body, position) for position, _ in _walk(tired, body_id, 40).trace)
    assert _walk(fresh, body_id, 40).observed.navigation.position != start


def test_a_small_plant_eater_has_a_home_and_no_land():
    state = compile_world(WORLD, SEED)
    eater = next(e for e in state.entities.values() if e.identity.properties.get("archetype_id") == "wild_small_plant_eater")
    assert territory_drive(eater) == 0.0 and land_of(eater) is None


def _goals(state, body_id, ticks):
    """Per tick, the tick's period of the rounds and the kind of the body's current project."""
    def read(s):
        body = s.entities[body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        return (s.tick // own_land_settings().point_period_ticks, None if project is None else str(getattr(project.kind, "value", project.kind)))

    return run_scenario(state, ticks=ticks, seed=SEED, observe=lambda s: s.entities[body_id], trace=read).trace


def _changes(trace):
    """(period, from, to) for every change between the rounds and the food search, an idle tick between them included."""
    changes, last = [], None
    for period, kind in trace:
        if kind not in ("own_land", "hunger"):
            continue
        if last is not None and kind != last:
            changes.append((period, last, kind))
        last = kind
    return changes


@pytest.mark.parametrize("kind", KINDS)
def test_a_slightly_hungry_body_changes_at_most_once_each_way_in_a_period(kind):
    state, body_id = _alone(kind, hunger=20.0)
    changes = _changes(_goals(state, body_id, 900))
    assert any(to == "hunger" for _, _, to in changes)
    assert all(count == 1 for count in Counter((period, to) for period, _, to in changes).values()), changes


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_search_is_not_called_back_to_the_rounds(kind):
    state, body_id = _alone(kind, hunger=30.0)
    body = state.entities[body_id]
    state = at(body_id, aim_point(body, state.tick))(state)   # on the period's point, so the search starts with nothing bidding against it
    kinds = [current for _, current in _goals(state, body_id, 320)]
    started = kinds.index("hunger")
    assert "own_land" not in kinds[started:], kinds[started:]
