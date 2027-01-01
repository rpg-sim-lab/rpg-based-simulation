"""A held flight keeps its pursuer engaged (owner #1093 8025134361; step 2.1). The threat lists are pinned to the foe where a row is about its standing only."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.decision_bids import Proposal, ThreatStanding
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.engine.decision import danger_reading
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from tests.unit.engine.decision.helpers import DAY, FOE, ME, OTHER, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _holding(me, action=HeldAction.FLEE):
    return replace(me, task=replace(me.task, held_intent=HeldIntent(action, IntentSubject(SubjectKind.BODY, (FOE,)), DAY - 5)))


def _closer(foe):
    """The foe after a step this tick from one tile further east."""
    x, y = foe.navigation.position
    return replace(foe, navigation=replace(foe.navigation, last_position=(x + 1.0, y), last_moved_tick=DAY))


def _list_foe(monkeypatch):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset({FOE}))


def _standings(world, me, *others):
    return [(t.body.id, t.standing) for t in read_danger(me, scene(world, me, *others)).threats]


def test_a_closing_step_holds_the_flight_beyond_the_threat_range(world, templates):
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, _closer(fighter(templates, FOE, 17))) == [(FOE, ThreatStanding.ENGAGED)]


def test_an_adjacent_foe_holds_the_flight_without_a_step(world, templates):
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, fighter(templates, FOE, 11)) == [(FOE, ThreatStanding.ENGAGED)]


def test_a_still_foe_beyond_the_threat_range_does_not_hold_it(world, templates):
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, fighter(templates, FOE, 17)) == []


def _mid_swing_at_me(foe):
    """The foe in a swing at me, begun two ticks ago and standing still for it."""
    return replace(foe, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, ME), DAY - 2, DAY + 3))


def test_a_pursuer_in_its_swing_at_me_holds_the_flight_beyond_the_threat_range(world, templates):
    me = _holding(fighter(templates, ME, 10))
    assert _standings(world, me, _mid_swing_at_me(fighter(templates, FOE, 16))) == [(FOE, ThreatStanding.ENGAGED)]


@pytest.mark.parametrize("ago, holds", [(10, True), (11, False)], ids=["in_the_window", "aged_out"])
def test_a_recent_hit_holds_the_flight_beyond_the_threat_range_until_the_window_ends(world, templates, ago, holds):
    me = _holding(struck(fighter(templates, ME, 10), FOE, ago=ago))
    assert _standings(world, me, fighter(templates, FOE, 16)) == ([(FOE, ThreatStanding.ENGAGED)] if holds else [])


def test_a_wound_alone_holds_no_flight_from_an_idle_far_enemy(world, templates, monkeypatch):
    _list_foe(monkeypatch)
    me = _holding(fighter(templates, ME, 10, hp=5))
    assert _standings(world, me, fighter(templates, FOE, 17)) == [(FOE, ThreatStanding.NEAR)]


@pytest.mark.parametrize("action, standing, total", [(HeldAction.FLEE, ThreatStanding.ENGAGED, 180.0), (HeldAction.KEEP_AWAY, ThreatStanding.CLOSING, 150.0)],
                         ids=["flee", "keep_away"])
def test_only_a_held_flight_stays_engaged_after_the_last_blow_has_aged_out(world, templates, monkeypatch, action, standing, total):
    _list_foe(monkeypatch)
    me = _holding(struck(fighter(templates, ME, 10), FOE, ago=22), action)
    reading = read_danger(me, scene(world, me, _closer(fighter(templates, FOE, 13))))
    assert [t.standing for t in reading.threats] == [standing]
    assert reading.total == pytest.approx(total)


def test_the_held_flight_goes_on_against_eating(world, templates, monkeypatch):
    _list_foe(monkeypatch)
    me = _holding(struck(fighter(templates, ME, 10), FOE, ago=22))
    state = scene(world, me, _closer(fighter(templates, FOE, 13)))
    eat = Proposal(HeldAction.EAT_HERE, IntentSubject(SubjectKind.PLACE, (1,)), 155.0)
    assert decide(me, state, read_danger(me, state), others=(eat,)).choice.winner.proposal.action is HeldAction.FLEE


def test_two_idle_threats_give_no_more_than_the_near_danger(world, templates, monkeypatch):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset({FOE, OTHER}))
    me = fighter(templates, ME, 10)
    reading = read_danger(me, scene(world, me, fighter(templates, FOE, 11), fighter(templates, OTHER, 9)))
    assert len(reading.threats) == 2 and 0.0 < reading.total <= 50.0
