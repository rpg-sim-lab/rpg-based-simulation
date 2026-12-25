"""TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES, through the real kernel: the sleep goal names only an inn the body remembers, a full inn is refused for a bed at the door (a recovering body too),
and a remembered inn that no longer stands is walked to and then forgotten."""
from dataclasses import replace

import pytest

from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.state import AuthoritativeState, BuildingState, RegionState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID
from src.engine.known_places import with_known_places
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.service_prices import REST_PRICE_GOLD
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero

PLACE_ID = f"building:{INN_ID}"
TIRED = 75.0  # past the point where the sleep pull outranks ordinary goals, below the collapse line
FAR = (INN_AT[0] + 28.0, INN_AT[1])  # within bed reach, out of sight
NEAR = (INN_AT[0] + 6.0, INN_AT[1])
LODGERS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them
TICKS = 150
HURT_HP = 20  # of 100: the recover pull outranks ordinary goals, and it does not heal past the recover line inside TICKS


def _of_species(body, species: str):
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    return replace(body, kind=species, identity=identity)


def _told(body):
    return with_known_places(body, [KnownPlace(PLACE_ID, "inn", INN_AT, 1, PlaceSign(serves=("EAT", "REST")))], 8)


def _world(species: str, at, *, told: bool, inn: bool = True, full: bool = False, debt: float = TIRED, hp: int = 100) -> AuthoritativeState:
    subject = _of_species(hero(1, at, debt=debt, gold=5 * REST_PRICE_GOLD, action=None, project=False), species)
    subject = replace(subject, combat=replace(subject.combat, hp=hp))
    subject = replace(subject, task=TaskComponent(), biological=replace(subject.biological, hunger=0.0))
    entities = {1: _told(subject) if told else subject}
    if full:
        sleeper = hero(2, REACH[0], debt=95.0)
        entities[2] = replace(sleeper, navigation=replace(sleeper.navigation, lodged_in=INN_ID))
    buildings = {INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, beds=1)} if inn else {}
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)  # not a settlement: nobody starts knowing its buildings
    return AuthoritativeState(tick=1, seed=1, entities=entities, regions={"r1": region}, buildings=buildings, next_entity_id=3, next_node_id=1000,
                              terrain={(x, y): "plain" for x in range(60) for y in range(30)})


def _row(state):
    e = state.entities[1]
    place = e.cognition.memory.spatial.known_places.get(PLACE_ID)
    project = e.strategic.projects.get(e.strategic.current_project_id or "")
    target = None if project is None else next((o.target for o in project.objectives if o.id == project.active_objective_id), None)
    x, y = e.navigation.position
    return (abs(x - INN_AT[0]) + abs(y - INN_AT[1]), place is not None, None if place is None else place.refusal_tick(RefusalPurpose.BED), target, e.navigation.lodged_in)


def _run(treatment, control, *, ticks=TICKS, debt=TIRED):
    def check_setup(state, arm):
        e = state.entities[1]
        x, y = e.navigation.position
        far_enough = max(abs(x - INN_AT[0]), abs(y - INN_AT[1])) > DEFAULT_RADIUS or x == NEAR[0]
        return far_enough and e.biological.sleep_debt == debt and e.strategic.current_project_id in (None, "")

    return run_with_control(treatment, ticks=ticks, observe=_row, trace=_row, stage_treatment=lambda state: state, stage_control=lambda _: control(), check_setup=check_setup)


def _named_the_inn(trace):
    return [row for row in trace if row[3] == str(INN_ID)]


@pytest.mark.parametrize("species", LODGERS)
def test_a_tired_body_walks_to_an_inn_it_knows_and_not_to_one_it_does_not(species):
    run = _run(lambda: _world(species, FAR, told=True), lambda: _world(species, FAR, told=False))

    assert _named_the_inn(run.treatment.trace), f"it never chose the inn it knows: {run.treatment.trace[-1]}"
    assert min(row[0] for row in run.treatment.trace) <= 1.0, f"it never got there: {run.treatment.trace[-1]}"
    unknown = [row for row in run.control.trace if not row[1]]
    assert unknown and not _named_the_inn(unknown), f"it chose an inn it did not know: {_named_the_inn(unknown)[:1]}"


