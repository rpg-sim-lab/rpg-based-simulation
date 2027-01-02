"""TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL, through the real kernel: a hungry body with coin that knows a shop and no inn starts looking at dusk. A search it cannot
see to go on with ends, so it does not stand at the shop: it sleeps away from its door, searches again by day (or, once starving, in the dark), finds the inn and eats. Controls, each differing in one thing: the start is in the morning; the
body sees at night; the inn is known, and it walks there in the dark."""
from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.calendar import NIGHT_START_TICK, is_night
from src.core.cognition import KnownPlace
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    ItemStack,
    RegionState,
    TaskComponent,
)
from src.engine.known_places import building_sign, with_known_places
from src.engine.shop_sale import spare_quantity
from src.engine.sleep_debt import is_asleep
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import run_scenario
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

SHOP_ID, INN_ID = 12, 11  # the inn's id is the one `hero` names
START, SHOP_AT, INN_AT = (5.0, 10.0), (14.0, 10.0), (36.0, 34.0)
HUNGRY, TIRED, COIN = 70.0, 40.0, 284
DUSK = NIGHT_START_TICK - 30  # the body sets out by day and is at the shop when it grows dark
MEAL = 5.0


def _world(species: str, world_time: int, *, inn_known: bool = False) -> AuthoritativeState:
    body = hero(1, START, debt=TIRED, gold=COIN, action=None, project=False)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity, task=TaskComponent(), biological=replace(body.biological, hunger=HUNGRY),
                   inventory=InventoryComponent(gold=COIN, items=[ItemStack("iron_ore", 3)]))
    buildings = {SHOP_ID: BuildingState(id=SHOP_ID, kind="shop", position=SHOP_AT, functional=True, inventory=InventoryComponent(gold=100)),
                 INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, beds=2)}
    region = RegionState(id="r1", name="R", kind="town", bounds=(0, 0, 39, 39), hazard_level=0.0)
    state = AuthoritativeState(tick=1, seed=1, world_time=world_time, entities={1: body}, regions={"r1": region}, buildings=buildings, next_entity_id=2,
                               next_node_id=1000, terrain={(x, y): "plain" for x in range(40) for y in range(40)})
    known = [buildings[SHOP_ID]] + ([buildings[INN_ID]] if inn_known else [])
    places = [KnownPlace(f"building:{b.id}", b.kind, b.position, 1, building_sign(state, b, perception_settings())) for b in known]
    return replace(state, entities={1: with_known_places(body, places, 8)})


def _row(state: AuthoritativeState):
    body = state.entities[1]
    resting = is_asleep(body) or (body.task.payload or {}).get("action") in ("REST", "SLEEP")
    project = body.strategic.projects.get(body.strategic.current_project_id or "")
    goal = None if project is None else str(getattr(project.kind, "value", project.kind))
    return (state.world_time, tuple(body.navigation.position), resting, body.biological.hunger, goal)


def _run(state: AuthoritativeState, ticks: int):
    return run_scenario(state, ticks=ticks, observe=_row, trace=_row, until=lambda s: s.entities[1].biological.hunger < HUNGRY - MEAL).trace


def _longest_stand(trace) -> int:
    """The most ticks in a row the body was awake, not resting, on one tile for hunger: under a hunger goal. A body with no goal at all that is not yet tired may stand until sleep bids (rpg-designer, 2027-01-02: a known gap)."""
    longest = run = 0
    for before, row in zip(trace, trace[1:]):
        run = run + 1 if not row[2] and row[1] == before[1] and row[4] == "hunger" else 0
        longest = max(longest, run)
    return longest


def _ate(trace) -> bool:
    return trace[-1][3] < HUNGRY - MEAL


@pytest.mark.parametrize("species", ["human", "orc"])  # two kinds that keep coin and are blind in the dark
def test_a_search_that_cannot_see_ends_and_the_body_sleeps_and_eats_in_the_morning(species):
    state = _world(species, DUSK)
    assert spare_quantity(state.entities[1], "iron_ore") > 0, "it has goods a shop would buy"
    trace = _run(state, 2600)
    assert _ate(trace), f"it never ate: {trace[-1]}"
    # A meat eater at the starving line searches on in the dark by any one food it can make out; below the line it waits for the day.
    assert not is_night(trace[-1][0]) or any(r[3] >= perception_settings().search_night_hunger_line for r in trace), f"it ate in the night before it was starving: {trace[-1]}"
    assert _longest_stand(trace) <= 100, f"it stood {_longest_stand(trace)} ticks"
    night = [r for r in trace if is_night(r[0])]
    rested = [r for r in night if r[2]]
    assert rested, "it never slept or rested in the night"
    assert all(abs(r[1][0] - SHOP_AT[0]) + abs(r[1][1] - SHOP_AT[1]) > 1 for r in rested), "it rested at the shop's door"
    wakings = sum(1 for a, b in zip(night, night[1:]) if a[2] and not b[2])
    assert wakings <= 2, f"the closed search woke it {wakings} times"


@pytest.mark.parametrize("species", ["human", "orc"])
def test_the_same_start_in_the_morning_finds_the_inn_and_eats(species):
    trace = _run(_world(species, DAWN_WORLD_TIME), 1100)
    assert _ate(trace), f"it never ate: {trace[-1]}"
    assert _longest_stand(trace) <= 100


def test_a_body_that_sees_at_night_searches_on_and_eats_in_the_night():
    trace = _run(_world("goblin", DUSK), 1100)
    assert _ate(trace), f"it never ate: {trace[-1]}"
    assert is_night(trace[-1][0]), "it ate in the night"
    assert _longest_stand(trace) <= 100


def test_a_body_that_knows_the_inn_walks_there_in_the_dark():
    trace = _run(_world("human", NIGHT_START_TICK + 100, inn_known=True), 900)
    assert _ate(trace), f"it never ate: {trace[-1]}"
    assert is_night(trace[-1][0])
