"""The advisory need-path report: food a kind can walk to (node, inn, prey) and a pair for a kind that breeds."""
import dataclasses
import json

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    LifeStage,
    RegionState,
    ResourceNodeState,
)
from src.engine import behavior_consumers
from src.engine.need_paths import need_path_report
from src.engine.walking_areas import walking_areas
from tools.need_path_report import main

pytestmark = [pytest.mark.domain("world"), pytest.mark.level("unit")]

NO_FOOD = "1 of 1 bodies can walk to no food"
NO_PAIR = "no pair that could have young"
WALL = frozenset((5, y) for y in range(5))  # cuts the 11 x 5 world in two
GAP = (5, 2)


@pytest.fixture(scope="module")
def catalog():
    behavior_consumers.reset_behavior_consumers()
    behavior_consumers._auto_init()
    yield behavior_consumers._catalog
    behavior_consumers.reset_behavior_consumers()


# A builder's body with no side stands with the heroes' guild, whose food taboos forbid its own side: the animals get theirs.
SIDES = {"wolf": "wild_beast_pack", "small_plant_eater": "wild_fauna"}


def _body(eid, species, x, y=2, stage=None):
    properties = {"species_id": species, **({"faction_id": SIDES[species]} if species in SIDES else {})}
    return (V2EntityBuilder(eid).kind(species).properties(properties).location(float(x), float(y))
            .identity(life_stage=stage, properties=properties).build())


def _state(*bodies, blocked=WALL, buildings=(), nodes=()):
    return AuthoritativeState(
        tick=0, seed=1, entities={b.id: b for b in bodies},
        regions={"r": RegionState(id="r", name="r", bounds=(0, 0, 10, 4))},
        blocked_tiles=set(blocked), buildings={b.id: b for b in buildings},
        building_tiles={(int(b.position[0]), int(b.position[1])): b.kind for b in buildings},
        resource_nodes={n.id: n for n in nodes},
    )


def _berries(x, eid=50):
    return ResourceNodeState(id=eid, kind="berry_thicket", position=(float(x), 2.0), yields_item="wild_berries",
                             remaining_charges=3, max_charges=8, required_ticks=8)


def _row(state, catalog, kind):
    return next(row for row in need_path_report(state, catalog) if row["kind"] == kind)


def test_walking_areas_are_split_by_a_wall_and_joined_by_a_gap():
    assert len(set(walking_areas(_state()).values())) == 2
    assert len(set(walking_areas(_state(blocked=WALL - {GAP})).values())) == 1
    assert walking_areas(AuthoritativeState(tick=0, seed=1)) == {}


@pytest.mark.parametrize("blocked, cut_off", [(WALL, 1), (WALL - {GAP}, 0)])
def test_a_food_node_behind_a_wall_is_no_food_until_the_wall_opens(catalog, blocked, cut_off):
    row = _row(_state(_body(1, "human", 2), blocked=blocked, nodes=[_berries(8)]), catalog, "human")
    assert row["cut_off"] == cut_off and row["hunger_path"] is True
    assert row["advisory"] == (f"{NO_FOOD}; {NO_PAIR}" if cut_off else NO_PAIR)


@pytest.mark.parametrize("blocked, cut_off", [(WALL, 1), (WALL - {GAP}, 0)])
def test_an_inn_behind_a_wall_is_no_food_until_the_wall_opens(catalog, blocked, cut_off):
    inn = BuildingState(id=9, kind="inn", position=(8, 2))
    row = _row(_state(_body(1, "human", 2), blocked=blocked, buildings=[inn]), catalog, "human")
    assert row["cut_off"] == cut_off and row["hunger_path"] is True


@pytest.mark.parametrize("blocked, cut_off", [(WALL, 1), (WALL - {GAP}, 0)])
def test_prey_behind_a_wall_is_no_food_until_the_wall_opens(catalog, blocked, cut_off):
    row = _row(_state(_body(1, "wolf", 2), _body(2, "small_plant_eater", 8), blocked=blocked), catalog, "wolf")
    assert row["cut_off"] == cut_off and row["hunger_path"] is True
    assert ("no inn, no food node and no prey" not in row["advisory"]) and (NO_FOOD in row["advisory"]) is bool(cut_off)


def test_an_inn_feeds_no_wolf(catalog):
    inn = BuildingState(id=9, kind="inn", position=(3, 2))
    row = _row(_state(_body(1, "wolf", 2), buildings=[inn]), catalog, "wolf")
    assert row["cut_off"] == 1 and NO_FOOD in row["advisory"]


def test_food_the_kind_cannot_eat_on_its_own_side_still_warns(catalog):
    row = _row(_state(_body(1, "wolf", 2), nodes=[_berries(3)]), catalog, "wolf")
    assert row["cut_off"] == 1 and row["hunger_path"] is False
    assert row["advisory"] == f"hungers but the world has no inn, no food node and no prey; {NO_FOOD}; {NO_PAIR}"


@pytest.mark.parametrize("others, blocked, pair", [
    ((), WALL, False),
    ((3,), WALL, True),
    ((8,), WALL, False),
    ((8,), WALL - {GAP}, True),
])
def test_a_breeding_kind_needs_two_bodies_in_one_area(catalog, others, blocked, pair):
    bodies = [_body(1, "human", 2)] + [_body(2 + i, "human", x) for i, x in enumerate(others)]
    row = _row(_state(*bodies, blocked=blocked), catalog, "human")
    assert row["pair"] is pair and (NO_PAIR in row["advisory"]) is not pair


@pytest.mark.parametrize("stage, pair", [(LifeStage.CHILD, True), (LifeStage.ELDER, False)])
def test_a_child_counts_for_a_pair_and_an_elder_does_not(catalog, stage, pair):
    state = _state(_body(1, "human", 2), _body(2, "human", 3, stage=stage))
    assert _row(state, catalog, "human")["pair"] is pair


def test_a_breeding_kind_with_no_living_body_has_no_pair(catalog):
    dead = dataclasses.replace(_body(1, "human", 2), combat=dataclasses.replace(_body(1, "human", 2).combat, alive=False))
    assert _row(_state(dead), catalog, "human")["pair"] is False


def test_a_kind_that_does_not_breed_is_never_asked_for_a_pair(catalog):
    row = _row(_state(_body(1, "undead", 2)), catalog, "undead")
    assert row["pair"] == "not_needed" and row["cut_off"] == 0 and row["advisory"] == ""


def test_the_report_leaves_the_state_as_it_was(catalog):
    state = _state(_body(1, "wolf", 2), _body(2, "small_plant_eater", 8), nodes=[_berries(3)])
    before = state.fingerprint()
    need_path_report(state, catalog)
    assert state.fingerprint() == before


def test_the_tool_runs_a_compiled_world(capsys):
    assert main(["frontier_living_world"]) == 0
    out = capsys.readouterr()
    rows = json.loads(out.out)["frontier_living_world"]
    assert isinstance(rows, list) and rows
    warned = [f"frontier_living_world: {row['kind']}: {row['advisory']}" for row in rows if row["advisory"]]
    assert [line for line in out.err.splitlines() if line.startswith("frontier_living_world: ")] == warned
