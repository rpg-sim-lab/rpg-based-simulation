"""TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR, through the real kernel: a tired or hurt body with no usable bed rests on a tile that is no door tile, and the inn's door stays
free for a body that can pay (divergence 2.319)."""
from dataclasses import replace
from typing import Any, Callable, Optional

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EntityState,
    RegionState,
    TaskComponent,
)
from src.core.strategic import REST_SPOT_TARGET_ID
from src.engine.known_places import with_known_places
from src.engine.service_prices import REST_PRICE_GOLD
from tests.helpers.scenario import (
    ControlledRun,
    ScenarioRun,
    run_scenario,
    run_with_control,
)
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero

PLACE_ID = f"building:{INN_ID}"
TIRED = 75.0  # past the point where the sleep pull outranks ordinary goals, below the collapse line
NEAR_COLLAPSE = 92.0
LODGERS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them and refuses them for want of it
TICKS = 200
HURT_HP = 20  # of 100: the recover pull outranks ordinary goals
DOORS = REACH
FAR_FROM_ALL = (40.0, 20.0)
REFUSED = "NO_BED_FREE"
COLLAPSE_DEBT = 98.0

Tile = tuple[float, float]
Trace = tuple[Any, ...]


def _of_species(body: EntityState, species: str) -> EntityState:
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    return replace(body, kind=species, identity=identity)


def _body(eid: int, at: Tile, species: str = "human", *, gold: int = 0, debt: float = TIRED, hp: int = 100, action: Optional[str] = None, told: bool = True) -> EntityState:
    body = _of_species(hero(eid, at, debt=debt, gold=gold, action=None, project=False), species)
    task = TaskComponent() if action is None else TaskComponent(work_kind="ENTITY_ACT", payload={"action": action})
    body = replace(body, task=task, combat=replace(body.combat, hp=hp), biological=replace(body.biological, hunger=0.0))
    return with_known_places(body, [KnownPlace(PLACE_ID, "inn", INN_AT, 1, PlaceSign(serves=("EAT", "REST")))], 8) if told else body


def _world(*bodies: EntityState, beds: int = 2, blocked: tuple[tuple[int, int], ...] = ()) -> AuthoritativeState:
    buildings = {INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, beds=beds)}
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)  # not a settlement: nobody starts knowing its buildings
    return AuthoritativeState(tick=1, seed=1, entities={b.id: b for b in bodies}, regions={"r1": region}, buildings=buildings, next_entity_id=len(bodies) + 1,
                              next_node_id=1000, terrain={(x, y): "plain" for x in range(60) for y in range(30)}, blocked_tiles=set(blocked))


def _tile(body: EntityState) -> Tile:
    return (float(body.navigation.position[0]), float(body.navigation.position[1]))


def _row(state: AuthoritativeState) -> dict[int, tuple[Any, ...]]:
    """Per body: (tile, held action, lodged_in, last failure reason, sleep debt)."""
    return {i: (_tile(e), (e.task.payload or {}).get("action"), e.navigation.lodged_in, e.navigation.last_failure_reason, e.biological.sleep_debt) for i, e in state.entities.items()}


def _spot(state: AuthoritativeState, eid: int) -> Optional[Tile]:
    """The tile the body's current project walks to as its rest spot, or None."""
    strategic = state.entities[eid].strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    if project is None:
        return None
    return next(((float(o.target_position[0]), float(o.target_position[1])) for o in project.objectives
                 if o.id == project.active_objective_id and o.target == REST_SPOT_TARGET_ID and o.target_position), None)


def _run(treatment: Callable[[], AuthoritativeState], control: Callable[[], AuthoritativeState]) -> ControlledRun:
    return run_with_control(treatment, ticks=TICKS, observe=_row, trace=_row, stage_treatment=lambda state: state, stage_control=lambda _: control(),
                            check_setup=lambda state, arm: all(e.strategic.current_project_id in (None, "") for e in state.entities.values()))


