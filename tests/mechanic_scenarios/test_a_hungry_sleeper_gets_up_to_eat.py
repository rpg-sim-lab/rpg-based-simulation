"""SURV-07 through the real kernel: a sleeper that hunger wakes and that has a way to food gets up and walks to it, lodged at an inn or a home or resting rough."""
from dataclasses import replace

import pytest

from src.ai.goals.base import GoalRegistry
from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import BuildingState, ResourceNodeState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.interruption import wakes_now
from src.engine.known_places import with_known_places
from src.engine.service_prices import REST_PRICE_GOLD
from tests.meal_values import EAT_PRICE_GOLD
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from src.systems.strategic_systems.intelligence import _rank_tier5_candidates
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel

BUSH = ResourceNodeState(id=1, kind="berry_thicket", position=(9.0, 16.0), yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)
PRESSING = 70.0
TIRED = 90.0  # a debt at which rest outranks a search for food
MILD = 20.0
TICKS = 300
LODGERS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them


def _sleeper(species: str, *, lodges: bool):
    body = hero(1, REACH[0], debt=40.0, gold=REST_PRICE_GOLD if lodges else 0, project=lodges)  # rough: no gold, so no bought meal
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity)
    if lodges:
        return body
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=REACH[0], status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "reason": "REST_IN_PLACE"}),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _staged(species: str, *, lodges: bool, hunger: float, food: bool, bed: str = "inn", debt: float = 40.0, gold: int | None = None):
    """The body asleep (lodged at an inn or a home, or rough on open ground), one known berry bush six tiles away when `food`, then `hunger` set.
    The body has exactly the price of a bed, so after paying for an inn bed it cannot buy a meal there: eating means walking to food."""
    place = BuildingState(id=INN_ID, kind=bed, position=INN_AT, functional=lodges, beds=1)
    body = _sleeper(species, lodges=lodges)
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
    biological = replace(body.biological, hunger=hunger, sleep_debt=max(body.biological.sleep_debt, debt))
    inventory = body.inventory if gold is None else replace(body.inventory, gold=gold)  # the purse after the bed is paid for
    return replace(state, entities={1: replace(body, biological=biological, inventory=inventory)})


def _row(state):
    e = state.entities[1]
    project = e.strategic.projects.get("p1")
    return (e.navigation.lodged_in, e.navigation.position, e.biological.hunger, e.biological.sleep_debt, e.task.payload.get("action"),
            None if project is None else project.status)


def _run(species: str, *, lodges: bool, bed: str = "inn", control_hunger: float = MILD, control_food: bool = True):
    def check_setup(state, arm):
        e = state.entities[1]
        paid = not (lodges and bed == "inn") or e.inventory.gold == 0
        return e.task.payload.get("action") == "REST" and (e.navigation.lodged_in == INN_ID) == lodges and e.biological.sleep_debt > 10.0 and paid

    return run_with_control(lambda: _staged(species, lodges=lodges, bed=bed, hunger=PRESSING, food=True), ticks=TICKS, observe=_row, trace=_row,
                            stage_treatment=lambda state: state,
                            stage_control=lambda _: _staged(species, lodges=lodges, bed=bed, hunger=control_hunger, food=control_food),
                            check_setup=check_setup)


def _assert_got_up_and_ate_at_the_bush(trace):
    left = next((i for i, row in enumerate(trace) if row[1] != trace[0][1]), None)
    assert left is not None, f"it never got up: {trace[0]} {trace[-1]}"
    assert trace[left][0] is None and trace[left][4] not in ("REST", "SLEEP"), f"it walks asleep or lodged: {trace[left]}"
    meals = [after for before, after in zip(trace, trace[1:]) if before[2] - after[2] > 5.0]
    assert meals, f"it never ate: {trace[-1]}"
    assert max(abs(meals[0][1][0] - BUSH.position[0]), abs(meals[0][1][1] - BUSH.position[1])) <= 1, f"it did not eat at the bush: {meals[0]}"


