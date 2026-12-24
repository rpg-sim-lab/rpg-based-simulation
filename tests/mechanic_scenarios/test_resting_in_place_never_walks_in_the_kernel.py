"""TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS through the real kernel: a hurt body moved off the tile its rest-here record was made on rests where it now is.

The control switches the rule off and the same body walks back."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine import tactical_objective
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.systems.strategic_systems import intelligence
from tests.helpers.kernel_pinning import PinnedNormalGovernor

BODY, TICKS = 1, 12
AT, OLD_TILE, TOWN = (10.0, 10.0), (14.0, 10.0), (30.0, 30.0)


def _moved_body() -> AuthoritativeState:
    body = (V2EntityBuilder(BODY).kind("human").location(*AT).identity(faction=Faction.HERO_GUILD).combat(hp=20, max_hp=100, alive=True, readiness=100.0)
            .lifecycle(active=True).biological(hunger=0.0, sleep_debt=0.0).build())
    body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id="wood", quantity=1)]))
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=OLD_TILE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.RECOVER, status=ProjectStatus.ACTIVE, score=60.0, objectives=[objective], active_objective_id="o1")
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    return AuthoritativeState(tick=1, seed=42, entities={BODY: body}, town_center=TOWN, world_time=0)


def _tiles_walked_to():
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=_moved_body(), rng=DeterministicRNG(42), flags={"audit_mode": True, "no_frame_pacing": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    tiles = []
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            tiles.append(kernel.state.entities[BODY].navigation.position)
    finally:
        kernel.shutdown()
    return tiles


def test_a_moved_body_resting_in_place_stays_on_its_tile():
    assert set(_tiles_walked_to()) == {AT}


def test_control_without_the_rule_the_body_walks_off_its_tile(monkeypatch):
    monkeypatch.setattr(intelligence, "is_rest_here", lambda objective: False)
    monkeypatch.setattr(tactical_objective, "is_rest_here", lambda objective: False)

    assert set(_tiles_walked_to()) != {AT}
