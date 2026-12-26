"""A curious body walks to a place it knows, looks at it and leaves it alone; one that does not know it, or is not curious, stays.
(TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF)

The kinds are two people (a merchant and a village worker, whose own profiles differ in curiosity) and a wolf given a curious drive profile, each the compiled body, alone on calm land with nothing carried. The places are
copies of a compiled building or node put at chosen tiles, so the body's memory of them is exactly what is staged."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.content.errand_settings import errand_settings
from src.content.perception_settings import perception_settings
from src.content.settings_schema import ErrandOptionRow
from src.core.arrival import has_arrived
from src.core.cognition import KnownPlace
from src.core.items import food_hunger_recovery
from src.core.models.inventory import ItemStack
from src.core.species import species_of
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.engine import known_places
from src.engine.appraisal import can_eat_item
from src.engine.body_drives import drive_of
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario, run_with_control
from tests.helpers.staging import at, at_time, stage, with_needs

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
KINDS = ("merchant", "worker", "wolf")
ARCHETYPES = {"merchant": "traveling_merchant", "worker": "village_worker"}
WOLF_PROFILE = "cautious_commoner"      # curiosity, and no territory: a wolf with it walks no rounds
INCURIOUS = "disciplined_protector"     # no curiosity
STEP = 16                               # tiles from the start to a place: beyond sight (10), inside every kind's reach
WALK, TWO_WALKS = 600, 1500             # both under the 2400 ticks a place rests
SITE_IDS = (900_001, 900_002)


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(state, kind) -> int:
    for body_id, body in sorted(state.entities.items()):
        if (species_of(body) == "wolf") if kind == "wolf" else (body.identity.properties.get("archetype_id") == ARCHETYPES[kind]):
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


def _alone(body_id: int, *, profile=None):
    """Only the subject, on calm land, with nothing built or growing, nothing remembered, nothing carried, at the start tile."""
    def apply(state):
        body = state.entities[body_id]
        properties = dict(body.identity.properties)
        if profile:
            properties["drive_profile_id"] = profile
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                       identity=replace(body.identity, properties=properties), biological=replace(body.biological, hunger=0.0, sleep_debt=0.0))
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body}, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={},
                       regions=calm, town_center=None)

    return stage(apply, empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]))


def _building(number: int):
    """A copy of the world's first building, put at site ``number``."""
    template = _compiled().buildings[min(_compiled().buildings)]
    return replace(template, id=SITE_IDS[number - 1], position=_sites()[number])


def _standing(*numbers: int):
    def apply(state):
        built = {b.id: b for b in (_building(n) for n in numbers)}
        tiles = {(int(b.position[0]), int(b.position[1])): b.kind for b in built.values()}
        return replace(state, buildings={**state.buildings, **built}, building_tiles={**state.building_tiles, **tiles})

    return apply


def _knowing(body_id: int, *places: KnownPlace):
    """The body knows exactly ``places``, seen at the start only."""
    def apply(state):
        body = known_places.with_known_places(state.entities[body_id], places, perception_settings().known_places_per_kind)
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _remembered(number: int) -> KnownPlace:
    b = _building(number)
    return KnownPlace(f"building:{b.id}", b.kind, b.position, 0, known_places.building_sign(b, perception_settings()))


def _errands(body):
    """(place id, how it ended) of the body's curiosity records, in creation order."""
    records = sorted((p for p in body.strategic.projects.values() if p.kind == GoalKind.CURIOSITY), key=lambda p: (p.created_tick, p.id))
    return [(p.objectives[0].target, p.ended_by) for p in records]


def _setup(state, body_id, *, curious=True):
    body = state.entities[body_id]
    start = _sites()[0]
    assert list(state.entities) == [body_id] and body.combat.alive and body.navigation.position == start
    assert not body.strategic.projects and not body.inventory.items and body.biological.hunger == 0.0
    assert (drive_of(body, "curiosity") > 0.0) is curious
    assert all(abs(p[0] - start[0]) + abs(p[1] - start[1]) == STEP for p in _sites()[1:])
    return True


def _trace(body_id: int):
    def read(state):
        body = state.entities[body_id]
        return body.navigation.position, _errands(body), body.biological.hunger

    return read


