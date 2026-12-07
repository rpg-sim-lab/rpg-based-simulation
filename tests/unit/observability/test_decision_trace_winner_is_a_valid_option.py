"""
tests/unit/observability/test_decision_trace_winner_is_a_valid_option.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP, test plan T7: the adventure decision trace names the option that
AdventureDecisionService.decide() picks (the best VALID option), never a blocked one. Before the fix the writer ranked all scored
options by score alone, so a blocked option that outscored every valid one was written as the winner.
"""
from __future__ import annotations

import json
import os
import tempfile

import pytest

from src.domains.adventure.schema import AdventureRouteOption, RouteFamily
from src.observability.cognition.decision_trace_writer import DecisionTraceWriter, set_active_writer
from src.observability.config import ObservabilityConfig, ObservabilityMode


@pytest.fixture(autouse=True)
def _light_mode():
    ObservabilityConfig.set_override_mode(ObservabilityMode.LIGHT)
    yield
    ObservabilityConfig.clear_all_overrides()
    set_active_writer(None)


def _option(family, score, confidence=0.8, expected_benefit=0.3, blockers=()):
    return AdventureRouteOption(
        family=family, score=score, confidence=confidence, expected_benefit=expected_benefit, expected_risk=0.1, blockers=blockers,
    )


def _trace(options):
    with tempfile.TemporaryDirectory() as run_dir:
        writer = DecisionTraceWriter(run_dir=run_dir)
        writer.write_trace(entity_id=1, tick=4, scored_routes=options)
        cached = writer.get_latest_goal_scores(1)
        writer.close()
        record = json.loads(open(os.path.join(run_dir, "decision_trace.jsonl")).read())
    return record, cached


def test_a_blocked_option_that_outscores_every_valid_one_is_not_the_winner():
    blocked_high = _option(RouteFamily.RECOVER, 0.9, blockers=("no_inn",))
    valid_a = _option(RouteFamily.GATHER_RESOURCE, 0.6)
    valid_b = _option(RouteFamily.CRAFT_UPGRADE, 0.5)
    record, cached = _trace([blocked_high, valid_a, valid_b])

    assert [r["route_kind"] for r in record["routes"]] == ["gather_resource", "craft_upgrade", "recover"]
    assert [r["selected"] for r in record["routes"]] == [True, False, False]
    assert [r["blocked"] for r in record["routes"]] == [False, False, True]
    assert record["source_goal_score"] == pytest.approx(0.6)
    assert [(e["goal_id"], e["rank"]) for e in record["runner_up_scores"]] == [("craft_upgrade", 2)]
    assert [e["goal_id"] for e in cached] == ["gather_resource", "craft_upgrade"]  # the inspector cache follows the same rule


def test_when_every_option_is_blocked_no_route_is_selected():
    record, cached = _trace([
        _option(RouteFamily.RECOVER, 0.9, blockers=("no_inn",)),
        _option(RouteFamily.BUY_UPGRADE, 0.7, blockers=("no_gold",)),
    ])
    assert [r["selected"] for r in record["routes"]] == [False, False]
    assert [r["blocked"] for r in record["routes"]] == [True, True]
    assert record["source_goal_score"] is None
    assert record["runner_up_scores"] == []
    assert cached == []


def test_equal_scores_are_broken_by_confidence_then_expected_benefit_like_decide():
    low_conf = _option(RouteFamily.GATHER_RESOURCE, 0.5, confidence=0.4, expected_benefit=0.9)
    high_conf = _option(RouteFamily.CRAFT_UPGRADE, 0.5, confidence=0.9, expected_benefit=0.1)
    record, _ = _trace([low_conf, high_conf])
    assert record["routes"][0]["route_kind"] == "craft_upgrade" and record["routes"][0]["selected"] is True

    same_conf_low_benefit = _option(RouteFamily.GATHER_RESOURCE, 0.5, confidence=0.7, expected_benefit=0.2)
    same_conf_high_benefit = _option(RouteFamily.CRAFT_UPGRADE, 0.5, confidence=0.7, expected_benefit=0.8)
    record, _ = _trace([same_conf_low_benefit, same_conf_high_benefit])
    assert record["routes"][0]["route_kind"] == "craft_upgrade"


