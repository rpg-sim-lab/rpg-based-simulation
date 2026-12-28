"""The score step looks a life-stage factor up by the goal's kind, so a key that is not a kind never applies."""
from __future__ import annotations

import pytest

from src.ai.life_stage import LifeStageService
from src.core.state import LifeStage
from src.core.strategic import GoalKind


@pytest.mark.parametrize("stage", list(LifeStage))
def test_every_key_of_the_life_stage_goal_table_is_a_goal_kind(stage):
    assert [key for key in LifeStageService.get_goal_multipliers(stage) if not isinstance(key, GoalKind)] == []


def test_a_child_is_more_curious_and_no_more_drawn_to_an_adventure_route():
    child = LifeStageService.get_goal_multipliers(LifeStage.CHILD)
    assert child[GoalKind.CURIOSITY] > 1
    assert GoalKind.ADVENTURE_ROUTE not in child  # that score already reaches the top of the scale: raised, it would beat every need