def _assert_arrives_and_the_control_never_holds_it(result, place: KnownPlace):
    """Both sides: the main arm arrives, and the control, run at least as long as that took, never holds a curiosity project for the place."""
    assert _errands(result.treatment.observed) == [(place.place_id, ProjectEnd.ARRIVED)]
    assert has_arrived(result.treatment.observed.navigation.position, place.position)
    assert result.control.ticks >= result.treatment.ticks, (result.control.ticks, result.treatment.ticks)
    assert len(result.control.trace) == result.control.ticks > 0
    assert not any(target == place.place_id for _, errands, _ in result.control.trace for target, _ in errands)


def _subject_and_profile(kind):
    return _subject(_compiled(), kind), WOLF_PROFILE if kind == "wolf" else None


def _ended(body_id: int):
    return lambda state: any(end is not None for _, end in _errands(state.entities[body_id]))


@pytest.mark.parametrize("kind", KINDS)
def test_a_curious_body_walks_to_a_known_place_beyond_sight_and_one_that_does_not_know_it_never_sets_out(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = stage(_alone(body_id, profile=profile), _standing(1))
    place = _remembered(1)

    def check_setup(state, arm):
        known = state.entities[body_id].cognition.memory.spatial.known_places
        assert set(known) == ({place.place_id} if arm == "treatment" else set())
        assert place.place_id == f"building:{SITE_IDS[0]}" and SITE_IDS[0] in state.buildings
        return _setup(state, body_id)

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, until=_ended(body_id), trace=_trace(body_id),
                              observe=lambda s: s.entities[body_id], stage_treatment=stage(scene, _knowing(body_id, place)), stage_control=scene)

    _assert_arrives_and_the_control_never_holds_it(result, place)
    assert _errands(result.control.observed) == []


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_without_curiosity_does_not_set_out(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)

    def scene(chosen):
        return stage(_alone(body_id, profile=chosen), _standing(1), _knowing(body_id, place))

    def check_setup(state, arm):
        assert set(state.entities[body_id].cognition.memory.spatial.known_places) == {place.place_id}
        return _setup(state, body_id, curious=arm == "treatment")

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, until=_ended(body_id), trace=_trace(body_id),
                              observe=lambda s: s.entities[body_id], stage_treatment=scene(profile), stage_control=scene(INCURIOUS))

    _assert_arrives_and_the_control_never_holds_it(result, place)
    assert _errands(result.control.observed) == []


@pytest.mark.parametrize("kind", KINDS)
def test_a_place_that_is_no_longer_there_ends_the_errand_and_is_forgotten(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)
    scene = stage(_alone(body_id, profile=profile), _knowing(body_id, place))(_compiled())
    assert not scene.buildings and place.place_id in scene.entities[body_id].cognition.memory.spatial.known_places and _setup(scene, body_id)

    run = run_scenario(scene, ticks=WALK, seed=SEED, until=_ended(body_id), observe=lambda s: s.entities[body_id])

    assert _errands(run.observed) == [(place.place_id, ProjectEnd.PLACE_GONE)]
    assert place.place_id not in run.observed.cognition.memory.spatial.known_places


@pytest.mark.parametrize("kind", KINDS)
def test_it_goes_on_to_another_place_and_not_back_to_the_first_that_day(kind):
    body_id, profile = _subject_and_profile(kind)
    places = (_remembered(1), _remembered(2))
    scene = stage(_alone(body_id, profile=profile), _standing(1, 2), _knowing(body_id, *places))(_compiled())
    assert len(scene.buildings) == 2 and _setup(scene, body_id)

    run = run_scenario(scene, ticks=TWO_WALKS, seed=SEED, observe=lambda s: s.entities[body_id])

    arrived = [target for target, end in _errands(run.observed) if end == ProjectEnd.ARRIVED]
    assert sorted(arrived) == sorted(p.place_id for p in places), _errands(run.observed)
    assert len([target for target, _ in _errands(run.observed)]) == 2, _errands(run.observed)


