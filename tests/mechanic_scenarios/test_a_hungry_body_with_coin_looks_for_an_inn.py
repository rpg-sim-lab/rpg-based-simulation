"""TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD, through the real kernel: a hungry body that holds the price of a meal and knows a workplace and no inn
looks for one, finds it and eats; it starts no shift. The control differs in the coin only: the same body with none works its shift and is paid."""
from dataclasses import replace

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    RegionState,
    TaskComponent,
)
from src.engine.known_places import with_known_places
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.service_admission import admits
from src.engine.service_prices import EAT_PRICE_GOLD
from src.engine.work_shift import WAGE_GOLD
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

HALL_ID, INN_ID = 10, 11
HALL_AT, INN_AT = (10.0, 10.0), (28.0, 10.0)  # the inn is out of sight of the start and inside the area the body searches
START = (9.0, 10.0)
HUNGRY = 70.0  # past the line where a hungry body acts on it, far below starving
TICKS = 280  # one shift (200 ticks) and the decisions before it


def _world(species: str, gold: int) -> AuthoritativeState:
    body = hero(1, START, debt=0.0, gold=gold, action=None, project=False)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity, task=TaskComponent(), biological=replace(body.biological, hunger=HUNGRY))
    body = with_known_places(body, [KnownPlace(f"building:{HALL_ID}", "blacksmith", HALL_AT, 1, PlaceSign(open=True, work_offered=True))], 8)
    buildings = {HALL_ID: BuildingState(id=HALL_ID, kind="blacksmith", position=HALL_AT, functional=True, hires_for_pay=True, inventory=InventoryComponent(gold=100)),
                 INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True)}
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 39, 29), hazard_level=0.0)  # not a settlement: nobody starts knowing its buildings
    return AuthoritativeState(tick=1, seed=1, world_time=DAWN_WORLD_TIME, entities={1: body}, regions={"r1": region}, buildings=buildings, next_entity_id=2,
                              next_node_id=1000, terrain={(x, y): "plain" for x in range(40) for y in range(30)})


def _row(state):
    body = state.entities[1]
    action = "WORK" if body.action is not None and body.action.action == "paid_shift" else body.task.payload.get("action")
    return (body.biological.hunger, body.inventory.gold, action,f"building:{INN_ID}" in body.cognition.memory.spatial.known_places)


def _first_meal(trace):
    return next((i for i in range(1, len(trace)) if trace[i - 1][0] - trace[i][0] > 5.0), None)


@pytest.mark.parametrize("species", ["human", "goblin"])  # two kinds that keep coin and use an inn
def test_a_hungry_body_with_the_price_of_a_meal_looks_for_an_inn_and_eats_and_without_it_works(species):
    def check_setup(state, arm):
        body = state.entities[1]
        x, y = body.navigation.position
        assert abs(x - INN_AT[0]) + abs(y - INN_AT[1]) > DEFAULT_RADIUS, "the inn is out of sight"
        assert list(body.cognition.memory.spatial.known_places) == [f"building:{HALL_ID}"], "it knows the workplace only"
        assert not (state.resource_nodes or state.corpses or state.ground_items or body.inventory.items), "no other food"
        assert body.biological.hunger == HUNGRY
        assert body.inventory.gold == (EAT_PRICE_GOLD if arm == "treatment" else 0)
        assert admits(replace(body, inventory=replace(body.inventory, gold=EAT_PRICE_GOLD)), "EAT"), "the inn serves this kind"
        return True

    run = run_with_control(lambda: _world(species, EAT_PRICE_GOLD), ticks=TICKS, observe=_row, trace=_row, stage_treatment=lambda state: state,
                           stage_control=lambda _: _world(species, 0), check_setup=check_setup)

    trace = run.treatment.trace
    meal = _first_meal(trace)
    assert meal is not None, f"it never ate: {trace[-1]}"
    assert trace[meal][3], "it ate at the inn it found"
    assert trace[meal][1] == 0 and trace[meal - 1][1] <= EAT_PRICE_GOLD, f"the meal cost its price: {trace[meal - 1]} {trace[meal]}"
    assert not any(row[2] == "WORK" for row in trace[:meal + 1]), "it started a shift while it could pay"

    control = run.control.trace
    assert any(row[2] == "WORK" for row in control), f"without the coin it works: {control[-1]}"
    assert max(row[1] for row in control) == WAGE_GOLD, f"the shift is paid: {control[-1]}"
