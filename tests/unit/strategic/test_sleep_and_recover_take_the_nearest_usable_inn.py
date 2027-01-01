"""TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE: of two known inns, the sleep and recover goals take the nearest the body can use. A nearer inn that refused it
a bed, is closed or lies outside its home range does not hide a farther one within bed reach. Control: with both usable, the nearer one."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalScorer
from src.ai.goals.scorers import RecoverScorer, SleepScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import RefusalPurpose
from src.core.state import AuthoritativeState, BuildingState
from src.engine.known_places import _building_place, with_known_places, with_refusals

NEAR, FAR = 20003, 20004
AT, NEAR_AT, FAR_AT = (10.0, 10.0), (6.0, 10.0), (24.0, 10.0)
TICK = 500


def _target(scorer: GoalScorer, unusable: str | None) -> str | None:
    body = V2EntityBuilder(1).kind("human").location(*AT).combat(hp=20, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    body = replace(body, inventory=replace(body.inventory, gold=100), biological=replace(body.biological, sleep_debt=75.0))
    if unusable == "out_of_range":
        body = replace(body, navigation=replace(body.navigation, home_position=(20.0, 10.0), leash_radius=12.0))  # the near inn is 14 tiles from home, the far one 4
    buildings = {NEAR: BuildingState(id=NEAR, kind="inn", position=NEAR_AT, functional=unusable != "closed"),
                 FAR: BuildingState(id=FAR, kind="inn", position=FAR_AT)}
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: body}, buildings=buildings, town_center=(0.0, 0.0))
    body = with_known_places(body, [_building_place(state, b, TICK, perception_settings()) for b in buildings.values()], 8)
    if unusable == "refused":
        spatial = with_refusals(body.cognition.memory.spatial, {(f"building:{NEAR}", RefusalPurpose.BED): TICK})
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    return scorer.score(body, state).target_id


@pytest.mark.parametrize("scorer", [SleepScorer(), RecoverScorer()], ids=["sleep", "recover"])
@pytest.mark.parametrize("unusable", ["refused", "closed", "out_of_range"])
def test_a_nearer_inn_the_body_cannot_use_does_not_hide_a_farther_one(scorer: GoalScorer, unusable: str) -> None:
    """The far inn is the target."""
    assert _target(scorer, unusable) == str(FAR)


@pytest.mark.parametrize("scorer", [SleepScorer(), RecoverScorer()], ids=["sleep", "recover"])
def test_control_with_both_inns_usable_the_nearer_one_is_the_target(scorer: GoalScorer) -> None:
    """Only the one difference is gone."""
    assert _target(scorer, None) == str(NEAR)