def _node():
    """A copy of a compiled node with charges, put at the first site, and the body's memory of it."""
    template = min((n for n in _compiled().resource_nodes.values() if n.remaining_charges > 0), key=lambda n: n.id)
    node = replace(template, id=SITE_IDS[0], position=_sites()[1], cooldown_remaining=0)
    return node, KnownPlace(f"node:{node.id}", node.kind, node.position, 0, known_places.node_sign(node, perception_settings()))


@pytest.mark.parametrize("kind", KINDS)
def test_a_second_option_row_sends_the_body_to_a_node_and_it_harvests_nothing(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    node, place = _node()

    def apply(state):
        return replace(state, resource_nodes={node.id: node})

    scene = stage(_alone(body_id, profile=profile), apply, _knowing(body_id, place))(_compiled())
    assert scene.resource_nodes[node.id].remaining_charges > 0 and _setup(scene, body_id)

    def go():
        return run_scenario(scene, ticks=WALK, seed=SEED, until=_ended(body_id), observe=lambda s: s)

    without = go()
    assert _errands(without.observed.entities[body_id]) == []

    record = errand_settings()
    row = record.options[0].model_dump() | {"id": "visit_node", "places": ["node"]}
    extended = record.model_copy(update={"options": [*record.options, ErrandOptionRow(**row)]})
    # Patched where it is read: Kernel warmup reloads the catalog, so a row put into the catalog is lost.
    for module in ("src.ai.goals.curiosity_scorer", "src.strategy.errand"):
        monkeypatch.setattr(f"{module}.errand_settings", lambda catalog=None: extended)
    with_row = go().observed

    assert _errands(with_row.entities[body_id]) == [(place.place_id, ProjectEnd.ARRIVED)]
    assert with_row.resource_nodes[node.id].remaining_charges == node.remaining_charges
    assert not with_row.entities[body_id].inventory.items


HUNGRY = 80.0


def _on_a_visit(body_id: int, place: KnownPlace):
    """The body already holds the errand to ``place`` as its current project."""
    def apply(state):
        body = state.entities[body_id]
        objective = ObjectiveState(id=f"curiosity_{place.place_id}", kind=ObjectiveKind.REACH_LOCATION, target=place.place_id,
                                   target_position=place.position, status=ObjectiveStatus.ACTIVE, errand_act="look")
        project = ProjectState(id="proj_curiosity_0", kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective],
                               active_objective_id=objective.id, score=35.0)
        strategic = replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id)
        return replace(state, entities={**state.entities, body_id: replace(body, strategic=strategic)})

    return apply


def _with_a_meal(body_id: int):
    def apply(state):
        body = state.entities[body_id]
        food = next(i for i in ("bread", "cooked_meat", "raw_meat", "wild_berries") if food_hunger_recovery(i) > 0.0 and can_eat_item(body, i))
        inventory = replace(body.inventory, max_slots=max(body.inventory.max_slots, 1), items=[ItemStack(item_id=food, quantity=2)])
        return replace(state, entities={**state.entities, body_id: replace(body, inventory=inventory)})

    return apply


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_body_on_a_visit_eats_first_and_the_visit_does_not_starve_it(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)
    scene = stage(_alone(body_id, profile=profile), _standing(1), _knowing(body_id, place), _on_a_visit(body_id, place),
                  _with_a_meal(body_id), with_needs(body_id, hunger=HUNGRY))(_compiled())
    body = scene.entities[body_id]
    assert body.biological.hunger == HUNGRY and body.inventory.items and body.strategic.current_project_id == "proj_curiosity_0"

    run = run_scenario(scene, ticks=WALK, seed=SEED, observe=lambda s: s.entities[body_id], trace=_trace(body_id))

    meal = next((i for i, (_, _, hunger) in enumerate(run.trace) if hunger < HUNGRY), None)
    arrival = next((i for i, (position, _, _) in enumerate(run.trace) if has_arrived(position, place.position)), None)
    assert meal is not None and (arrival is None or meal < arrival), (meal, arrival)
    assert max(hunger for _, _, hunger in run.trace) < HUNGRY + 5.0
    assert _errands(run.observed)[0][1] is not None, "the visit ended one way or another; it is not held for good"
