"""One reading of the present threat (TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES): the same judging work as before, the facts per body, and no second builder."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from src.engine.decision import threat_reading
from src.engine.decision.threat_reading import read_threats
from tests.helpers.judgement import clock
from tests.unit.engine.test_threat_terms_grid import _foe, _me

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("foes, judged", [([], 0), ([_foe(8)], 0), ([_foe(4)], 1), ([_foe(1), _foe(3, eid=3), _foe(5, eid=4)], 2)], ids=["none", "far", "at_range", "two_of_three_near"])
def test_power_is_judged_once_for_each_hostile_within_threat_range(monkeypatch, foes, judged):
    calls = []
    real = threat_reading.judge_power
    monkeypatch.setattr(threat_reading, "judge_power", lambda *a, **k: calls.append(1) or real(*a, **k))
    read_threats(_me(), foes, clock(tick=1))
    assert len(calls) == judged


def test_each_body_is_described_in_the_order_it_was_passed():
    reading = read_threats(_me(), [_foe(4, was_at=6), _foe(1, eid=3)], clock(tick=1))
    assert [(f.entity_id, f.distance, f.adjacent, f.coming_for_me, f.closing) for f in reading.threats] == [(2, 4.0, False, True, True), (3, 1.0, True, False, False)]
    assert reading.is_present


def test_a_wounded_body_with_no_hostile_has_a_term_and_no_present_threat():
    assert not read_threats(_me(hp=60), [], clock(tick=1)).is_present


def test_nothing_else_in_src_builds_the_term_list():
    home = ROOT / "src" / "engine" / "decision" / "threat_reading.py"
    builders = [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "src").rglob("*.py")) if p != home and re.search(r"ThreatTerm\b", p.read_text(encoding="utf-8"))]
    assert builders == []
