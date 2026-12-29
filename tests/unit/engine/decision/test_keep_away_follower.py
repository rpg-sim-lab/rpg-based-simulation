"""A body kept away from goes on being minded while it follows (divergence 2.344). Rows about one threat's standing; ``_listed_ids`` is pinned
where a row needs the lists to name the foe."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.decision_bids import ThreatStanding
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.engine.decision import danger_reading
from src.engine.decision.danger_reading import read_danger
from src.engine.engagement_hold import closing_recent_ticks
from tests.unit.engine.decision.helpers import (
    DAY,
    FOE,
    ME,
    OTHER,
    fighter,
    scene,
    struck,
)
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    for module in ("decision.danger_reading", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)


@pytest.fixture
def listed(monkeypatch):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset({FOE}))


def _holding(me, action=HeldAction.KEEP_AWAY, idents=(FOE,)):
    return replace(me, task=replace(me.task, held_intent=HeldIntent(action, IntentSubject(SubjectKind.BODY, idents), DAY - 5)))


def _stepped(body, *, from_dx, ago=0):
    """``body`` after a step ``ago`` ticks ago from ``from_dx`` tiles east of where it stands."""
    x, y = body.navigation.position
    return replace(body, navigation=replace(body.navigation, last_position=(x + from_dx, y), last_moved_tick=DAY - ago))


def _standings(world, me, *others):
    return [(t.body.id, t.standing) for t in read_danger(me, scene(world, me, *others)).threats]


@pytest.mark.parametrize("x", [15, 17])
@pytest.mark.parametrize("ago", [0, 1])
def test_a_coming_follower_reads_near_beyond_the_threat_range(world, templates, listed, x, ago):
    me = _holding(fighter(templates, ME, 10))
    reading = read_danger(me, scene(world, me, _stepped(fighter(templates, FOE, x), from_dx=1.0, ago=ago)))
    assert [(t.body.id, t.standing) for t in reading.threats] == [(FOE, ThreatStanding.NEAR)]
    assert reading.total > 0


def test_a_follower_the_lists_no_longer_name_is_still_minded(world, templates, monkeypatch):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset())
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, _stepped(fighter(templates, FOE, 17), from_dx=1.0)) == [(FOE, ThreatStanding.NEAR)]
    assert _standings(world, me, fighter(templates, FOE, 17)) == []


def test_a_follower_that_stopped_is_only_in_view(world, templates, listed):
    me = _holding(fighter(templates, ME, 10))
    stopped = _stepped(fighter(templates, FOE, 15), from_dx=1.0, ago=closing_recent_ticks() + 1)
    assert _standings(world, me, stopped) == [(FOE, ThreatStanding.IN_VIEW)]


def test_the_subjects_own_step_towards_a_standing_body_counts_for_nothing(world, templates, listed):
    me = _holding(_stepped(fighter(templates, ME, 10), from_dx=-1.0))
    assert _standings(world, me, fighter(templates, FOE, 15)) == [(FOE, ThreatStanding.IN_VIEW)]


def test_a_body_the_hold_does_not_name_is_only_in_view(world, templates, listed):
    me = _holding(fighter(templates, ME, 10), idents=(OTHER,))
    assert _standings(world, me, _stepped(fighter(templates, FOE, 15), from_dx=1.0)) == [(FOE, ThreatStanding.IN_VIEW)]


def test_a_follower_within_the_threat_range_stays_closing(world, templates, listed):
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, _stepped(fighter(templates, FOE, 13), from_dx=1.0)) == [(FOE, ThreatStanding.CLOSING)]


def test_a_held_flight_keeps_its_pursuer_engaged(world, templates, listed):
    me = _holding(fighter(templates, ME, 10), HeldAction.FLEE)
    assert _standings(world, me, _stepped(fighter(templates, FOE, 15), from_dx=1.0)) == [(FOE, ThreatStanding.ENGAGED)]


def test_of_two_bodies_kept_away_from_only_the_one_that_follows_is_near(world, templates, monkeypatch):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset({FOE, OTHER}))
    me = _holding(fighter(templates, ME, 10), idents=(FOE, OTHER))
    follower, standing = _stepped(fighter(templates, FOE, 15), from_dx=1.0), fighter(templates, OTHER, 4)
    assert _standings(world, me, follower, standing) == [(FOE, ThreatStanding.NEAR), (OTHER, ThreatStanding.IN_VIEW)]


def test_a_follower_that_struck_stays_engaged(world, templates, listed):
    me = _holding(struck(fighter(templates, ME, 10), FOE, ago=1))
    assert _standings(world, me, _stepped(fighter(templates, FOE, 13), from_dx=1.0)) == [(FOE, ThreatStanding.ENGAGED)]


def test_a_dead_body_kept_away_from_is_no_threat(world, templates, listed):
    me = _holding(fighter(templates, ME, 10))
    fallen = _stepped(fighter(templates, FOE, 15), from_dx=1.0)
    assert _standings(world, me, fallen) == [(FOE, ThreatStanding.NEAR)]
    assert _standings(world, me, replace(fallen, combat=replace(fallen.combat, alive=False, hp=0))) == []
