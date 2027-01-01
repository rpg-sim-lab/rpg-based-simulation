"""Weather shortens reach beyond adjacency only: in a storm two adjacent bodies still strike, a ranged body loses its far shot.

Real kernel, default flags, one tick. Nothing writes region weather yet, so it is staged; the control is the same fight in clear weather.
Blows land at once: over the ticks of a swing the bodies would walk toward each other, and the far shot would no longer be asked.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import AuthoritativeState, TaskComponent
from tests.helpers.scenario import Arm, Stage, compile_world, run_with_control

pytestmark = [pytest.mark.domain("combat_movement"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
REGION = "judgement_arena"
GOBLIN_ID, ORC_ID = 1, 2


def _fight(weather: str, orc_x: float, goblin_range: int) -> Stage:
    """Both bodies are ordered to strike; they stand ``orc_x`` tiles apart on one row."""

    def stage(state: AuthoritativeState) -> AuthoritativeState:
        entities = dict(state.entities)
        for eid, other, x, reach in ((GOBLIN_ID, ORC_ID, 0.0, goblin_range), (ORC_ID, GOBLIN_ID, orc_x, 1)):
            body = entities[eid]
            entities[eid] = replace(body, navigation=replace(body.navigation, position=(x, 0.0)), combat=replace(body.combat, range=reach),
                                    task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": other}))
        regions = {**state.regions, REGION: replace(state.regions[REGION], weather=weather)}
        return replace(state, entities=entities, regions=regions)

    return stage


def _struck(state: AuthoritativeState) -> set:
    return {eid for eid in (GOBLIN_ID, ORC_ID) if state.entities[eid].combat.hp < state.entities[eid].combat.max_hp}


def _storm_against_clear(orc_x: float, goblin_range: int):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert state.regions[REGION].weather == ("STORM" if arm == "treatment" else "CLEAR")
        assert not _struck(state)
        return True

    return run_with_control(lambda: compile_world(WORLD_ID), ticks=1, observe=_struck, stage_treatment=_fight("STORM", orc_x, goblin_range),
                            stage_control=_fight("CLEAR", orc_x, goblin_range), check_setup=check_setup)


def test_two_kinds_that_stand_adjacent_strike_each_other_in_a_storm():
    result = _storm_against_clear(orc_x=1.0, goblin_range=1)

    assert result.treatment.observed == result.control.observed == {GOBLIN_ID, ORC_ID}


def test_a_ranged_body_still_loses_its_far_shot_in_a_storm():
    result = _storm_against_clear(orc_x=3.0, goblin_range=4)

    assert ORC_ID in result.control.observed
    assert ORC_ID not in result.treatment.observed