def _refusals(trace: Trace, eid: int) -> int:
    """Distinct refused REST attempts: the failure reason appearing after a tick without it."""
    reasons = [row[eid][3] == REFUSED for row in trace]
    return sum(1 for before, after in zip([False, *reasons], reasons) if after and not before)


def _first_sleep(trace: Trace, eid: int) -> Optional[tuple[Any, ...]]:
    return next((row[eid] for row in trace if row[eid][1] in ("REST", "SLEEP")), None)


def _assert_slept_off_the_door(trace: Trace, eid: int) -> None:
    slept = _first_sleep(trace, eid)
    assert slept is not None, f"body {eid} never slept: {trace[-1][eid]}"
    assert slept[0] not in DOORS, f"body {eid} slept on a door tile: {slept}"
    assert not any(row[eid][0] in DOORS and row[eid][1] in ("REST", "SLEEP") for row in trace), f"body {eid} held a sleep on a door"
    assert _refusals(trace, eid) <= 1, f"body {eid} was refused {_refusals(trace, eid)} times"


@pytest.mark.parametrize("species", LODGERS)
def test_a_broke_tired_body_on_the_door_sleeps_on_another_tile(species: str) -> None:
    # Both kinds gain 0.05 debt a tick awake: from 92, a body kept awake all 200 ticks ends at 102, past the collapse line of 98.
    run = _run(lambda: _world(_body(1, DOORS[0], species, debt=NEAR_COLLAPSE)), lambda: _world(_body(1, DOORS[0], species, debt=NEAR_COLLAPSE, gold=5 * REST_PRICE_GOLD)))

    _assert_slept_off_the_door(run.treatment.trace, 1)
    assert all(row[1][4] < COLLAPSE_DEBT for row in run.treatment.trace), f"it reached the collapse line: {run.treatment.trace[-1]}"
    assert any(row[1][2] == INN_ID for row in run.control.trace), f"control: with coin and a free bed it lodges: {run.control.trace[-1]}"


def _crowd(*, paid: bool) -> AuthoritativeState:
    broke = [_body(i + 1, at) for i, at in enumerate((*DOORS, (8.0, 10.0)))]
    last = _body(6, (10.0, 14.0), gold=5 * REST_PRICE_GOLD if paid else 0)
    return _world(*broke, last)


def test_six_broke_tired_bodies_leave_the_doors_and_a_body_with_coin_gets_a_bed() -> None:
    run = _run(lambda: _crowd(paid=True), lambda: _crowd(paid=False))

    for eid in range(1, 6):
        _assert_slept_off_the_door(run.treatment.trace, eid)
    assert any(row[6][2] == INN_ID for row in run.treatment.trace), f"the body with coin never got a bed: {run.treatment.trace[-1][6]}"
    assert not any(row[6][2] == INN_ID for row in run.control.trace), "control: with no coin it gets none"
    _assert_slept_off_the_door(run.control.trace, 6)


def test_the_chosen_tile_taken_on_the_way_is_given_up_for_another() -> None:
    chosen = (10.0, 7.0)  # the nearest tile two from every door, from the north door (10, 9)
    walking = run_scenario(_world(_body(1, DOORS[1])), ticks=20, observe=_row, until=lambda state: _spot(state, 1) == chosen)
    assert walking.first_tick is not None, f"it never set off for {chosen}: {walking.observed[1]}"
    assert walking.observed[1][0] != chosen, "it was there before the tile could be taken"

    def taken(state: AuthoritativeState) -> AuthoritativeState:
        sleeper = _body(2, chosen, debt=50.0, action="SLEEP", told=False)  # asleep, so it holds the tile
        return replace(state, entities={**state.entities, 2: sleeper}, next_entity_id=3)

    treatment = run_scenario(walking.final_state, ticks=TICKS, observe=_row, trace=_row, stage=taken)
    control = run_scenario(walking.final_state, ticks=TICKS, observe=_row, trace=_row)

    slept = _first_sleep(control.trace, 1)
    assert slept is not None and slept[0] == chosen, f"control: with nobody there it sleeps on the chosen tile: {slept}"
    _assert_slept_off_the_door(treatment.trace, 1)
    row = next(row for row in treatment.trace if row[1][1] in ("REST", "SLEEP"))
    assert row[2][0] == chosen, f"the chosen tile was not held: {row[2]}"
    assert row[1][0] != chosen, f"it slept on the held tile: {row[1]}"