def test_a_body_with_no_coin_never_chooses_the_inn_it_knows():
    run = _run(lambda: _world("human", FAR, told=True), lambda: _world("wolf", FAR, told=True))

    assert _named_the_inn(run.treatment.trace), "non-vacuity: a coin-keeping body in the same scene chooses it"
    assert not _named_the_inn(run.control.trace)


@pytest.mark.parametrize("species", LODGERS)
def test_a_full_inn_refuses_the_bed_at_the_door_and_is_not_walked_to_again(species):
    run = _run(lambda: _world(species, NEAR, told=True, full=True), lambda: _world(species, NEAR, told=True))

    trace = run.treatment.trace
    refused = next((i for i, row in enumerate(trace) if row[2] is not None), None)
    assert refused is not None and _named_the_inn(trace[:refused + 1]), f"it was never refused at the door: {trace[-1]}"
    # The door writes the refusal on the tick it is met; the errand ends on the body's next decision turn, so "again" is counted from the first tick the inn is no longer named.
    dropped = next((i for i in range(refused, len(trace)) if trace[i][3] != str(INN_ID)), None)
    assert dropped is not None, f"after the refusal the errand to the full inn never ended: {trace[-1]}"
    assert not _named_the_inn(trace[dropped:]), f"it walked for that bed again inside the window: {_named_the_inn(trace[dropped:])[:1]}"
    assert all(row[2] is None for row in run.control.trace) and any(row[4] == INN_ID for row in run.control.trace), f"with a free bed it takes it: {run.control.trace[-1]}"


@pytest.mark.parametrize("species", LODGERS)
def test_a_wounded_body_is_refused_at_a_full_inn_and_rests_where_it_stands(species):
    wounded = {"told": True, "debt": 0.0, "hp": HURT_HP}
    run = _run(lambda: _world(species, NEAR, full=True, **wounded), lambda: _world(species, NEAR, **wounded), debt=0.0)

    trace = run.treatment.trace
    refused = next((i for i, row in enumerate(trace) if row[2] is not None), None)
    assert refused is not None and _named_the_inn(trace[:refused + 1]), f"it never walked to the inn and was refused: {trace[-1]}"
    rests = next((i for i in range(refused, len(trace)) if trace[i][3] == REST_HERE_TARGET_ID), None)
    assert rests is not None, f"after the refusal it never rested where it stood: {trace[-1]}"
    assert not _named_the_inn(trace[rests:]), f"it chose the full inn again inside the window: {_named_the_inn(trace[rests:])[:1]}"
    control = run.control.trace
    assert all(row[2] is None for row in control) and _named_the_inn(control[-20:]), f"with a free bed it is not refused and stays at the inn: {control[-1]}"


@pytest.mark.parametrize("species", LODGERS)
def test_a_remembered_inn_that_is_gone_is_walked_to_then_forgotten(species):
    run = _run(lambda: _world(species, FAR, told=True, inn=False), lambda: _world(species, FAR, told=True))

    trace = run.treatment.trace
    forgot = next((i for i, row in enumerate(trace) if not row[1]), None)
    assert _named_the_inn(trace) and forgot is not None, f"it never set out, or never learned the inn is gone: {trace[-1]}"
    assert min(row[0] for row in trace[:forgot + 1]) <= DEFAULT_RADIUS, f"it forgot the inn from beyond sight: {trace[forgot]}"
    assert min(row[0] for row in trace) <= 1.0, f"it turned back before it reached the remembered spot: {trace[-1]}"
    assert not _named_the_inn(trace[-20:]), f"the walk to the gone inn never ended: {trace[-1]}"
    assert all(row[1] for row in run.control.trace), "a standing inn is never forgotten"
