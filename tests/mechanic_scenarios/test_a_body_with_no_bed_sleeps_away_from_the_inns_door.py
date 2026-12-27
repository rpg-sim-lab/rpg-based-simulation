"""TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR, through the real kernel: a tired or hurt body with no usable bed rests on a tile that is no door tile, and the inn's door stays
free for a body that can pay (divergence 2.319)."""
from dataclasses import replace

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import AuthoritativeState, BuildingState, RegionState, TaskComponent
from src.engine.known_places import with_known_places
from src.engine.service_prices import REST_PRICE_GOLD
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero

PLACE_ID = f"building:{INN_ID}"
TIRED = 75.0  # past the point where the sleep pull outranks ordinary goals, below the collapse line
LODGERS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them and refuses them for want of it
TICKS = 200
HURT_HP = 20  # of 100: the recover pull outranks ordinary goals
DOORS = REACH
FAR_FROM_ALL = (40.0, 20.0)
REFUSED = "NO_BED_FREE"
COLLAPSE_DEBT = 98.0


def _of_species(body, species: str):
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    return replace(body, kind=species, identity=identity)


def _body(eid, at, species="human", *, gold=0, debt=TIRED, hp=100, action=None, told=True):
    body = _of_species(hero(eid, at, debt=debt, gold=gold, action=None, project=False), species)
    task = TaskComponent() if action is None else TaskComponent(work_kind="ENTITY_ACT", payload={"action": action})
    body = replace(body, task=task, combat=replace(body.combat, hp=hp), biological=replace(body.biological, hunger=0.0))
    return with_known_places(body, [KnownPlace(PLACE_ID, "inn", INN_AT, 1, PlaceSign(serves=("EAT", "REST")))], 8) if told else body


def _world(*bodies, beds=2, blocked=()) -> AuthoritativeState:
    buildings = {INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, beds=beds)}
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)  # not a settlement: nobody starts knowing its buildings
    return AuthoritativeState(tick=1, seed=1, entities={b.id: b for b in bodies}, regions={"r1": region}, buildings=buildings, next_entity_id=len(bodies) + 1,
                              next_node_id=1000, terrain={(x, y): "plain" for x in range(60) for y in range(30)}, blocked_tiles=set(blocked))


def _tile(body):
    return (float(body.navigation.position[0]), float(body.navigation.position[1]))


def _row(state):
    """Per body: (tile, held action, lodged_in, last failure reason, sleep debt)."""
    return {i: (_tile(e), (e.task.payload or {}).get("action"), e.navigation.lodged_in, e.navigation.last_failure_reason, e.biological.sleep_debt) for i, e in state.entities.items()}


def _run(treatment, control, *, ticks=TICKS):
    return run_with_control(treatment, ticks=ticks, observe=_row, trace=_row, stage_treatment=lambda state: state, stage_control=lambda _: control(),
                            check_setup=lambda state, arm: all(e.strategic.current_project_id in (None, "") for e in state.entities.values()))


def _refusals(trace, eid):
    """Distinct refused REST attempts: the failure reason appearing after a tick without it."""
    reasons = [row[eid][3] == REFUSED for row in trace]
    return sum(1 for before, after in zip([False, *reasons], reasons) if after and not before)


def _first_sleep(trace, eid):
    return next((row[eid] for row in trace if row[eid][1] in ("REST", "SLEEP")), None)


def _assert_slept_off_the_door(trace, eid):
    slept = _first_sleep(trace, eid)
    assert slept is not None, f"body {eid} never slept: {trace[-1][eid]}"
    assert slept[0] not in DOORS, f"body {eid} slept on a door tile: {slept}"
    assert not any(row[eid][0] in DOORS and row[eid][1] in ("REST", "SLEEP") for row in trace), f"body {eid} held a sleep on a door"
    assert all(row[eid][4] < COLLAPSE_DEBT for row in trace), f"body {eid} reached the collapse line"
    assert _refusals(trace, eid) <= 1, f"body {eid} was refused {_refusals(trace, eid)} times"


@pytest.mark.parametrize("species", LODGERS)
def test_a_broke_tired_body_on_the_door_sleeps_on_another_tile(species):
    run = _run(lambda: _world(_body(1, DOORS[0], species)), lambda: _world(_body(1, DOORS[0], species, gold=5 * REST_PRICE_GOLD)))

    _assert_slept_off_the_door(run.treatment.trace, 1)
    assert any(row[1][2] == INN_ID for row in run.control.trace), f"control: with coin and a free bed it lodges: {run.control.trace[-1]}"