@pytest.mark.parametrize("species", LODGERS)
def test_a_hurt_body_with_no_usable_bed_ends_off_the_door_and_stays(species: str) -> None:
    run = _run(lambda: _world(_body(1, DOORS[0], species, debt=0.0, hp=HURT_HP)), lambda: _world(_body(1, DOORS[0], species, debt=0.0, hp=HURT_HP, gold=5 * REST_PRICE_GOLD)))

    trace = run.treatment.trace
    tail = [row[1][0] for row in trace[-50:]]
    assert tail[-1] not in DOORS, f"it stayed on a door: {trace[-1]}"
    assert len(set(tail)) == 1, f"it did not stay where it rests: {sorted(set(tail))}"
    assert _refusals(trace, 1) <= 1
    assert any(row[1][2] == INN_ID or row[1][0] in (INN_AT, *DOORS) for row in run.control.trace[-50:]), f"control: with coin it uses the inn: {run.control.trace[-1]}"


def test_a_body_asleep_on_a_door_is_not_walked_away_and_does_not_lie_down_there_again() -> None:
    def first_sleep_to_waking(at: Tile) -> ScenarioRun:
        run = run_scenario(_world(_body(1, at, debt=20.0, action="SLEEP")), ticks=400, observe=_row, trace=_row,
                           until=lambda state: state.entities[1].task.payload.get("action") not in ("REST", "SLEEP"))
        assert run.first_tick is not None and run.ticks > 1, f"it never slept and woke: {run.observed[1]}"
        return run

    def tired_again(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[1]
        return replace(state, entities={1: replace(body, biological=replace(body.biological, sleep_debt=TIRED, hunger=0.0))})

    def second_sleep(at: Tile) -> ScenarioRun:
        woken = first_sleep_to_waking(at)
        assert all(row[1][0] == at for row in woken.trace[:-1]), "walked away while asleep"
        return run_scenario(woken.final_state, ticks=TICKS, observe=_row, trace=_row, stage=tired_again)

    treatment, control = second_sleep(DOORS[0]), second_sleep(FAR_FROM_ALL)

    _assert_slept_off_the_door(treatment.trace, 1)
    slept = _first_sleep(control.trace, 1)
    assert slept is not None and slept[0] == FAR_FROM_ALL, f"control: away from a door it sleeps again where it woke: {slept}"


def test_a_tired_body_far_from_any_building_sleeps_where_it_stands() -> None:
    run = _run(lambda: _world(_body(1, FAR_FROM_ALL, told=False)), lambda: _world(_body(1, DOORS[0])))

    slept = _first_sleep(run.treatment.trace, 1)
    assert slept is not None and slept[0] == FAR_FROM_ALL, f"it walked before it slept: {slept}"
    moved = _first_sleep(run.control.trace, 1)
    assert moved is not None and moved[0] != DOORS[0], f"control: on a door it walks first: {moved}"


def test_a_wild_animal_beside_an_inn_is_not_refused_and_moves_only_for_the_clearance() -> None:
    run = _run(lambda: _world(_body(1, DOORS[0], "wolf", told=False)), lambda: _world(_body(1, FAR_FROM_ALL, "wolf", told=False)))

    assert _refusals(run.treatment.trace, 1) == 0
    _assert_slept_off_the_door(run.treatment.trace, 1)
    slept = _first_sleep(run.control.trace, 1)
    assert slept is not None and slept[0] == FAR_FROM_ALL
