"""TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS, through the real kernel: a body whose present aim does not need a door does not stay on its door tiles. With nothing to do it steps
aside, so the inn serves the hungry again. The control arm is the same world with the rule off."""
from contextlib import contextmanager
from dataclasses import replace
from typing import Any, Callable, Iterator, Optional

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EntityState,
    InventoryComponent,
    RegionState,
    TaskComponent,
)
from src.engine.known_places import with_known_places
from src.engine.service_prices import EAT_PRICE_GOLD
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from tests.helpers.scenario import ControlledRun, run_with_control
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero

DOORS = REACH
HOLDERS = ["human", "goblin", "wolf", "human"]  # holder i stands on DOORS[i] with id i + 1
RING = [(8.0, 10.0), (12.0, 10.0), (10.0, 8.0), (10.0, 12.0), (9.0, 9.0), (11.0, 9.0), (9.0, 11.0), (11.0, 11.0)]  # every tile two from the inn
STARVING = 85.0  # hungry enough to go for food at once, below the line where health starts to go
COIN = 5 * EAT_PRICE_GOLD

Tile = tuple[float, float]
Trace = tuple[Any, ...]


def _body(eid: int, at: Tile, species: str, *, hunger: float = 0.0, gold: int = 0, debt: float = 0.0, told: bool = False, payload: Optional[dict[str, Any]] = None) -> EntityState:
    body: EntityState = hero(eid, at, debt=debt, gold=gold, action=None, project=False)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    task = TaskComponent() if payload is None else TaskComponent(work_kind="ENTITY_ACT", payload=payload)
    body = replace(body, kind=species, identity=identity, task=task, biological=replace(body.biological, hunger=hunger))
    if told:
        body = with_known_places(body, [KnownPlace(f"building:{INN_ID}", "inn", INN_AT, 1, PlaceSign(serves=("EAT", "REST")))], 8)
    return body


def _world(*bodies: EntityState, kind: str = "inn", hires: bool = False, walled: bool = False) -> AuthoritativeState:
    """One building at INN_AT. ``hires``: it pays for a shift. ``walled``: its own tile cannot be stood on, so it is served from a door tile."""
    building = BuildingState(id=INN_ID, kind=kind, position=INN_AT, functional=True, beds=2, hires_for_pay=hires, maintenance_shifts_needed=int(hires),
                             inventory=InventoryComponent(gold=100 if hires else 0))
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)
    return AuthoritativeState(tick=1, seed=1, entities={b.id: b for b in bodies}, regions={"r1": region}, buildings={INN_ID: building}, next_entity_id=max(b.id for b in bodies) + 1,
                              next_node_id=1000, terrain={(x, y): "plain" for x in range(30) for y in range(30)},
                              blocked_tiles={(int(INN_AT[0]), int(INN_AT[1]))} if walled else set())


def _row(state: AuthoritativeState) -> dict[int, dict[str, Any]]:
    return {i: {"tile": (float(e.navigation.position[0]), float(e.navigation.position[1])), "hunger": e.biological.hunger, "gold": e.inventory.gold, "alive": e.combat.alive,
                "action": "WORK" if e.action is not None and e.action.action == "paid_shift" else (e.task.payload or {}).get("action"), "target": e.navigation.target, "wait_count": e.navigation.wait_count} for i, e in state.entities.items()}


@contextmanager
def _rule_off() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("src.engine.tactical.step_aside_update", lambda *_: None)
        yield


def _run(build: Callable[[], AuthoritativeState], ticks: int, check_setup: Callable[[AuthoritativeState], bool]) -> ControlledRun:
    return run_with_control(build, ticks=ticks, observe=_row, trace=_row, stage_treatment=lambda state: state, control_rule_off=_rule_off,
                            check_setup=lambda state, _arm: check_setup(state))


def _holders_on_the_doors(state: AuthoritativeState) -> bool:
    held = [state.entities[i + 1] for i in range(len(DOORS))]
    return all(tuple(b.navigation.position) == DOORS[i] and b.strategic.current_project_id in (None, "") and b.biological.hunger == 0.0 for i, b in enumerate(held))


def _meals(trace: Trace, eid: int) -> list[int]:
    """The indexes of the ticks on which the body's hunger fell: a meal."""
    return [i for i in range(1, len(trace)) if trace[i][eid]["hunger"] < trace[i - 1][eid]["hunger"]]


def _holders(kind_of: list[str] = HOLDERS) -> list[EntityState]:
    return [_body(i + 1, at, kind_of[i]) for i, at in enumerate(DOORS)]


def _assert_holders_left(trace: Trace) -> None:
    for eid in range(1, len(DOORS) + 1):
        assert trace[-1][eid]["alive"] and trace[-1][eid]["tile"] not in DOORS, f"holder {eid} is still on a door or dead: {trace[-1]}"


def _assert_waiters_eat_only_with_the_rule(run: ControlledRun, waiters: list[int]) -> None:
    trace = run.treatment.trace
    for eid in waiters:
        meals = _meals(trace, eid)
        assert meals, f"body {eid} never ate: {trace[-1]}"
        print(f"body {eid} first ate on tick index {meals[0]}")
        assert trace[-1][eid]["alive"] and trace[-1][eid]["gold"] < COIN, f"body {eid} is dead or paid nothing: {trace[-1][eid]}"
    assert not any(_meals(run.control.trace, eid) for eid in waiters), f"control: with the rule off nobody eats: {run.control.trace[-1]}"


