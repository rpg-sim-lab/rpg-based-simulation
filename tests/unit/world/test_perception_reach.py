"""Perception lengthens every scored sense and not touch (TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.content.danger_settings import danger_settings
from src.content.repository import CatalogRepository
from src.core.state import AttributeComponent
from src.world.perception.gate import _SENSE_TO_SIGNAL, PerceptionGate

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

# A very high sense of a very high signal at the plain alertness scores 0.75 x the distance factor: it stops where 1 - 0.04 x d / f falls below 0.2.
STOP_AT_FACTOR_ONE = 20.0


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _body(perception: int, species: str = "human"):
    return SimpleNamespace(kind=species, identity=SimpleNamespace(properties={"species_id": species}), attributes=AttributeComponent(perception=perception))


@pytest.mark.parametrize("sense", sorted(_SENSE_TO_SIGNAL))
@pytest.mark.parametrize("perception,factor", [(3, 1.0), (5, 1.0), (15, 1.1), (30, 1.25), (90, 1.25)])
def test_each_sense_stops_that_much_farther(catalog, monkeypatch, sense, perception, factor):
    gate = PerceptionGate(catalog)
    monkeypatch.setattr(gate, "_load_sense_strengths", lambda entity: ({sense: "very_high"}, "test", True))
    signals = {_SENSE_TO_SIGNAL[sense]: "very_high"}
    stop = STOP_AT_FACTOR_ONE * factor
    assert gate.can_perceive(_body(perception), signals, {"distance": stop - 0.1}).perceived
    assert not gate.can_perceive(_body(perception), signals, {"distance": stop + 0.1}).perceived


@pytest.mark.parametrize("perception", [3, 5])
def test_at_five_or_below_the_result_is_that_of_a_source_without_attributes(catalog, perception):
    gate = PerceptionGate(catalog)
    bare = SimpleNamespace(kind="human", identity=SimpleNamespace(properties={"species_id": "human"}))
    for distance in range(0, 30):
        context = {"distance": float(distance), "reach": float(distance), "night": True}
        assert gate.can_perceive(_body(perception), {"visibility": "high", "noise": "high"}, context) == gate.can_perceive(
            bare, {"visibility": "high", "noise": "high"}, context)


def test_touch_is_not_lengthened(catalog):
    gate = PerceptionGate(catalog)
    assert not gate.can_perceive(_body(90), {}, {"distance": 2.0, "reach": 2.0}).perceived
    assert gate.can_perceive(_body(90), {}, {"distance": 1.0, "reach": 1.0}).signals_used == ["touch"]


def test_a_cry_is_heard_farther(catalog):
    gate = PerceptionGate(catalog)
    cry = {"noise": danger_settings(catalog).cry_noise_level}

    def farthest(perception: int) -> int:
        return max(d for d in range(0, 60) if gate.can_perceive(_body(perception), cry, {"distance": float(d)}).perceived)

    assert farthest(25) > farthest(5) == farthest(3)


@pytest.mark.parametrize("perception,seen", [(5, 6), (15, 7), (25, 7), (30, 8)])  # 6.5, 7.2, 7.8 and 8.1 tiles
def test_a_person_at_night_sees_another_this_far(catalog, perception, seen):
    gate = PerceptionGate(catalog)
    sight = {"visibility": "high"}
    assert gate.can_perceive(_body(perception), sight, {"distance": float(seen), "night": True}).perceived
    assert not gate.can_perceive(_body(perception), sight, {"distance": float(seen + 1), "night": True}).perceived
