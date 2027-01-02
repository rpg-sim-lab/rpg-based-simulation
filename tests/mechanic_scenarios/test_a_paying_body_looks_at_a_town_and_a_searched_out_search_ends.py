"""TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL, through the real kernel. A hungry body with coin in a forest remembers only a shop in a far town: it takes one look there, through
the shop, finds the inn beside it and eats, with goods to sell or without. And a hungry body in a small world with no inn ends its search with the last cell, and searches again when a mark has faded."""
from dataclasses import replace

import pytest

from src.ai.goals import GoalRegistry
from src.ai.goals.base import NeedAccess
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    ItemStack,
    RegionState,
    TaskComponent,
)
from src.core.strategic import SEARCH_TARGET_ID, GoalKind
from src.engine.known_places import building_sign, with_known_places
from src.engine.search_cells import area_tiers, cell_of
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import run_scenario
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

SHOP_ID, INN_ID = 12, 11
HUNGRY, COIN, MEAL = 70.0, 284, 5.0


def _body(at, goods: bool):
    body = hero(1, at, debt=0.0, gold=COIN, action=None, project=False)
    return replace(body, task=TaskComponent(), biological=replace(body.biological, hunger=HUNGRY),
                   inventory=InventoryComponent(gold=COIN, items=[ItemStack("iron_ore", 3)] if goods else []))


def _state(body, regions, buildings, size, known):
    state = AuthoritativeState(tick=1, seed=1, world_time=DAWN_WORLD_TIME, entities={1: body}, regions={r.id: r for r in regions}, buildings=buildings, next_entity_id=2,
                               next_node_id=1000, terrain={(x, y): "plain" for x in range(size[0]) for y in range(size[1])})
    places = [KnownPlace(f"building:{b.id}", b.kind, b.position, 1, building_sign(state, b, perception_settings())) for b in known]
    return replace(state, entities={1: with_known_places(body, places, 8)}) if places else state


def _target(body):
    project = body.strategic.projects.get(body.strategic.current_project_id or "")
    step = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
    goal = None if project is None else str(getattr(project.kind, "value", project.kind))
    return goal, None if step is None else step.target, None if step is None or step.target_position is None else tuple(step.target_position)


def _row(state):
    body = state.entities[1]
    return (state.tick, tuple(body.navigation.position), body.biological.hunger, _target(body), dict(body.cognition.memory.spatial.swept_cells))


SHOP_AT, INN_AT, FOREST_START = (80.0, 20.0), (86.0, 24.0), (10.0, 20.0)


@pytest.mark.parametrize("goods", [True, False], ids=["goods", "no_goods"])
def test_a_paying_body_takes_a_look_at_the_far_town_it_knows_and_eats(goods):
    shop = BuildingState(id=SHOP_ID, kind="shop", position=SHOP_AT, functional=True, inventory=InventoryComponent(gold=100))
    inn = BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, beds=2)
    regions = [RegionState(id="a", name="A", kind="forest", bounds=(0, 0, 69, 39), hazard_level=0.0),
               RegionState(id="t", name="T", kind="town", bounds=(70, 0, 99, 39), hazard_level=0.0)]
    state = _state(_body(FOREST_START, goods), regions, {SHOP_ID: shop, INN_ID: inn}, (100, 40), [shop])
    trace = run_scenario(state, ticks=450, observe=_row, trace=_row, until=lambda s: s.entities[1].biological.hunger < HUNGRY - MEAL).trace
    assert trace[-1][2] < HUNGRY - MEAL, f"it never ate: {trace[-1][:4]}"
    start = next(r for r in trace if r[3][2] == SHOP_AT)
    forest = sum(1 for cell in start[4] if cell[0] * perception_settings().search_cell_tiles < 70)
    assert forest <= perception_settings().search_look_wait_cells, f"the walk to town began at tick {start[0]} after {forest} forest cells"


def test_a_search_ends_with_the_last_cell_and_opens_again_when_a_mark_fades():
    region = RegionState(id="a", name="A", kind="forest", bounds=(0, 0, 15, 15), hazard_level=0.0)
    state = _state(_body((2.0, 2.0), False), [region], {}, (16, 16), [])
    cells = set().union(*(c for c, _ in area_tiers(state, state.entities[1], perception_settings())))
    trace = run_scenario(state, ticks=500, observe=_row, trace=_row).trace
    done = next((i for i, r in enumerate(trace) if cells <= set(r[4])), None)
    assert done is not None, f"cells never all swept: {trace[-1]}"
    after = trace[done + 30:]
    assert after and all(r[3][1] != SEARCH_TARGET_ID for r in after), f"the search stayed after the last cell: {after[0][:4]}"
    final = run_scenario(state, ticks=done + 60, observe=lambda s: s).observed
    bids = GoalRegistry.get_all_scores(final.entities[1], final)
    hunger = next(g for g in bids if g.kind == GoalKind.HUNGER)
    assert hunger.no_open_step and hunger.need_access is NeedAccess.NO_WAY_FOUND
    assert all(g.target_id is None and g.target_pos is None for g in bids), "it stands only because no goal offers it anything to do"

    swept = state.entities[1]
    spatial = swept.cognition.memory.spatial
    forget = perception_settings().search_cell_forget_ticks
    marks = {cell: 1 for cell in cells}
    marks[cell_of((12.0, 12.0), perception_settings().search_cell_tiles)] = 40 - forget   # one mark fades at tick 40
    swept = replace(swept, cognition=replace(swept.cognition, memory=replace(swept.cognition.memory, spatial=replace(spatial, swept_cells=marks))))
    trace = run_scenario(replace(state, entities={1: swept}), ticks=100, observe=_row, trace=_row).trace
    assert all(r[3][1] != SEARCH_TARGET_ID for r in trace if r[0] < 40), "it searched with every cell swept"
    assert any(r[3][1] == SEARCH_TARGET_ID for r in trace if r[0] >= 40), f"the search never opened again: {trace[-1][:4]}"
