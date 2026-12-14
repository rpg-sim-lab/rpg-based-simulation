"""`tension_active` scores when a faction's ambient tension rises past the DEFEND_BORDER level.

The emitters (FactionShaper, and the rollback extractor) set `threshold_crossed`; FactionScorer only reads it.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.state import FactionState
from src.core.updates import FactionUpdate
from src.observability.event_shapers import FactionShaper
from src.observability.extraction.faction import faction_update_events
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.score_record import ScoringContext
from src.simulation_quality.scorers.faction import FactionScorer


def _prior(**tension: float) -> SimpleNamespace:
    return SimpleNamespace(
        factions={fid: FactionState(faction_id=fid, tension_level=level) for fid, level in tension.items()},
        regions={},
    )


def _rises(*faction_ids: str) -> SimpleNamespace:
    """One +0.1 FactionUpdate per id, the shape FactionAwarenessService emits per depleted resource."""
    return SimpleNamespace(
        faction_updates=[FactionUpdate(faction_id=fid, tension_delta=0.1) for fid in faction_ids],
        world_events_add=[],
    )


def _shaper(prior: SimpleNamespace, update: SimpleNamespace) -> list:
    return FactionShaper().shape(prior, update, tick=10)


def _extractor(prior: SimpleNamespace, update: SimpleNamespace) -> list:
    ctx = SimpleNamespace(prior_state=prior, current_state=prior, update=update, tick=10, push_shapers_active=False)
    return faction_update_events(ctx)


EMITTERS = pytest.mark.parametrize("emit", [_shaper, _extractor], ids=["shaper", "rollback_extractor"])


def _crossed(events: list) -> list:
    return [e.payload["faction_id"] for e in events if e.payload.get("threshold_crossed")]


@EMITTERS
def test_rise_past_the_level_scores_tension_active(emit, scoring_weights) -> None:
    FactionShaper.reset_run_state()
    events = emit(_prior(f1=0.5), _rises("f1"))
    scorer = FactionScorer(scoring_weights)
    context = ScoringContext(
        run_id="test", current_tick=10, entity_count=1, pillar_scores={p: 0.0 for p in PillarId},
        pillar_event_counts={p: 0 for p in PillarId}, window_tag_counts={p: {} for p in PillarId},
    )
    records = [
        scorer.score(SimpleNamespace(event_id="e", event_type=e.event_type, tick=e.tick, entity_id=None, payload=e.payload), context)
        for e in events
    ]
    assert [r.tags for r in records if r is not None] == [("tension_active",)]


@EMITTERS
def test_reaching_the_level_exactly_is_not_a_crossing(emit) -> None:
    assert _crossed(emit(_prior(f1=0.4), _rises("f1"))) == []


@EMITTERS
def test_faction_already_above_the_level_never_crosses(emit) -> None:
    assert _crossed(emit(_prior(f1=0.8), _rises("f1", "f1"))) == []


@EMITTERS
def test_two_rises_past_the_level_in_one_tick_cross_once(emit) -> None:
    assert _crossed(emit(_prior(f1=0.4, f2=0.0), _rises("f1", "f1", "f1", "f2"))) == ["f1"]


@EMITTERS
def test_rise_on_a_later_tick_does_not_cross_again(emit) -> None:
    assert _crossed(emit(_prior(f1=0.6), _rises("f1"))) == []


@EMITTERS
def test_unknown_faction_starts_from_zero(emit) -> None:
    assert _crossed(emit(_prior(), _rises("f9"))) == []
