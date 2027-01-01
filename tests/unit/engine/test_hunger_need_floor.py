"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: "hungry" is one number in data (``hunger_need_floor``), read by the eat goal and by the visit."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalScore
from src.ai.goals.scorers import EatScorer
from src.content import decision_settings as settings_module
from src.core.strategic import GoalKind
from src.engine.building_arrival import building_arrival_update
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _inn,
    _state,
    _worker,
)
from tests.unit.engine.test_hunger_arrival_at_a_shop import SHOP_ID, _project, _shop


def _outcomes(hunger: float) -> tuple:
    """(whether the eat goal looked past its floor,the act the arrival at a shop that hires asks for) for a body without coin or goods."""
    body = _worker(hunger=hunger, gold=0, pos=(10.0, 10.0))
    state = _state(body, _shop(), _inn(pos=(30.0, 10.0)))
    update = building_arrival_update(state, body, _project(), SHOP_ID)
    went_further = EatScorer().score(body, state) != GoalScore(kind=GoalKind.HUNGER, utility=hunger)   # below the floor the goal is the bare hunger value
    return went_further, None if update.task is None else update.task.payload_set["action"]


def test_the_catalog_holds_the_floor() -> None:
    """The value is the one the two readers used before it moved."""
    assert settings_module.decision_settings().hunger_need_floor == 20


@pytest.mark.parametrize("floor,hungry", [(20.0, True), (30.0, False)])
def test_both_readers_follow_the_record(monkeypatch: pytest.MonkeyPatch, floor: float, hungry: bool) -> None:
    """A body at hunger 25 is hungry under the shipped floor and not under a higher one, for the goal and for the visit alike."""
    rules = replace(settings_module.decision_settings(), hunger_need_floor=floor)
    catalog = settings_module._BOUND[0]
    monkeypatch.setattr(settings_module, "_BOUND", (catalog, rules))
    went_further, action = _outcomes(25.0)
    assert went_further is hungry
    assert (action == "WORK") is hungry
