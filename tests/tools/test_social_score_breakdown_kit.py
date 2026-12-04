"""The SOCIAL breakdown kit measures what it claims (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED).

Offline: a real replay hub fed hand-made envelopes (no engine run), and the summary over two hand-made arm documents.
"""
from __future__ import annotations

import importlib.util
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

from src.observability.events import ObservabilityEventEnvelope
from src.simulation_quality.pillars import PillarId
from tools.calibrate_simq import _build_hub, _load_weights

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, KIT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


spy = _load("social_score_tally_spy")
summary = _load("social_score_breakdown_summary")


def _env(event_id: str, tick: int, event_type: str, payload: dict | None = None) -> ObservabilityEventEnvelope:
    return ObservabilityEventEnvelope(event_id=event_id, run_id="r", tick=tick, entity_id=1, event_type=event_type, event_category="social",
                                      severity="INFO", source_system="test", message="", payload=payload or {})


@pytest.fixture()
def replay(tmp_path: Path) -> Iterator[tuple]:
    """A real replay hub from the worktree, its SOCIAL accumulator wrapped by the kit's tally."""
    hub, persistence = _build_hub(_load_weights("urban_political"), str(tmp_path), "r")
    tally = spy.SocialTally()
    accumulator = hub._accumulators[PillarId.SOCIAL]
    tally.wrap(accumulator)
    yield hub, tally, accumulator
    persistence.shutdown()


def test_the_tally_sums_to_raw_score_and_excludes_a_redelivery(replay: tuple) -> None:
    hub, tally, accumulator = replay
    events = [_env("e1", 10, "contract_completed"), _env("e2", 20, "contract_expired_offer"), _env("e3", 150, "contract_offer_accepted"),
              _env("e3", 150, "contract_offer_accepted"),  # a redelivery: add() refuses it and raw_score does not count it
              _env("e4", 160, "contract_offer_created"), _env("e5", 400, "reputation_delta", {"delta": 0.2})]  # both unscored
    for env in events:
        hub.on_envelope(env)
    snap = hub.get_quality_report().pillars["SOCIAL"]
    rows = tally.per_tag(snap.raw_score)

    assert snap.raw_score == 6.0 - 1.0 + 2.0
    assert tally.add_false == 1 and tally.add_calls == 4
    assert spy.positive_control(tally, snap, spy.normaliser(hub._tick, accumulator.last_event_tick)) == []
    assert rows["contract_complete"]["count"] == 1 and rows["offer_dead"]["sum_delta"] == -1.0
    assert rows["negotiation_active"]["by_event_type"] == {"contract_offer_accepted": 1}
    assert rows["negotiation_active"]["first_tick"] == 150 and rows["negotiation_active"]["bins_count"] == {"100": 1}
    for window_rule in ("cooperation_dormant", "reputation_flat"):
        assert rows[window_rule]["count"] == 0  # kept as a row at zero


def test_the_normaliser_matches_the_report_builder() -> None:
    assert spy.normaliser(1000, 990) == 990
    assert spy.normaliser(1000, 100) == 250  # tick // 4 floor
    assert spy.normaliser(1000, 0) == 1000


def test_the_positive_control_names_a_mismatch(replay: tuple) -> None:
    hub, tally, accumulator = replay
    hub.on_envelope(_env("e1", 10, "contract_completed"))
    tally.records.append(("contract_complete", "contract_completed", 6.0, 10))  # a record raw_score never saw
    snap = hub.get_quality_report().pillars["SOCIAL"]
    problems = spy.positive_control(tally, snap, spy.normaliser(hub._tick, accumulator.last_event_tick))
    assert any("summed deltas" in p for p in problems) and any("kept records" in p for p in problems)


def _arm(per_tag: dict, normalized: float) -> dict:
    return {"tree": "t", "run_id": "r", "positive_control": "PASS", "problems": [], "add_returned_false": 0, "scorer_errors": {}, "tree_changed_count": 0,
            "social": {"raw_score": 0.0, "event_count": 0, "negative_count": 0, "last_event_tick": 990, "tick": 1000, "denominator": 990,
                       "normalized_score": normalized, "grade": "S"},
            "per_tag": per_tag, "event_histogram": {"contract_completed": 2, "lifecycle": 5}, "translated_histogram": {"level_up": 3, "contract_completed": 2}}


def _row(total: float, bins: dict) -> dict:
    return {"count": sum(bins.values()), "sum_delta": total, "share_of_raw": None, "first_tick": 0, "last_tick": 900, "by_event_type": {},
            "bins_count": bins, "bins_delta": {k: total / len(bins) for k in bins}}


def test_the_summary_ranks_the_largest_moves_and_checks_the_recorded_scores() -> None:
    a = _arm({"cooperation_active": _row(400.0, {"0": 100}), "contract_complete": _row(60.0, {"0": 10}), "offer_dead": _row(-5.0, {"0": 5})}, 42.108)
    b = _arm({"cooperation_active": _row(100.0, {"0": 25}), "contract_complete": _row(90.0, {"0": 15}), "offer_dead": _row(-5.0, {"0": 5})}, 31.5994)

    assert summary.movers(a, b) == ["cooperation_active", "contract_complete"]  # an unmoved tag is not a mover
    text = summary.render(a, b, 42.108, 31.599)
    assert "normalized_score 42.108000 vs expected 42.108: PASS" in text
    assert "31.599400 vs expected 31.599: PASS" in text
    assert "| level_up | 0 | 0 |" not in text and "| level_up | 3 | 3 | +0 |" in text
    assert "1. cooperation_active: -300.000" in text
    assert "FAIL" in summary.expected_line("B", b, 31.7)
