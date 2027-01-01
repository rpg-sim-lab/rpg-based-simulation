"""TCK-20270101-A-PLANT-EATER-STARVES-BESIDE-A-BARE-PLANT and TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS, through the real kernel: a hungry body that takes a plant's last
charge while still hungry gives the plant up and eats at another it knows; it does not turn back. Two kinds with different food. The control differs in the first plant's charges only: it has enough, and the
body stays there."""
from dataclasses import replace
from functools import lru_cache

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.species import species_of
from src.core.state import AuthoritativeState, InventoryComponent, RegionState
from src.engine.known_places import forget, with_known_places
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario

pytestmark = [pytest.mark.domain("world"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "frontier_living_world", 42
FOOD = {"small_plant_eater": "grass_cover", "goblin": "wild_berries"}
START, FIRST_AT = (10.0, 10.0), (12.0, 10.0)
HUNGRY = 90.0  # one unit of either food leaves it far above the line where a meal is enough
MEAL = 5.0  # a fall of hunger larger than this is a meal
TICKS = 300
PLENTY = 500  # more than a body takes in the run


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    return compile_world(WORLD, SEED)


def _world(species: str, *, first_charges: int, gap: float) -> AuthoritativeState:
    """Flat wild ground with one body and two plants of its food: the first two tiles off, the other ``gap`` tiles beyond it, both known to the body."""
    compiled = _compiled()
    body = next(e for e in compiled.entities.values() if species_of(e) == species)
    spatial = body.cognition.memory.spatial
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=forget(spatial, list(spatial.known_places)))),
                   biological=replace(body.biological, hunger=HUNGRY, sleep_debt=0.0), inventory=InventoryComponent(),
                   navigation=replace(body.navigation, position=START, home_position=None, leash_radius=0.0))
    template = next(n for n in compiled.resource_nodes.values() if n.yields_item == FOOD[species])
    first = replace(template, id=1000, position=FIRST_AT, remaining_charges=first_charges, max_charges=max(20, first_charges), regen_rate_per_tick=0, respawn_cooldown=2000)
    second = replace(first, id=1001, position=(FIRST_AT[0] + gap, FIRST_AT[1]), remaining_charges=20)
    body = with_known_places(body, [KnownPlace(f"node:{n.id}", n.kind, n.position, 1, PlaceSign(open=True, food_visible=True)) for n in (first, second)], 8)
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 39, 29), hazard_level=0.0)
    return AuthoritativeState(tick=1, seed=SEED, world_time=DAWN_WORLD_TIME, entities={body.id: body}, regions={"r1": region}, resource_nodes={first.id: first, second.id: second},
                              next_entity_id=body.id + 1, next_node_id=1002, terrain={(x, y): "plain" for x in range(40) for y in range(30)})


def _row(state: AuthoritativeState):
    body = next(iter(state.entities.values()))
    project = body.strategic.projects.get(body.strategic.current_project_id or "")
    step = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
    walking_to = None if step is None or step.target_position is None else tuple(step.target_position)
    return (body.biological.hunger, tuple(body.navigation.position), state.resource_nodes[1000].remaining_charges, state.resource_nodes[1001].remaining_charges, walking_to)


def _meals(trace):
    return [i for i in range(1, len(trace)) if trace[i - 1][0] - trace[i][0] > MEAL]


@pytest.mark.parametrize(("species", "gap"), [("small_plant_eater", 15.0), ("goblin", 15.0)])
def test_a_plant_eaten_bare_is_left_for_another_and_not_gone_back_to(species, gap):
    trace = run_scenario(_world(species, first_charges=1, gap=gap), ticks=TICKS, observe=_row, trace=_row).trace
    emptied = next(i for i, r in enumerate(trace) if r[2] == 0)
    taken = next((i for i, r in enumerate(trace) if r[3] < 20), None)
    assert taken is not None, f"it never took from the other plant: {trace[-1]}"
    assert any(i >= taken for i in _meals(trace)), f"it never ate there: {trace[-1]}"
    assert trace[emptied][0] > 20.0, "it was still hungry when the plant went bare"
    left = next(i for i, r in enumerate(trace) if i > emptied and r[1] != trace[emptied][1])
    assert not any(r[1] == trace[emptied][1] or r[4] == FIRST_AT for r in trace[left:]), "it turned back to the bare plant"


def test_a_forager_with_food_three_tiles_from_a_bare_thicket_eats_soon():
    trace = run_scenario(_world("goblin", first_charges=1, gap=3.0), ticks=TICKS, observe=_row, trace=_row).trace
    emptied = next(i for i, r in enumerate(trace) if r[2] == 0)
    assert any(emptied < i <= emptied + 60 and trace[i][3] < 20 for i in _meals(trace)), f"no meal within 60 ticks of the thicket going bare: {trace[emptied:emptied + 61:10]}"


@pytest.mark.parametrize("species", ["small_plant_eater", "goblin"])
def test_a_plant_with_charges_left_keeps_the_body(species):
    trace = run_scenario(_world(species, first_charges=PLENTY, gap=15.0), ticks=TICKS, observe=_row, trace=_row).trace
    assert _meals(trace), f"it never ate: {trace[-1]}"
    assert 0 < trace[-1][2] < PLENTY and all(r[3] == 20 for r in trace), f"it took from the first plant only: {trace[-1]}"
