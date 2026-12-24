"""SURV-07 through the real kernel: a sleeper that hunger wakes and that has a way to food gets up and walks to it, lodged or resting rough; a lodger leaves its bed and comes back."""
from dataclasses import replace

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.service_refusals import ServiceRefusal
from src.core.state import BuildingState, ResourceNodeState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.known_places import with_known_places
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel

BUSH = ResourceNodeState(id=1, kind="berry_thicket", position=(9.0, 16.0), yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)
PRESSING = 70.0
MILD = 20.0
TICKS = 300
LODGERS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them


def _sleeper(species: str, *, lodges: bool):
    body = hero(1, REACH[0], debt=40.0, gold=100, project=lodges)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity)
    if lodges:
        return body
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=REACH[0], status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "reason": "REST_IN_PLACE"}),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _staged(species: str, *, lodges: bool, hunger: float, food: bool, bed: str = "inn", rested: bool = False):
    """The body asleep (lodged at an inn or a home, or rough on open ground), one known berry bush six tiles away when `food`, then `hunger` set (and the debt cleared when `rested`).
    The inn has just refused this body a meal (a place refusal it remembers), so its bed is a way and its table is not: eating means getting up."""
    place = BuildingState(id=INN_ID, kind=bed, position=INN_AT, functional=lodges, beds=1)
    body = _sleeper(species, lodges=lodges)
    body = replace(body, navigation=replace(body.navigation, service_refusals=(ServiceRefusal("EAT", INN_ID, 1, "INSUFFICIENT_GOLD"),)))
    if food:
        body = with_known_places(body, [KnownPlace("node:1", BUSH.kind, BUSH.position, 1, PlaceSign(food_visible=True))], 8)
    k = kernel([body], beds=1, extra_buildings={INN_ID: place})
    try:
        object.__setattr__(k.state, "resource_nodes", {BUSH.id: BUSH} if food else {})
        for _ in range(5):
            if not lodges or k.state.entities[1].navigation.lodged_in == INN_ID:
                break
            k.tick_once()
        state = k.state
    finally:
        k.shutdown()
    body = state.entities[1]
    biological = replace(body.biological, hunger=hunger, sleep_debt=0.0 if rested else body.biological.sleep_debt)
    return replace(state, entities={1: replace(body, biological=biological)})


def _row(state):
    e = state.entities[1]
    project = e.strategic.projects.get("p1")
    return (e.navigation.lodged_in, e.navigation.position, e.biological.hunger, e.biological.sleep_debt, e.task.payload.get("action"),
            None if project is None else project.status)


def _completions(trace) -> int:
    done = [row[5] == ProjectStatus.COMPLETED for row in trace]
    return sum(1 for i, is_done in enumerate(done) if is_done and (i == 0 or not done[i - 1]))


def _run(species: str, *, lodges: bool, bed: str = "inn", control_hunger: float = MILD, control_food: bool = True, control_rested: bool = False):
    def check_setup(state, arm):
        e = state.entities[1]
        tired = e.biological.sleep_debt > 10.0 or (arm == "control" and control_rested)
        return e.task.payload.get("action") == "REST" and (e.navigation.lodged_in == INN_ID) == lodges and tired

    return run_with_control(lambda: _staged(species, lodges=lodges, bed=bed, hunger=PRESSING, food=True), ticks=TICKS, observe=_row, trace=_row,
                            stage_treatment=lambda state: state,
                            stage_control=lambda _: _staged(species, lodges=lodges, bed=bed, hunger=control_hunger, food=control_food, rested=control_rested),
                            check_setup=check_setup)


def _assert_got_up_and_ate(trace):
    left = next((i for i, row in enumerate(trace) if row[1] != trace[0][1]), None)
    assert left is not None, f"it never got up: {trace[0]} {trace[-1]}"
    assert trace[left][0] is None and trace[left][4] not in ("REST", "SLEEP"), f"it walks asleep or lodged: {trace[left]}"
    assert any(before[2] - after[2] > 5.0 and after[0] is None for before, after in zip(trace, trace[1:])), f"it never ate outside: {trace[-1]}"
    return left


@pytest.mark.parametrize("species", LODGERS)
def test_a_hungry_lodger_leaves_its_bed_eats_and_comes_back_to_finish_the_rest(species):
    run = _run(species, lodges=True)

    left = _assert_got_up_and_ate(run.treatment.trace)
    assert run.treatment.trace[left][3] > 10.0, "it left rested: the case proves nothing"
    assert any(row[0] == INN_ID for row in run.treatment.trace[left:]), f"it never went back to the bed: {run.treatment.trace[-1]}"
    assert _completions(run.treatment.trace) == 1
    assert all(row[0] == INN_ID for row in run.control.trace if row[5] == ProjectStatus.ACTIVE), "below the hunger onset it stays in bed"


def test_a_lodger_rested_before_it_leaves_to_eat_does_not_walk_back():
    run = _run("human", lodges=True, control_hunger=PRESSING, control_rested=True)

    left = _assert_got_up_and_ate(run.control.trace)
    assert all(row[0] != INN_ID for row in run.control.trace[left:]), "it walked back rested"


def test_a_hungry_lodger_in_a_home_gets_up_and_eats():
    run = _run("human", lodges=True, bed="home")

    _assert_got_up_and_ate(run.treatment.trace)


def test_a_hungry_rough_sleeper_gets_up_and_eats():
    run = _run("human", lodges=False)

    _assert_got_up_and_ate(run.treatment.trace)
    assert all(row[1] == run.control.trace[0][1] for row in run.control.trace if row[5] == ProjectStatus.ACTIVE), "below the hunger onset it sleeps where it is"


def test_a_hungry_lodger_with_no_known_food_keeps_its_bed_and_rests():
    run = _run("human", lodges=True, control_hunger=PRESSING, control_food=False)

    rows = [row for row in run.control.trace if row[5] == ProjectStatus.ACTIVE]
    assert rows and all(row[0] == INN_ID and row[4] == "REST" for row in rows), f"it left a bed with nowhere to go: {run.control.trace[-1]}"