def _crowd(*, paid: bool):
    broke = [_body(i + 1, at) for i, at in enumerate((*DOORS, (8.0, 10.0)))]
    last = _body(6, (10.0, 14.0), gold=5 * REST_PRICE_GOLD if paid else 0)
    return _world(*broke, last)


def test_six_broke_tired_bodies_leave_the_doors_and_a_body_with_coin_gets_a_bed():
    run = _run(lambda: _crowd(paid=True), lambda: _crowd(paid=False))

    for eid in range(1, 6):
        _assert_slept_off_the_door(run.treatment.trace, eid)
    assert any(row[6][2] == INN_ID for row in run.treatment.trace), f"the body with coin never got a bed: {run.treatment.trace[-1][6]}"
    assert not any(row[6][2] == INN_ID for row in run.control.trace), "control: with no coin it gets none"
    _assert_slept_off_the_door(run.control.trace, 6)


def test_the_chosen_tile_taken_on_the_way_is_given_up_for_another():
    first = (10.0, 7.0)  # the nearest tile two from every door, from the north door (10, 9)
    taker = lambda: _body(2, first, "wolf", debt=0.0, told=False)
    run = _run(lambda: _world(_body(1, DOORS[1]), taker()), lambda: _world(_body(1, DOORS[1])))

    _assert_slept_off_the_door(run.treatment.trace, 1)
    _assert_slept_off_the_door(run.control.trace, 1)


@pytest.mark.parametrize("species", LODGERS)
def test_a_hurt_body_with_no_usable_bed_ends_off_the_door_and_stays(species):
    run = _run(lambda: _world(_body(1, DOORS[0], species, debt=0.0, hp=HURT_HP)), lambda: _world(_body(1, DOORS[0], species, debt=0.0, hp=HURT_HP, gold=5 * REST_PRICE_GOLD)))

    trace = run.treatment.trace
    tail = [row[1][0] for row in trace[-50:]]
    assert tail[-1] not in DOORS, f"it stayed on a door: {trace[-1]}"
    assert len(set(tail)) == 1, f"it did not stay where it rests: {sorted(set(tail))}"
    assert _refusals(trace, 1) <= 1
    assert any(row[1][2] == INN_ID or row[1][0] in DOORS for row in run.control.trace[-50:]), f"control: with coin it uses the inn: {run.control.trace[-1]}"


def test_a_body_asleep_on_a_door_is_not_walked_away_and_does_not_lie_down_there_again():
    run = _run(lambda: _world(_body(1, DOORS[0], debt=20.0, action="SLEEP")), lambda: _world(_body(1, FAR_FROM_ALL, debt=20.0, action="SLEEP")), ticks=1200)

    trace = run.treatment.trace
    woke = next((i for i, row in enumerate(trace) if row[1][1] not in ("REST", "SLEEP")), None)
    assert woke is not None and woke > 0, f"it never woke: {trace[-1]}"
    assert all(row[1][0] == DOORS[0] for row in trace[:woke]), "walked away while asleep"
    assert not any(row[1][0] in DOORS and row[1][1] in ("REST", "SLEEP") for row in trace[woke:]), "it lay down on a door again"


def test_a_tired_body_far_from_any_building_sleeps_where_it_stands():
    run = _run(lambda: _world(_body(1, FAR_FROM_ALL, told=False)), lambda: _world(_body(1, DOORS[0])))

    slept = _first_sleep(run.treatment.trace, 1)
    assert slept is not None and slept[0] == FAR_FROM_ALL, f"it walked before it slept: {slept}"
    moved = _first_sleep(run.control.trace, 1)
    assert moved is not None and moved[0] != DOORS[0], f"control: on a door it walks first: {moved}"


def test_a_wild_animal_beside_an_inn_is_not_refused_and_moves_only_for_the_clearance():
    run = _run(lambda: _world(_body(1, DOORS[0], "wolf", told=False)), lambda: _world(_body(1, FAR_FROM_ALL, "wolf", told=False)))

    assert _refusals(run.treatment.trace, 1) == 0
    _assert_slept_off_the_door(run.treatment.trace, 1)
    assert _first_sleep(run.control.trace, 1)[0] == FAR_FROM_ALL
