"""
TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

Through a real Kernel tick: a goblin (medium wits) and a dragonkin (large wits) gain the same level and split the
points of their kind (11 and 20) by their bravery (0.1 and 0.9 for each kind). Control: a wolf (small wits, 11 points) grows alike at both.
Every reason but bravery is switched off; the others have their own scene (test_a_body_places_its_level_up_points_by_its_life.py).
The rounding is held still too, so the split is bravery's alone.
"""
from __future__ import annotations

import os
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.enums import LevelUpReason
from src.core.state import TaskComponent
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.level_up import hold_rounding_still, settings_with_only

pytestmark = [pytest.mark.usefixtures("blows_land_at_once")]  # how points split, not a swing's time

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
ATTACKER_ID = 1
TARGET_ID = 2
SEED = 42


def _gains(*, kind: str, bravery: float) -> tuple[int, ...]:
    """(strength, vitality, endurance, agility, perception, spirit) gained by the attacker over the tick in which its kill takes it to level 2."""
    spec, context = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    attacker, target = state.entities[ATTACKER_ID], state.entities[TARGET_ID]
    attacker = replace(
        attacker,
        kind=kind,
        navigation=replace(attacker.navigation, position=(0.0, 0.0)),
        identity=replace(attacker.identity, evolution_points=95, personality=replace(attacker.identity.personality, bravery=bravery)),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET_ID}),
    )
    target = replace(target, navigation=replace(target.navigation, position=(1.0, 0.0)), combat=replace(target.combat, hp=1))
    object.__setattr__(state, "entities", {**state.entities, ATTACKER_ID: attacker, TARGET_ID: target})

    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        kernel.tick_once()
        after = kernel._state.entities[ATTACKER_ID]
    finally:
        kernel.shutdown()
    assert after.identity.evolution_level == 2, f"the staged kill did not cross level 2: {after.identity.evolution_level}"
    before = attacker.attributes
    return tuple(getattr(after.attributes, name) - getattr(before, name) for name in ("strength", "vitality", "endurance", "agility", "perception", "spirit"))


@pytest.fixture(autouse=True)
def bravery_alone(monkeypatch):
    settings = settings_with_only(LevelUpReason.TEMPERAMENT)
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: settings)
    hold_rounding_still(monkeypatch)


@pytest.mark.parametrize("kind,careful,bold", [("goblin", (1, 4, 2, 2, 1, 1), (4, 2, 2, 1, 1, 1)), ("dragonkin", (3, 6, 3, 4, 2, 2), (8, 3, 3, 3, 1, 2))])
def test_bravery_splits_the_points_of_a_body_with_enough_wits(kind: str, careful: tuple[int, ...], bold: tuple[int, ...]):
    assert _gains(kind=kind, bravery=0.1) == careful
    assert _gains(kind=kind, bravery=0.9) == bold


def test_a_small_wits_body_grows_as_written_whatever_its_bravery():
    assert _gains(kind="wolf", bravery=0.9) == _gains(kind="wolf", bravery=0.1) == (3, 2, 2, 2, 1, 1)
