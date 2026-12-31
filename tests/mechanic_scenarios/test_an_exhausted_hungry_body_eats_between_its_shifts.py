"""TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN, through the real kernel: an exhausted, starving, penniless body asleep from a collapse beside a workplace
works a shift. Once it is paid it holds the price of a meal, so it stops earning: it eats at an inn it knows before it works again, and with no inn anywhere it works one shift and does not fall back into shift after shift."""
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
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from src.engine.work_shift import WAGE_GOLD
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

HALL_ID, INN_ID = 10, 11
HALL_AT, INN_AT = (10.0, 10.0), (21.0, 10.0)  # the inn is twelve tiles from the start
START = (9.0, 10.0)
HUNGRY = 90.0
TICKS = 900  # room for several shifts (200 ticks each), so a second one would show


def _world(species: str, *, inn: bool, hires: bool = True) -> AuthoritativeState:
    body = hero(1, START, debt=COLLAPSE_LINE - 1.0, gold=0, action=None, project=False)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}),
                   biological=replace(body.biological, hunger=HUNGRY))
    known = [KnownPlace(f"building:{HALL_ID}", "blacksmith", HALL_AT, 1, PlaceSign(open=True, work_offered=hires))]
    if inn:
        known.append(KnownPlace(f"building:{INN_ID}", "inn", INN_AT, 1, PlaceSign(open=True)))
    body = with_known_places(body, known, 8)
    buildings = {HALL_ID: BuildingState(id=HALL_ID, kind="blacksmith", position=HALL_AT, functional=True, hires_for_pay=hires, inventory=InventoryComponent(gold=100))}
    if inn:
        buildings[INN_ID] = BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True)
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 39, 29), hazard_level=0.0)  # not a settlement: nobody starts knowing its buildings
    return AuthoritativeState(tick=1, seed=1, world_time=DAWN_WORLD_TIME, entities={1: body}, regions={"r1": region}, buildings=buildings, next_entity_id=2,
                              next_node_id=1000, terrain={(x, y): "plain" for x in range(40) for y in range(30)})


def _row(state):
    body = state.entities[1]
    payload = body.task.payload
    shift = body.action if body.action is not None and body.action.action == "paid_shift" else None  # at work: the record says so, the task is empty
    return (state.tick, "WORK" if shift else payload.get("action"), body.inventory.gold, body.biological.hunger, body.biological.sleep_debt, body.combat.hp,
            body.navigation.position, shift.since_tick if shift else None, body.combat.alive)


def _shifts(trace):
    return sorted({row[7] for row in trace if row[1] == "WORK"})


def _pays(trace):
    return [after[2] - before[2] for before, after in zip(trace, trace[1:]) if after[2] > before[2]]


def _meals(trace):
    return [after for before, after in zip(trace, trace[1:]) if before[3] - after[3] > 5.0]


def _changes(trace):
    """The rows where the act or the coin changes, up to the second shift: (tick, act, coin, hunger, debt, health, position)."""
    starts = _shifts(trace)
    until = starts[1] + 2 if len(starts) > 1 else trace[-1][0]
    return "".join(f"\n{(r[0], r[1], r[2], round(r[3], 1), round(r[4], 1), r[5], r[6])}" for q, r in zip(trace, trace[1:]) if r[0] <= until and (q[1], q[2]) != (r[1], r[2]))


def _check_setup(state, *, knows: set, inn: bool):
    body = state.entities[1]
    assert body.task.payload == {"action": "SLEEP", COLLAPSE_FLAG: True}, "it lies asleep from a collapse"
    assert body.biological.sleep_debt == COLLAPSE_LINE - 1.0 and body.biological.hunger == HUNGRY
    assert body.inventory.gold == 0 and body.combat.hp == body.combat.max_hp
    assert not (state.resource_nodes or state.corpses or state.ground_items or body.inventory.items), "no food on it or in the world"
    assert not body.strategic.projects, "it has no project"
    assert set(body.cognition.memory.spatial.known_places) == knows
    assert (INN_ID in state.buildings) == inn
    return True


def _assert_ate_at_the_inn(trace):
    meals = _meals(trace)
    assert meals, f"it never ate: {trace[-1]}"
    at = meals[0][6]
    assert max(abs(at[0] - INN_AT[0]), abs(at[1] - INN_AT[1])) <= 1, f"it did not eat at the inn: {meals[0]}"


@pytest.mark.parametrize("species", ["human", "goblin"])  # two kinds that keep coin and use an inn
def test_it_eats_at_the_inn_it_knows_before_it_works_again(species):
    hall, inn = f"building:{HALL_ID}", f"building:{INN_ID}"

    def check_setup(state, arm):
        assert state.buildings[HALL_ID].hires_for_pay == (arm == "treatment"), "only the treatment's hall offers work"
        return _check_setup(state, knows={hall, inn}, inn=True)

    run = run_with_control(lambda: _world(species, inn=True), ticks=TICKS, observe=_row, trace=_row, stage_treatment=lambda state: state,
                           stage_control=lambda _: _world(species, inn=True, hires=False), check_setup=check_setup)

    trace = run.treatment.trace
    _assert_ate_at_the_inn(trace)
    starts, meal_ticks = _shifts(trace), [row[0] for row in _meals(trace)]
    for first, second in zip(starts, starts[1:]):
        assert any(first < tick < second for tick in meal_ticks), f"no meal between the shifts at {first} and {second}, meals at {meal_ticks}{_changes(trace)}"
    assert _pays(trace) and set(_pays(trace)) == {WAGE_GOLD}, f"each pay is the wage: {_pays(trace)} {trace[-1]}"
    assert trace[-1][8] and trace[-1][5] > 0, f"it died: {trace[-1]}"
    assert trace[-1][3] < HUNGRY, f"it ends no less hungry than it began: {trace[-1]}"

    control = run.control.trace
    assert not _shifts(control) and not _pays(control), f"at a hall that does not hire it earns nothing: {_shifts(control)} {control[-1]}{_changes(control)}"
    assert not _meals(control), f"it has no coin, so no meal: {_meals(control)}{_changes(control)}"


def test_with_no_inn_anywhere_it_works_one_shift_and_not_another():
    hall, inn = f"building:{HALL_ID}", f"building:{INN_ID}"

    def check_setup(state, arm):
        return _check_setup(state, knows={hall} if arm == "treatment" else {hall, inn}, inn=arm == "control")

    run = run_with_control(lambda: _world("human", inn=False), ticks=TICKS, observe=_row, trace=_row, stage_treatment=lambda state: state,
                           stage_control=lambda _: _world("human", inn=True), check_setup=check_setup)

    trace = run.treatment.trace
    assert len(_shifts(trace)) == 1, f"shifts started at {_shifts(trace)}: {trace[-1]}"
    assert trace[-1][8], f"it died: {trace[-1]}"
    _assert_ate_at_the_inn(run.control.trace)
