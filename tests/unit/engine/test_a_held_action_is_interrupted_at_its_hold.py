"""The one interruption rule (owner #1093 7652092887; TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE). Sleepers only; hunger is the first stimulus."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.content.interruption_settings import InterruptionSettingsError, interruption_settings
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.state import TaskComponent
from src.engine.interruption import STRENGTH_OF, is_interrupted
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
from src.engine.scheduler import NEED_WAKE_CADENCE


@pytest.fixture(scope="module")
def settings():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return interruption_settings(repo)


def _body(hunger, eid=1):
    body = V2EntityBuilder(eid).kind("hero").biological(hunger=hunger, sleep_debt=0.0).build()
    return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def test_the_shipped_sleep_hold_and_hunger_interval_are_the_wake_there_was_before(settings):
    assert settings.holds["sleep"] == ESCALATION_ONSET * HUNGER_LINE
    assert settings.stimuli["hunger"].check_every_ticks == NEED_WAKE_CADENCE


def test_every_stimulus_in_the_data_has_a_reading(settings):
    assert set(settings.stimuli) <= set(STRENGTH_OF)


@pytest.mark.parametrize("hunger,expected", [(56.9, False), (57.0, True), (100.0, True)])
def test_a_sleeper_is_interrupted_at_or_above_its_hold_on_its_check_tick(hunger, expected):
    body = _body(hunger)
    assert [is_interrupted(body, t, "sleep") for t in range(9, 9 + NEED_WAKE_CADENCE)].count(True) == int(expected)


def test_a_catalog_without_the_record_is_refused():
    with pytest.raises(InterruptionSettingsError):
        interruption_settings(SimpleNamespace(interruption_settings={}))
