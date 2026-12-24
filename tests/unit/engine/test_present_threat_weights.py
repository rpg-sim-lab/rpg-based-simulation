"""OUTMATCHED reads the power seam (M1 item 2 PR2, R2): each near hostile weighs ``band_step`` to its band difference over the subject, and the sum is compared with the data's ratio."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.engine.decision.threat_reading import ThreatTerm, read_threats
from tests.unit.engine.test_power_judgement import DAY, RULES, body, state_of, templates, world  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    monkeypatch.setattr("src.engine.decision.threat_reading.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.power_judgement.power_settings", lambda: RULES)


def _outmatched(world, templates, own_band, hostile_bands):
    me = body(templates["human"], 1, 10, band=own_band, known=tuple(range(2, 2 + len(hostile_bands))))  # it knows each hostile, so the band is read, not believed
    hostiles = [body(templates["human"], 2 + i, 12, band=band, faction="goblins") for i, band in enumerate(hostile_bands)]
    state = state_of(world, me, *hostiles, when=DAY)
    return ThreatTerm.OUTMATCHED in read_threats(me, hostiles, state).terms


@pytest.mark.parametrize(
    "own, hostile_bands, outmatched",
    [
        (1, [1], False),  # one equal hostile weighs 1.0 < 1.5
        (1, [1, 1], True),  # two equal weigh 2.0
        (1, [2], True),  # one band stronger weighs 1.5
        (2, [1, 1, 1], True),  # three a band weaker: 3 / 1.5 = 2.0
        (2, [1, 1], False),  # two a band weaker: 1.33
        (3, [0], False),
    ],
)
def test_the_near_hostiles_weights_are_summed_against_the_data_ratio(world, templates, own, hostile_bands, outmatched):
    assert _outmatched(world, templates, own, hostile_bands) is outmatched


def test_a_ratio_in_the_data_moves_the_line(world, templates, monkeypatch):
    monkeypatch.setattr("src.engine.decision.threat_reading.power_settings", lambda: replace(RULES, outmatch_ratio=3.0))
    assert not _outmatched(world, templates, 1, [1, 1])
