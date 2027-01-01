"""The number that rounds a level's points is the body's own (Bible ch01, Level Up Rewards; TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS).

Real kernel, default flags, seed 42, one tick: a body kills the one beside it and reaches level 6, five levels at once. The bodies of one kind
differ only in their id. Taste and chance are switched off in both arms, so the rounding is the only thing an id can move. Control: with the
rounding held still all of them end alike.
"""
from __future__ import annotations

import dataclasses
from typing import Tuple

import pytest

from src.engine import level_up_choice
from src.progression.leveling import LevelingService
from tests.helpers.level_up import hold_rounding_still
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios.test_a_body_places_its_level_up_points_by_its_life import (
    _scene,
)

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

#: Six bodies of a kind, so the claim does not hang on one pair's draws. Id 2 is the body that is killed.
ACTORS = (1, 3, 4, 5, 6, 7)


def _spirit_and_perception(kind: str, actor: int) -> Tuple[int, int]:
    """What five levels in one tick added to the actor's spirit and perception."""
    state = _scene(kind, (), actor, bravery=0.7)
    body = state.entities[actor]
    short = sum(LevelingService.get_xp_required(level) for level in range(1, 6)) - 1
    grown = dataclasses.replace(body, identity=dataclasses.replace(body.identity, evolution_points=short))
    state = dataclasses.replace(state, entities={**state.entities, actor: grown})
    run = run_scenario(state, ticks=1, observe=lambda s: None, seed=42)
    before, after = run.initial_state.entities[actor], run.final_state.entities[actor]
    assert after.identity.evolution_level == 6, f"the staged kill did not give five levels: {after.identity.evolution_level}"
    return after.attributes.spirit - before.attributes.spirit, after.attributes.perception - before.attributes.perception


@pytest.fixture(autouse=True)
def no_taste_and_no_chance(monkeypatch):
    """The draws of taste (0) and chance (1) read 0; the draw that starts the rounding (2) stays."""
    draw = level_up_choice._draw
    monkeypatch.setattr(level_up_choice, "_draw", lambda rng, tick, entity_id, attribute, purpose:
                        draw(rng, tick, entity_id, attribute, purpose) if purpose == 2 else 0.0)


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_bodies_of_one_kind_end_with_different_spirit_or_perception(kind: str, monkeypatch):
    stepped = {actor: _spirit_and_perception(kind, actor) for actor in ACTORS}
    hold_rounding_still(monkeypatch)
    still = {actor: _spirit_and_perception(kind, actor) for actor in ACTORS}
    print(f"{kind}: (spirit, perception) by id, stepped {stepped}, held still {still}")
    assert len(set(still.values())) == 1, still
    assert len(set(stepped.values())) > 1, stepped
