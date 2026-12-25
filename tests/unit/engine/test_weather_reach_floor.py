"""The reach all three readers share (legality, pursuit completion, the wake) never drops below adjacency in any weather."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.engine.legality import LegalityServiceV2
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("combat_movement"), pytest.mark.level("unit")]


@pytest.mark.parametrize("weather,factor", [("CLEAR", 1.0), ("RAIN", 0.9), ("SNOW", 1.0), ("STORM", 0.7), ("BLIZZARD", 0.5)])
def test_weather_shortens_only_the_reach_beyond_adjacency(weather: str, factor: float):
    state = compile_world("mechanic_scenario_combat_judgement_withdrawal")
    state = replace(state, regions={k: replace(r, weather=weather) for k, r in state.regions.items()})
    body = state.entities[1]

    melee, ranged = (LegalityServiceV2.effective_attack_range(replace(body, combat=replace(body.combat, range=r)), state) for r in (1, 6))

    assert LegalityServiceV2.in_attack_reach(1.0, melee) and not LegalityServiceV2.in_attack_reach(2.0, melee)
    assert ranged == 6 * factor