def test_the_traced_winner_is_the_option_decide_would_pick():
    """Same ordering rule as AdventureDecisionService.decide(): valid options sorted by (score, confidence, expected_benefit) descending."""
    options = [
        _option(RouteFamily.RECOVER, 0.95, blockers=("x",)),
        _option(RouteFamily.GATHER_RESOURCE, 0.55, confidence=0.5, expected_benefit=0.5),
        _option(RouteFamily.CRAFT_UPGRADE, 0.55, confidence=0.6, expected_benefit=0.1),
        _option(RouteFamily.TRAIN_SKILL, 0.30),
    ]
    valid = sorted((o for o in options if not o.blockers), key=lambda o: (o.score, o.confidence, o.expected_benefit), reverse=True)
    record, _ = _trace(options)
    assert record["routes"][0]["route_kind"] == valid[0].family.value
    assert [r["route_kind"] for r in record["routes"][:3]] == [o.family.value for o in valid]


def test_routes_without_blocker_information_keep_the_old_order_and_selection():
    """Options with no blockers behave as before: highest score first and selected."""
    a, b = _option(RouteFamily.GATHER_RESOURCE, 0.4), _option(RouteFamily.CRAFT_UPGRADE, 0.7)
    record, _ = _trace([a, b])
    assert [r["route_kind"] for r in record["routes"]] == ["craft_upgrade", "gather_resource"]
    assert [r["selected"] for r in record["routes"]] == [True, False]
    assert all(r["blocked"] is False for r in record["routes"])


# --- one rule, two callers: the traced winner equals what decide() selects --------------------------------------------------------------

def _decide_selected(options):
    """What AdventureDecisionService.decide() selects when the scorer leaves each option as it is."""
    from unittest.mock import patch

    from src.core.builder import V2EntityBuilder
    from src.domains.adventure.scoring import AdventureRouteScorer
    from src.domains.adventure.service import AdventureDecisionService

    entity = V2EntityBuilder(1).kind("hero").location(0.0, 0.0).build()
    with patch.object(AdventureRouteScorer, "score", side_effect=lambda ent, cand, **kwargs: cand):
        return AdventureDecisionService.decide(entity, list(options), tick=4).selected


_OPTION_SETS = {
    "blocked_outscores_valid": [
        _option(RouteFamily.RECOVER, 0.9, blockers=("no_inn",)),
        _option(RouteFamily.GATHER_RESOURCE, 0.6),
        _option(RouteFamily.CRAFT_UPGRADE, 0.5),
    ],
    "all_blocked": [
        _option(RouteFamily.RECOVER, 0.9, blockers=("no_inn",)),
        _option(RouteFamily.BUY_UPGRADE, 0.7, blockers=("no_gold",)),
    ],
    "tie_on_score_broken_by_confidence": [
        _option(RouteFamily.GATHER_RESOURCE, 0.5, confidence=0.4),
        _option(RouteFamily.CRAFT_UPGRADE, 0.5, confidence=0.9),
    ],
    "tie_on_score_and_confidence_broken_by_benefit": [
        _option(RouteFamily.GATHER_RESOURCE, 0.5, confidence=0.7, expected_benefit=0.2),
        _option(RouteFamily.CRAFT_UPGRADE, 0.5, confidence=0.7, expected_benefit=0.8),
    ],
    "full_tie_keeps_input_order": [
        _option(RouteFamily.GATHER_RESOURCE, 0.5),
        _option(RouteFamily.CRAFT_UPGRADE, 0.5),
    ],
    "single_valid": [_option(RouteFamily.TRAIN_SKILL, 0.3)],
}


@pytest.mark.parametrize("name", sorted(_OPTION_SETS))
def test_traced_winner_equals_the_option_decide_selects(name):
    options = _OPTION_SETS[name]
    selected = _decide_selected(options)
    record, _ = _trace(options)
    traced = [r["route_kind"] for r in record["routes"] if r["selected"]]
    if selected.family == RouteFamily.DEFER_WITH_REASON:
        assert traced == [], "decide() defers, so no route may be marked selected"
    else:
        assert traced == [selected.family.value]


def test_the_writer_and_decide_share_one_ranking_function():
    from src.domains.adventure import ranking, service
    from src.observability.cognition import decision_trace_writer

    assert service.rank_candidates is ranking.rank_candidates
    assert decision_trace_writer.rank_candidates is ranking.rank_candidates


def test_rank_candidates_is_pure():
    from src.domains.adventure.ranking import rank_candidates

    options = [_option(RouteFamily.RECOVER, 0.9, blockers=("x",)), _option(RouteFamily.GATHER_RESOURCE, 0.2), _option(RouteFamily.CRAFT_UPGRADE, 0.4)]
    before = list(options)
    valid, blocked = rank_candidates(options)
    assert options == before
    assert [o.family for o in valid] == [RouteFamily.CRAFT_UPGRADE, RouteFamily.GATHER_RESOURCE]
    assert [o.family for o in blocked] == [RouteFamily.RECOVER]
