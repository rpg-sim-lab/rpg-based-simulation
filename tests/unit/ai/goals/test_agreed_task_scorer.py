"""The helper's goal: a walk to the told place of its oldest live agreed task, scored from data and its own trust in the asker."""
from __future__ import annotations

import dataclasses
from typing import Optional, Tuple

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals import agreed_task as agreed_task_goal
from src.ai.goals.agreed_task import AgreedTaskScorer
from src.ai.goals.base import GoalScore
from src.content.ask_settings import AskSettings, ask_settings
from src.core.agreed_task import agreed_target_id
from src.core.models.social import SocialBond
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import EntityState
from src.core.strategic import AgreedTask, ContractTask, GoalKind, ObjectiveKind
from tests.helpers.entities import make_entity, make_state
from tests.unit.strategic.experience_fixture import refuse

HELPER, ASKER = 1, 2
TICK = 100
PLACE = (20.0, 0.0)
OTHER_PLACE = (0.0, 30.0)


def _entry(agreement_id: str = "cnt_1", place: Optional[Tuple[float, float]] = PLACE, accepted: int = 90, until: int = 200) -> AgreedTask:
    return AgreedTask(agreement_id, ASKER, ContractTask(ObjectiveKind.REACH_LOCATION.value, "goal", place), accepted, until)


def _helper(*entries: AgreedTask, x: float = 0.0) -> EntityState:
    body = make_entity(HELPER, kind="human", pos=(x, 0.0))
    return dataclasses.replace(body, strategic=dataclasses.replace(body.strategic, agreed_tasks={e.agreement_id: e for e in entries}))


def _score(body: EntityState) -> GoalScore:
    return AgreedTaskScorer().score(body, make_state(entities=(body,), tick=TICK))


def test_the_walk_to_the_told_place_names_no_body() -> None:
    """The bid walks to the told place under the agreement's own target id."""
    bid = _score(_helper(_entry()))
    settings = ask_settings()
    assert bid.utility == settings.help_bid_base + settings.help_bid_per_trust * 0.5
    assert (bid.kind, bid.target_id, bid.target_pos) == (GoalKind.AGREED_TASK, agreed_target_id("cnt_1"), PLACE)
    assert bid.target_entity_id is None
    assert bid.metadata == {"obj_kind": ObjectiveKind.REACH_LOCATION}


@pytest.mark.parametrize("body", [
    _helper(),                                      # nothing agreed to
    _helper(_entry(place=None)),                    # no place to walk to
    _helper(_entry(until=TICK)),                    # the entry is due
    _helper(_entry(), x=PLACE[0]),                  # already there
])
def test_nothing_is_bid_without_a_walk_to_make(body: EntityState) -> None:
    """No entry, no place, a due entry or an arrived body bids 0."""
    assert _score(body).utility == 0.0


def test_the_oldest_live_entry_is_worked_for_first() -> None:
    """Accepted tick decides, then the agreement id."""
    newer = _entry("cnt_a", place=OTHER_PLACE, accepted=95)
    assert _score(_helper(newer, _entry("cnt_b", accepted=80))).target_pos == PLACE
    assert _score(_helper(newer, _entry("cnt_b", accepted=95))).target_pos == OTHER_PLACE


def test_a_walk_the_body_has_given_up_on_is_not_bid() -> None:
    """A give-up filed under this walk's purpose closes the place."""
    body = refuse(_helper(_entry()), (int(PLACE[0]), int(PLACE[1])), purpose=objective_walk_purpose(GoalKind.AGREED_TASK), until=TICK + 100)
    assert _score(body).utility == 0.0


@pytest.mark.parametrize("bond, history, trust", [
    (SocialBond(target_id=ASKER, sentiment=1.0), {ASKER: 0.1}, 1.0),
    (SocialBond(target_id=ASKER, sentiment=-1.0), {ASKER: 0.9}, 0.0),
    (None, {ASKER: 0.8}, 0.8),
    (None, {}, 0.5),
])
def test_the_bid_rises_with_the_helpers_own_trust_in_the_asker(bond: Optional[SocialBond],history: dict, trust: float) -> None:
    """The bond is read first, then the trust history, else one half."""
    body = _helper(_entry())
    body = dataclasses.replace(body, social=dataclasses.replace(body.social, bonds={} if bond is None else {ASKER: bond}, trust_history=history))
    settings = ask_settings()
    assert _score(body).utility == pytest.approx(settings.help_bid_base + settings.help_bid_per_trust * trust)


def test_the_two_bid_numbers_come_from_the_data(monkeypatch: pytest.MonkeyPatch) -> None:
    """Other numbers give the score they make."""
    other = dataclasses.replace(ask_settings(), help_bid_base=3.0, help_bid_per_trust=10.0)
    assert isinstance(other, AskSettings)
    monkeypatch.setattr(agreed_task_goal, "ask_settings", lambda: other)
    assert _score(_helper(_entry())).utility == 8.0
