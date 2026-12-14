"""The time-of-day curve and its goal table (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE)."""
from __future__ import annotations

import pytest

from src.content.activity_settings import ActivitySettingsError, activity_settings
from src.content.repository import CatalogRepository
from src.core.activity import TICKS_PER_HOUR, Rhythm, activity_level, time_factor
from src.core.calendar import TICKS_PER_DAY
from src.core.strategic import GoalKind
from src.engine.need_pull import sleep_pull
from src.engine.sleep_debt import COLLAPSE_LINE

BLOCKER_CEILING = 103.8  # the strongest ordinary goal measured (resolve_blocker), as in test_need_pull
TWILIGHT = 150
PEAK = 15 * TICKS_PER_HOUR
DEEPEST = (PEAK + TICKS_PER_DAY // 2) % TICKS_PER_DAY


@pytest.fixture(scope="module")
def settings():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return activity_settings(repo)


def test_activity_is_one_at_the_peak_zero_in_deepest_rest_and_half_at_each_crossing():
    assert activity_level(PEAK, PEAK, TWILIGHT) == 1.0
    assert activity_level(DEEPEST, PEAK, TWILIGHT) == 0.0
    for crossing in (PEAK - TICKS_PER_DAY // 4, PEAK + TICKS_PER_DAY // 4):
        assert activity_level(crossing % TICKS_PER_DAY, PEAK, TWILIGHT) == pytest.approx(0.5)


def test_strength_zero_is_exactly_one_at_every_hour():
    assert all(time_factor(t, PEAK, Rhythm(0.0, 1.0, 0.2), TWILIGHT) == 1.0 for t in range(TICKS_PER_DAY))


def test_the_factor_never_exceeds_one_takes_the_two_values_at_the_ends_and_has_no_step():
    values = [time_factor(t, PEAK, Rhythm(1.0, 1.0, 0.2), TWILIGHT) for t in range(TICKS_PER_DAY + 1)]
    assert max(values) <= 1.0
    assert values[PEAK] == pytest.approx(1.0) and values[DEEPEST] == pytest.approx(0.2)
    assert max(abs(b - a) for a, b in zip(values, values[1:])) < 0.01


def test_the_factor_repeats_every_day():
    for t in range(0, TICKS_PER_DAY, 37):
        assert time_factor(t, PEAK, Rhythm(1.0, 1.0, 0.2), TWILIGHT) == time_factor(t + 3 * TICKS_PER_DAY, PEAK, Rhythm(1.0, 1.0, 0.2), TWILIGHT)


def test_the_shipped_table_lists_every_goal_kind(settings):
    assert set(settings.goals) == {kind.value for kind in GoalKind}


def test_at_the_active_peak_a_sleep_still_outranks_the_highest_blocker_goal_before_the_collapse_line(settings):
    # time of day turns the base down, never the pull a pressing debt adds: a body cannot be held awake to the collapse by a strong goal
    active, rest = settings.goals[GoalKind.FATIGUE.value]
    factor = time_factor(PEAK, PEAK, Rhythm(1.0, active, rest), settings.twilight_ticks)
    debt = 95.0
    pull = sleep_pull(debt, debt, 0.05, 0.0) - debt
    assert debt < COLLAPSE_LINE and debt * factor + pull > BLOCKER_CEILING


def test_at_two_in_the_morning_a_human_is_at_rest_and_a_wolf_is_active_and_at_two_in_the_afternoon_the_reverse(settings):
    repo = CatalogRepository("data/content")
    repo.load_all()

    def factor(kind, goal, hour):
        species = repo.species[kind]
        return time_factor(hour * TICKS_PER_HOUR, species.active_peak_hour * TICKS_PER_HOUR, Rhythm(species.rhythm_strength, *settings.goals[goal.value]), settings.twilight_ticks)

    assert (factor("human", GoalKind.FATIGUE, 2), factor("wolf", GoalKind.FATIGUE, 2)) == pytest.approx((1.0, 0.6))
    assert (factor("human", GoalKind.HARVESTING, 2), factor("wolf", GoalKind.HARVESTING, 2)) == pytest.approx((0.2, 1.0))
    assert (factor("human", GoalKind.FATIGUE, 14), factor("wolf", GoalKind.FATIGUE, 14)) == pytest.approx((0.6, 1.0))
    assert factor("slime", GoalKind.HARVESTING, 2) == 1.0


def test_a_table_missing_a_goal_kind_is_refused(settings):
    record = type("Record", (), {"twilight_ticks": TWILIGHT, "goals": {}})()
    catalog = type("Catalog", (), {"activity_settings": {"activity_settings": record}})()
    with pytest.raises(ActivitySettingsError):
        activity_settings(catalog)
