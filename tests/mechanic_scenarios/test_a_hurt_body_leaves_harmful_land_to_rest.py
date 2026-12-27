"""Real-kernel scenes: a body rests only on land that takes no health from it (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES, divergence 2.320).

Two kinds hurt on the same land: the one the land harms walks out and rests past the border, the one that endures it rests where it stands. Control: the same land with no hazard.
Land that turns harmful under a resting body sends it on; land that stays harmless leaves it where it lies.
With no harmless tile within the search, the walk goes to a building the body knows, and a tile beside it is named once the body stands on harmless land.
"""
from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any

import pytest

from src.content.body_states import with_body_states
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.lodging_rules import is_resting_awake
from src.core.state import AuthoritativeState, BuildingState, EntityState, RegionState
from src.engine.known_places import _building_place, with_known_places
from src.engine.sleep_debt import is_asleep
from tests.helpers.scenario import run_scenario, run_with_control

BORDER = 36  # the first harmless row
PERSON, WOLF = 1, 2
PERSON_AT, WOLF_AT = (20.0, 30.0), (60.0, 30.0)  # out of each other's sight, both within the rest search of the border
SMITHY = 9
DEEP_AT, SMITHY_AT = (20.0, 10.0), (20.0, 50.0)  # no harmless tile within the search of the first


@pytest.fixture(autouse=True)
def _quiet_logs():
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _body(eid: int, at: tuple, kind: str, faction_id: str | None = None, hp_share: float = 0.40, debt: float = 0.0) -> EntityState:
    body = V2EntityBuilder(eid).kind(kind).location(*at).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    properties = {"species_id": kind, **({"faction_id": faction_id} if faction_id else {})}
    return with_body_states(replace(body, identity=replace(body.identity, properties=properties), combat=replace(body.combat, hp=round(100 * hp_share)),
                                    biological=replace(body.biological, sleep_debt=debt, hunger=0.0)))


def _land(level: float) -> dict:
    return {"wild": RegionState(id="wild", name="Wild", bounds=(0, 0, 80, BORDER - 1), hazard_level=level, hazard_kind="NATURAL_TERRAIN"),
            "field": RegionState(id="field", name="Field", bounds=(0, BORDER, 80, 80))}


def _two_kinds() -> AuthoritativeState:
    bodies = (_body(PERSON, PERSON_AT, "human"), _body(WOLF, WOLF_AT, "wolf", "wild_beast_pack"))  # the wolf's people endure the wild
    return AuthoritativeState(tick=1, seed=1, entities={b.id: b for b in bodies}, next_entity_id=3, next_node_id=1000)


def _rows(state: AuthoritativeState) -> dict:
    return {i: (e.navigation.position, is_resting_awake(e.task), e.combat.hp) for i, e in state.entities.items()}


def test_the_harmed_kind_walks_out_to_rest_and_the_enduring_kind_rests_where_it_stands() -> None:
    def setup(state: AuthoritativeState, arm: str) -> bool:
        return state.regions["wild"].hazard_level == (0.5 if arm == "treatment" else 0.0) and state.entities[PERSON].navigation.position == PERSON_AT

    run = run_with_control(_two_kinds, ticks=300, observe=_rows, trace=_rows, check_setup=setup,
                           stage_treatment=lambda s: replace(s, regions=_land(0.5)), stage_control=lambda s: replace(s, regions=_land(0.0)))

    person, wolf = run.treatment.observed[PERSON], run.treatment.observed[WOLF]
    assert person[0][1] >= BORDER and person[1], f"the person rests past the border: {person}"
    assert wolf[0] == WOLF_AT and wolf[1], f"the wolf rests where it stands: {wolf}"
    arrived = next(t[PERSON] for t in run.treatment.trace if t[PERSON][1])
    assert arrived[0][1] >= BORDER and person[2] > arrived[2], "it started no rest on the harmful land, and heals where it rests"
    for body_id, at in ((PERSON, PERSON_AT), (WOLF, WOLF_AT)):
        assert run.control.observed[body_id][:2] == (at, True), "with no hazard both rest where they stand"


@pytest.mark.parametrize(("hp_share", "debt", "rests"), [(0.40, 0.0, lambda b: is_resting_awake(b.task)), (1.0, 60.0, is_asleep)], ids=["recover", "sleep"])
def test_with_no_harmless_tile_in_reach_it_walks_to_a_building_it_knows_and_rests_beside_it(hp_share: float, debt: float, rests: Any) -> None:
    def stage(state: AuthoritativeState) -> AuthoritativeState:
        smithy = BuildingState(id=SMITHY, kind="blacksmith", position=SMITHY_AT, functional=True)
        state = replace(state, regions=_land(0.2), buildings={SMITHY: smithy})
        body = with_known_places(state.entities[PERSON], [_building_place(state, smithy, 1, perception_settings())], 8)
        return replace(state, entities={PERSON: body})

    def build() -> AuthoritativeState:
        return AuthoritativeState(tick=1, seed=1, entities={PERSON: _body(PERSON, DEEP_AT, "human", hp_share=hp_share, debt=debt)}, next_entity_id=2, next_node_id=1000)

    run = run_scenario(build(), stage=stage, ticks=400, observe=lambda s: s.entities[PERSON], until=lambda s: rests(s.entities[PERSON]))

    body = run.observed
    assert run.first_tick is not None, f"it never rested: {body.navigation.position} {body.task.payload}"
    x, y = body.navigation.position
    assert y >= BORDER and abs(x - SMITHY_AT[0]) + abs(y - SMITHY_AT[1]) > 0, f"on harmless land, not on the building: {(x, y)}"


def test_a_resting_body_moves_on_when_its_land_turns_harmful_and_stays_where_it_lies_when_not() -> None:
    def lies_resting(level: float) -> Any:
        def stage(state: AuthoritativeState) -> AuthoritativeState:
            first = run_scenario(replace(state, regions=_land(0.0)), ticks=60, observe=_rows).final_state
            return replace(first, regions=_land(level))
        return stage

    def setup(state: AuthoritativeState, arm: str) -> bool:
        return all(is_resting_awake(state.entities[i].task) for i in (PERSON, WOLF)) and state.entities[PERSON].navigation.position == PERSON_AT

    run = run_with_control(_two_kinds, ticks=300, observe=_rows, trace=_rows, check_setup=setup, stage_treatment=lies_resting(0.2), stage_control=lies_resting(0.0))

    person = run.treatment.observed[PERSON]
    assert person[0][1] >= BORDER and person[1], f"the person rests past the border: {person}"
    assert all(rows[WOLF][:2] == (WOLF_AT, True) for rows in run.treatment.trace), "the wolf endures it and never gets up"
    for body_id, at in ((PERSON, PERSON_AT), (WOLF, WOLF_AT)):
        assert all(rows[body_id][:2] == (at, True) for rows in run.control.trace), "harmless land: no body moves or gets up"