def _assert_stays_in_bed(trace):
    resting = [row for row in trace if row[5] == ProjectStatus.ACTIVE]
    assert resting and all(row[0] == INN_ID for row in resting), f"below the hunger onset it stays in bed: {trace[-1]}"


@pytest.mark.parametrize("species", LODGERS)
def test_a_hungry_inn_lodger_gets_up_and_eats(species):
    run = _run(species, lodges=True)

    _assert_got_up_and_ate_at_the_bush(run.treatment.trace)
    _assert_stays_in_bed(run.control.trace)


@pytest.mark.parametrize("species", LODGERS)
def test_a_hungry_lodger_in_a_home_gets_up_and_eats(species):
    run = _run(species, lodges=True, bed="home")

    _assert_got_up_and_ate_at_the_bush(run.treatment.trace)
    _assert_stays_in_bed(run.control.trace)


def test_a_hungry_rough_sleeper_gets_up_and_eats():
    run = _run("human", lodges=False)

    _assert_got_up_and_ate_at_the_bush(run.treatment.trace)
    resting = [row for row in run.control.trace if row[5] == ProjectStatus.ACTIVE]
    assert resting and all(row[1] == run.control.trace[0][1] for row in resting), "below the hunger onset it sleeps where it is"


@pytest.mark.parametrize("species", LODGERS)
def test_a_hungry_lodger_with_no_known_food_and_no_gold_keeps_its_bed_and_rests(species):
    run = _run(species, lodges=True, control_hunger=PRESSING, control_food=False)

    rows = [row for row in run.control.trace if row[5] == ProjectStatus.ACTIVE]
    assert rows and all(row[0] == INN_ID and row[4] == "REST" for row in rows), f"it left a bed with nowhere to go: {run.control.trace[-1]}"


ERRAND_AT = (REACH[0][0], REACH[0][1] + 30.0)
SIDE_BUSH = ResourceNodeState(id=1, kind="berry_thicket", position=(REACH[0][0] + 6.0, REACH[0][1]), yields_item="wild_berries", remaining_charges=5,
                              max_charges=5, required_ticks=2)  # off the errand's way, so walking to it is not walking the errand


def _collapsed(species: str, *, food: bool):
    """A body asleep from a collapse just under the line, on open ground, with a pressing hunger, no gold, and an unfinished errand thirty tiles away."""
    body = _sleeper(species, lodges=False)
    errand = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target="errand", target_position=ERRAND_AT, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.GUILD, status=ProjectStatus.ACTIVE, objectives=[errand], active_objective_id="o1")
    body = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}),
                   biological=replace(body.biological, sleep_debt=COLLAPSE_LINE - 1.0, hunger=PRESSING), inventory=replace(body.inventory, gold=0),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    if food:
        body = with_known_places(body, [KnownPlace("node:1", SIDE_BUSH.kind, SIDE_BUSH.position, 1, PlaceSign(food_visible=True))], 8)
    k = kernel([body], extra_buildings={INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=False, beds=1)})
    try:
        object.__setattr__(k.state, "resource_nodes", {SIDE_BUSH.id: SIDE_BUSH} if food else {})
        return k.state
    finally:
        k.shutdown()


@pytest.mark.parametrize("species", LODGERS)
def test_a_collapsed_body_with_no_way_to_food_sleeps_on(species):
    def check_setup(state, arm):
        e = state.entities[1]
        return e.task.payload.get("action") == "SLEEP" and e.biological.sleep_debt < COLLAPSE_LINE and e.inventory.gold == 0 and e.navigation.lodged_in is None

    run = run_with_control(lambda: _collapsed(species, food=False), ticks=TICKS, observe=_row, trace=_row, stage_treatment=lambda state: state,
                           stage_control=lambda _: _collapsed(species, food=True), check_setup=check_setup)

    trace = run.treatment.trace
    assert max(row[3] for row in trace) < COLLAPSE_LINE, f"it collapsed again: {next(row for row in trace if row[3] >= COLLAPSE_LINE)}"
    assert trace[-1][3] < COLLAPSE_LINE - 15.0, f"it did not sleep on: {trace[0]} {trace[-1]}"
    at_bush = [row for row in run.control.trace if max(abs(row[1][0] - SIDE_BUSH.position[0]), abs(row[1][1] - SIDE_BUSH.position[1])) <= 1]
    assert at_bush, f"with a known bush it does not get up and go: {run.control.trace[-1]}"