def test_four_idle_holders_leave_the_doors_and_two_starving_bodies_eat() -> None:
    def build() -> AuthoritativeState:
        waiters = [_body(5, RING[0], "human", hunger=STARVING, gold=COIN, told=True), _body(6, RING[1], "goblin", hunger=STARVING, gold=COIN, told=True)]
        return _world(*_holders(), *waiters, walled=True)

    run = _run(build, 200, _holders_on_the_doors)

    _assert_waiters_eat_only_with_the_rule(run, [5, 6])
    _assert_holders_left(run.treatment.trace)
    assert all(run.control.trace[-1][i + 1]["tile"] == at for i, at in enumerate(DOORS)), f"control: the holders keep the doors: {run.control.trace[-1]}"


def test_holders_ringed_in_by_waiting_hungry_bodies_get_out_and_everyone_eats() -> None:
    waiters = list(range(len(DOORS) + 1, len(DOORS) + len(RING) + 1))

    def build() -> AuthoritativeState:
        ring = [_body(eid, at, ("human", "goblin")[eid % 2], hunger=STARVING, gold=COIN, told=True) for eid, at in zip(waiters, RING)]
        return _world(*_holders(), *ring, walled=True)

    run = _run(build, 166, _holders_on_the_doors)  # twice the slowest first meal; the holders find no aim of their own within it

    trace = run.treatment.trace
    stuck = {i: (row["tile"], row["target"], row["wait_count"]) for i, row in trace[-1].items()}  # (tile, wanted tile, wait_count)
    assert all(_meals(trace, eid) for eid in waiters), f"never ate: {[eid for eid in waiters if not _meals(trace, eid)]}; at the end: {stuck}"
    _assert_waiters_eat_only_with_the_rule(run, waiters)
    for eid in range(1, len(DOORS) + 1):
        assert trace[-1][eid]["alive"] and any(row[eid]["tile"] not in DOORS for row in trace), f"holder {eid} never got out: {stuck}"
    for before, after in zip(trace, trace[1:]):
        for eid, row in after.items():
            assert abs(row["tile"][0] - before[eid]["tile"][0]) + abs(row["tile"][1] - before[eid]["tile"][1]) <= 1.0, f"body {eid} was pushed: {before[eid]} {row}"


def test_idle_holders_leave_the_doors_of_a_guild_too() -> None:
    run = _run(lambda: _world(*_holders(), kind="guild"), 100, _holders_on_the_doors)

    _assert_holders_left(run.treatment.trace)
    assert all(run.control.trace[-1][i + 1]["tile"] == at for i, at in enumerate(DOORS)), f"control: the holders keep the doors: {run.control.trace[-1]}"


def test_a_sleeper_and_a_worker_keep_their_door_while_the_act_lasts_and_the_idle_leave() -> None:
    def build() -> AuthoritativeState:
        return _world(_body(1, DOORS[0], "human", debt=60.0, payload={"action": "SLEEP"}),
                      replace(_body(2, DOORS[1], "goblin"), action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, INN_ID), 1, 200)),
                      _body(3, DOORS[2], "human"), _body(4, DOORS[3], "wolf"), hires=True)

    run = _run(build, 150, _holders_on_the_doors)

    trace = run.treatment.trace
    for eid, door, acts in ((1, DOORS[0], ("SLEEP", "REST")), (2, DOORS[1], ("WORK",))):
        dropped = next((i for i, row in enumerate(trace[:50]) if row[eid]["action"] not in acts), None)
        assert dropped is None, f"body {eid} dropped its act on tick index {dropped}: {[row[eid] for row in trace[max(0, (dropped or 0) - 1):(dropped or 0) + 3]]}"
        assert all(row[eid]["tile"] == door for row in trace if row[eid]["action"] in acts), f"body {eid} left its door during the act"
    for eid in (3, 4):
        assert trace[-1][eid]["tile"] not in DOORS, f"the idle body {eid} stayed: {trace[-1][eid]}"
    assert all(run.control.trace[-1][i + 1]["tile"] == at for i, at in enumerate(DOORS)), f"control: all four stay: {run.control.trace[-1]}"


def test_a_served_body_steps_aside_once_and_does_not_come_back() -> None:
    def build() -> AuthoritativeState:
        return _world(_body(1, DOORS[0], "human", hunger=STARVING, gold=COIN, told=True), _body(2, DOORS[1], "goblin", hunger=STARVING, gold=COIN, told=True), walled=True)

    # 200 ticks after the meals, and no longer: after that a body is hungry again, a new aim that needs the door
    run = _run(build, 240, lambda state: all(tuple(state.entities[i + 1].navigation.position) == DOORS[i] for i in (0, 1)))

    for eid in (1, 2):
        meals = _meals(run.treatment.trace, eid)
        assert meals and meals[-1] < 100, f"body {eid} did not end its meals in the first 100 ticks: {meals} {run.treatment.trace[-1][eid]}"
        after = [row[eid]["tile"] for row in run.treatment.trace[meals[-1]:]]
        assert after[0] in DOORS, f"body {eid} was not served on a door: {after[0]}"
        on_door = [tile in DOORS for tile in after]
        assert sum(1 for was, is_ in zip(on_door, on_door[1:]) if was and not is_) == 1, f"body {eid} did not step aside exactly once: {after}"
        assert not any(is_ and not was for was, is_ in zip(on_door, on_door[1:])), f"body {eid} came back to a door: {after}"
        assert len(set(after[-50:])) == 1, f"body {eid} did not stay: {sorted(set(after[-50:]))}"
        control = _meals(run.control.trace, eid)
        assert control and run.control.trace[-1][eid]["tile"] == DOORS[eid - 1], f"control: it eats and stays on its door: {control} {run.control.trace[-1][eid]}"
