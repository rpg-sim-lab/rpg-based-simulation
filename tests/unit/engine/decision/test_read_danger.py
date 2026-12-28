"""``read_danger``, the scored brain's one reading of danger (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). Nothing calls it yet."""
from __future__ import annotations

import pytest

from src.core.decision_bids import ThreatStanding
from src.engine.decision import danger_reading
from src.engine.decision.danger_reading import read_danger
from src.engine.engagement_hold import engagement_hold_ticks
from tests.unit.engine.decision.helpers import FOE, ME, OTHER, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    monkeypatch.setattr("src.engine.decision.danger_reading.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.power_judgement.power_settings", lambda: RULES)


def test_an_equal_body_that_struck_within_the_hold_and_reach_is_engaged(world, templates):
    me, foe = struck(fighter(templates, ME, 10), FOE), fighter(templates, FOE, 11)
    reading = read_danger(me, scene(world, me, foe))
    assert [(t.body.id, t.standing, t.band_gap, t.struck_me) for t in reading.threats] == [(FOE, ThreatStanding.ENGAGED, 0, True)]
    assert reading.total == pytest.approx(180.0)


@pytest.mark.parametrize("x, ago_over_the_hold", [(19, 0), (11, 1)], ids=["beyond_reach", "older_than_the_hold"])
def test_a_blow_from_out_of_reach_or_long_ago_does_not_engage(world, templates, x, ago_over_the_hold):
    ago = engagement_hold_ticks() + ago_over_the_hold if ago_over_the_hold else 0
    me, foe = struck(fighter(templates, ME, 10), FOE, ago=ago), fighter(templates, FOE, x)
    reading = read_danger(me, scene(world, me, foe))
    assert all(t.standing is not ThreatStanding.ENGAGED for t in reading.threats)


def test_nobody_in_view_is_no_danger(world, templates):
    me = fighter(templates, ME, 10)
    reading = read_danger(me, scene(world, me))
    assert reading.threats == () and reading.total == 0.0


def test_each_threat_is_judged_once_by_the_reading(world, templates, monkeypatch):
    calls = []
    real = danger_reading.judge_power
    monkeypatch.setattr(danger_reading, "judge_power", lambda observer, other, *a, **k: calls.append(other.id) or real(observer, other, *a, **k))
    me, foe, second = struck(fighter(templates, ME, 10), FOE, OTHER), fighter(templates, FOE, 11), fighter(templates, OTHER, 9)
    read_danger(me, scene(world, me, foe, second))
    assert calls == [FOE, OTHER]