def _bed_row(state):
    e = state.entities[1]
    return (e.navigation.lodged_in, e.navigation.position, e.biological.sleep_debt, e.inventory.gold, dict(e.task.payload))


def _rest_wins(state, arm) -> bool:
    e = state.entities[1]
    ranked = _rank_tier5_candidates(e, state, GoalRegistry.get_all_scores(e, state))
    assert ranked[0].kind == GoalKind.FATIGUE, f"{arm}: rest must win the ranked list: {[(x.kind, x.utility) for x in ranked[:3]]}"
    return e.navigation.lodged_in == INN_ID


def _wake_row(state):
    e = state.entities[1]
    project = e.strategic.projects.get(e.strategic.current_project_id or "")
    resting = project is not None and str(getattr(project.kind, "value", project.kind)).lower() == "fatigue" and project.status == ProjectStatus.ACTIVE
    return wakes_now(e, state.tick), e.biological.hunger >= PRESSING, resting


def _bed_and_wake(state):
    return _bed_row(state), _wake_row(state)


def _rests_again_after_a_wake(trace):
    """On some tick the body is woken, and after that tick's pass it still has, or has again, an active rest project while its hunger is pressing."""
    return any(before[1][0] and after[1][1] and after[1][2] for before, after in zip(trace, trace[1:]))


@pytest.mark.parametrize("bed", ["inn", "home"])
def test_a_woken_lodger_that_picks_rest_again_sleeps_unbroken(bed):
    def staged(hunger):
        return _staged("human", lodges=True, bed=bed, hunger=hunger, food=False, debt=TIRED, gold=0)

    run = run_with_control(lambda: staged(PRESSING), ticks=100, observe=_bed_row, trace=_bed_and_wake, stage_treatment=lambda state: state,
                           stage_control=lambda _: staged(MILD), check_setup=_rest_wins)

    assert _rests_again_after_a_wake(run.treatment.trace), "no rest was kept or chosen again after a wake"
    treatment, control = [r[0] for r in run.treatment.trace], [r[0] for r in run.control.trace]
    assert treatment == control, next((a, b) for a, b in zip(treatment, control) if a != b)


@pytest.mark.parametrize("bed", ["inn", "home"])
def test_a_woken_lodger_with_gold_is_charged_only_when_it_lies_down_again(bed):
    purse = 3 * REST_PRICE_GOLD
    run = run_with_control(lambda: _staged("human", lodges=True, bed=bed, hunger=PRESSING, food=False, debt=TIRED, gold=purse), ticks=100, observe=_bed_row, trace=_bed_and_wake,
                           stage_treatment=lambda state: state,
                           stage_control=lambda _: _staged("human", lodges=True, bed=bed, hunger=MILD, food=False, debt=TIRED, gold=purse), check_setup=_rest_wins)

    assert _rests_again_after_a_wake(run.treatment.trace), "no rest was kept or chosen again after a wake"
    trace = [r[0] for r in run.treatment.trace]
    in_bed = [(a, b) for a, b in zip(trace, trace[1:]) if a[0] == INN_ID and b[0] == INN_ID and a[3] != b[3]]
    assert not in_bed, f"gold left the purse in bed: {in_bed[0]}"
    if bed == "home":   # no meal is sold at home: it stays where it lies and pays nothing more
        assert all(r[0] == INN_ID and r[3] == purse for r in trace), trace[-1]
    else:               # the inn is itself a way to food: up, one meal, one new bed
        hunger = [r[1][1] for r in run.treatment.trace]
        assert any(r[0] is None for r in trace) and hunger[0] and not hunger[-1], "it never got up and ate"
        assert trace[-1][3] == purse - EAT_PRICE_GOLD - REST_PRICE_GOLD and trace[-1][0] == INN_ID, trace[-1]
