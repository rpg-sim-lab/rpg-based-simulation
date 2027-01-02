"""Real-kernel scenes: a body weighs what land takes from it (Bible ch04, "The Price Of Land" and "Leaving Land That Harms").

A human and a goblin stand on the same natural land with nothing else to do: the human walks off it and stays off, the goblin, which endures it, does not.
A hungry human with a berry thicket on that land goes and eats there. A human inside a strip of such land, with a thicket beyond it, goes on and does not turn back.
The thicket is staged as a place the body already knows.
"""
from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace

import pytest

from src.content.body_states import with_body_states
from src.content.perception_settings import perception_settings
from src.content_semantics.land_hazard import hazard_rate
from src.core.builder import V2EntityBuilder
from src.core.state import (
    AuthoritativeState,
    EntityState,
    RegionState,
    ResourceNodeState,
)
from src.core.strategic import GoalKind
from src.engine.known_places import _food_node_place, with_known_places
from tests.helpers.scenario import run_with_control

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("mechanic_scenario")]

HUMAN, GOBLIN = 1, 2
HUMAN_AT, GOBLIN_AT = (20.0, 30.0), (60.0, 30.0)  # out of each other's sight
BORDER = 36  # the first harmless row below the wild
LEVEL = 2.0
HUNGRY = 85.0
THICKET, CHARGES = 500, 5


@pytest.fixture(autouse=True)
def _quiet_logs() -> Iterator[None]:
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _body(eid: int, at: tuple, kind: str, hunger: float = 0.0) -> EntityState:
    body = V2EntityBuilder(eid).kind(kind).location(*at).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    return with_body_states(replace(body, identity=replace(body.identity, properties={"species_id": kind}),
                                    biological=replace(body.biological, sleep_debt=0.0, hunger=hunger)))


def _state(*bodies: EntityState, regions: dict) -> AuthoritativeState:
    return AuthoritativeState(tick=1, seed=1, entities={b.id: b for b in bodies}, regions=regions, next_entity_id=3, next_node_id=1000)


def _region(region_id: str, top: int, bottom: int, level: float = 0.0) -> RegionState:
    return RegionState(id=region_id, name=region_id, bounds=(0, top, 80, bottom), hazard_level=level, hazard_kind="NATURAL_TERRAIN" if level else None)


def _wild_and_field(level: float) -> dict:
    return {"wild": _region("wild", 0, BORDER - 1, level), "field": _region("field", BORDER, 80)}


def _with_thicket_at(state: AuthoritativeState, at: tuple) -> AuthoritativeState:
    thicket = ResourceNodeState(id=THICKET, kind="berry_thicket", position=at, yields_item="wild_berries", remaining_charges=CHARGES,
                                max_charges=CHARGES, required_ticks=8)
    body = state.entities[HUMAN]
    known = _food_node_place(body, thicket, perception_settings(), state.tick)
    assert known is not None, "the thicket is food this body can remember"
    return replace(state, resource_nodes={THICKET: thicket}, entities={**state.entities, HUMAN: with_known_places(body, [known], 8)})


def _row(state: AuthoritativeState, body_id: int) -> tuple:
    """Position, kind of the current project, hunger."""
    body = state.entities[body_id]
    project = body.strategic.projects.get(body.strategic.current_project_id)
    return body.navigation.position, None if project is None else project.kind, body.biological.hunger


def _rows(state: AuthoritativeState) -> dict:
    return {i: _row(state, i) for i in state.entities}


def _land_takes(state: AuthoritativeState, body_id: int, region_id: str) -> bool:
    return hazard_rate(state.regions[region_id], state.entities[body_id]) > 0.0


def _first_meal(trace: tuple) -> int | None:
    return next((n for n, rows in enumerate(trace) if rows[HUMAN][2] < HUNGRY), None)


def test_the_harmed_kind_walks_off_and_stays_off_and_the_enduring_kind_does_not_leave() -> None:
    """Control: the same two bodies where the land takes nothing."""
    def build() -> AuthoritativeState:
        return _state(_body(HUMAN, HUMAN_AT, "human"), _body(GOBLIN, GOBLIN_AT, "goblin"), regions={})

    def setup(state: AuthoritativeState, arm: str) -> bool:
        assert _land_takes(state, HUMAN, "wild") is (arm == "treatment") and not _land_takes(state, GOBLIN, "wild")
        return state.entities[HUMAN].navigation.position == HUMAN_AT and state.entities[GOBLIN].navigation.position == GOBLIN_AT

    run = run_with_control(build, ticks=300, observe=_rows, trace=_rows, check_setup=setup,
                           stage_treatment=lambda s: replace(s, regions=_wild_and_field(LEVEL)),
                           stage_control=lambda s: replace(s, regions=_wild_and_field(0.0)))

    human = [rows[HUMAN] for rows in run.treatment.trace]
    off = next((n for n, row in enumerate(human) if row[0][1] >= BORDER), None)
    assert off is not None, f"the human never left: {human[-1]}"
    assert any(row[1] == GoalKind.LEAVE_LAND for row in human[:off + 1]), "by its own choice"
    assert all(row[0][1] >= BORDER for row in human[off:]), f"it went back: {[row[:2] for row in human[off:] if row[0][1] < BORDER][:5]}"
    assert all(rows[GOBLIN][1] != GoalKind.LEAVE_LAND for rows in run.treatment.trace), "the goblin endures the land"
    assert all(rows[HUMAN][1] != GoalKind.LEAVE_LAND for rows in run.control.trace), "land that takes nothing is not left"


def test_a_hungry_body_on_harmful_land_goes_to_the_food_there_and_eats() -> None:
    """Control: no thicket, and the same body walks off the land."""
    thicket_at = (20.0, 26.0)  # deeper into the wild than the body

    def build() -> AuthoritativeState:
        return _state(_body(HUMAN, HUMAN_AT, "human", hunger=HUNGRY), regions=_wild_and_field(LEVEL))

    def setup(state: AuthoritativeState, arm: str) -> bool:
        assert _land_takes(state, HUMAN, "wild") and state.entities[HUMAN].biological.hunger == HUNGRY
        return (THICKET in state.resource_nodes) is (arm == "treatment")

    run = run_with_control(build, ticks=100, observe=_rows, trace=_rows, check_setup=setup, stage_treatment=lambda s: _with_thicket_at(s, thicket_at))

    meal = _first_meal(run.treatment.trace)
    assert meal is not None, f"no meal: {[rows[HUMAN] for rows in run.treatment.trace[::5]]}"
    assert run.treatment.trace[meal][HUMAN][0][1] < HUMAN_AT[1], f"it walked to the food: {run.treatment.trace[meal][HUMAN]}"
    assert all(rows[HUMAN][1] != GoalKind.LEAVE_LAND for rows in run.treatment.trace[:meal]), "the meal is worth the land"
    assert run.control.observed[HUMAN][0][1] >= BORDER, "with no food the same body walks off"


def test_a_body_crossing_harmful_land_for_food_does_not_turn_back() -> None:
    """Control: no thicket, and the same body turns to the short way off the strip."""
    start, thicket_at = (20.0, 23.0), (20.0, 14.0)  # the way back off the strip is 2 tiles, the way on 6

    def build() -> AuthoritativeState:
        regions = {"far": _region("far", 0, 17), "strip": _region("strip", 18, 24, LEVEL), "near": _region("near", 25, 80)}
        return _state(_body(HUMAN, start, "human", hunger=HUNGRY), regions=regions)

    def setup(state: AuthoritativeState, arm: str) -> bool:
        assert _land_takes(state, HUMAN, "strip") and state.entities[HUMAN].navigation.position == start
        return (THICKET in state.resource_nodes) is (arm == "treatment")

    run = run_with_control(build, ticks=100, observe=_rows, trace=_rows, check_setup=setup, stage_treatment=lambda s: _with_thicket_at(s, thicket_at))

    meal = _first_meal(run.treatment.trace)
    assert meal is not None, f"no meal: {[rows[HUMAN] for rows in run.treatment.trace[::5]]}"
    way = [rows[HUMAN] for rows in run.treatment.trace[:meal + 1]]
    assert all(after[0][1] <= before[0][1] for before, after in zip(way, way[1:])), f"it turned back: {[row[:2] for row in way]}"
    assert way[-1][0][1] < 18, f"it ate past the strip: {way[-1]}"
    assert all(row[1] != GoalKind.LEAVE_LAND for row in way)
    assert run.control.observed[HUMAN][0][1] >= 25, "with no food the same body goes back the short way"
