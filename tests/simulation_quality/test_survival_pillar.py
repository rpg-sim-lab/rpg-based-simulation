"""The SURVIVAL pillar and the row condition ``when`` (TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS)."""
from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.observability.events import ObservabilityEventEnvelope
from src.observability.extraction import bodies
from src.observability.extraction.bodies import body_events
from src.observability.starvation_watch import WatchSettings
from src.simulation_quality.api import routes
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.quality_hub import QualityHub
from src.simulation_quality.scorers import build_all_scorers
from src.simulation_quality.weights import ScoringWeights

CFG = Path(__file__).resolve().parents[2] / "config" / "simulation_quality"


def _weights(directory: Path = CFG) -> ScoringWeights:
    return ScoringWeights.load(str(directory / "scoring_weights.yaml"), str(directory / "grade_thresholds.yaml"), str(directory / "detection_params.yaml"), "default")


def _event(event_type: str, n: int, **payload):
    return SimpleNamespace(event_type=event_type, tick=n, event_id=f"{event_type}-{n}", entity_id=1, payload=payload)


def _scorer():
    return next(s for s in build_all_scorers(_weights()) if s.PILLAR_ID == PillarId.SURVIVAL)


@pytest.mark.parametrize("event_type, delta", [("meal_eaten", 1.0), ("hunger_weakened_entered", -2.0), ("hunger_starving_entered", -2.0), ("starving_ticks_milestone", -8.0)])
def test_each_need_event_scores_its_row(event_type, delta):
    assert _scorer().score(_event(event_type, 1), None).delta == delta


@pytest.mark.parametrize("cause", ["STARVATION", "SLEEP_DEPRIVATION", "HAZARD"])
def test_a_death_from_need_or_hazard_scores(cause):
    assert _scorer().score(_event("body_died", 1, cause=cause), None).delta == -8.0


@pytest.mark.parametrize("payload", [{"cause": "COMBAT"}, {"cause": "DEFEAT"}, {"cause": "OLD_AGE"}, {"cause": "UNKNOWN"}, {"cause": "unknown"}, {}])
def test_any_other_death_counts_toward_neither_the_score_nor_the_no_data_floor(payload):
    weights = _weights()
    hub = QualityHub(build_all_scorers(weights), weights, persistence=SimpleNamespace(write=lambda record: None))
    for n in range(5):
        hub.on_envelope(SimpleNamespace(event_type="body_died", tick=n + 1, event_id=f"d{n}", entity_id=n, payload=payload))
    survival = hub.get_quality_report().pillars["SURVIVAL"]
    assert survival.event_count == 0 and survival.raw_score == 0 and survival.status == "no-data"


def _weights_with_survival_at(tmp_path: Path, weight: float) -> ScoringWeights:
    """A copy of the shipped tables with SURVIVAL's overall weight (the only explicit one) set to ``weight``."""
    config = tmp_path / "simulation_quality"
    shutil.copytree(CFG, config)
    table = (config / "pillars.yaml").read_text(encoding="utf-8")
    assert table.count("overall_weight: 1.0") == 1
    (config / "pillars.yaml").write_text(table.replace("overall_weight: 1.0", f"overall_weight: {weight}"), encoding="utf-8")
    return _weights(config)


def _overall(weights: ScoringWeights, others: int, with_survival: bool):
    """(score, grade, status) with ``others`` non-SURVIVAL pillars holding data, and a SURVIVAL full of events or empty."""
    hub = QualityHub(build_all_scorers(weights), weights, persistence=SimpleNamespace(write=lambda record: None))
    hub._tick = 100
    for pillar in [p for p in PillarId if p != PillarId.SURVIVAL][:others]:
        for n in range(3):
            hub._accumulators[pillar].add(SimpleNamespace(event_id=f"{pillar}-{n}", tick=10, delta=1.0, tags=()))
    if with_survival:
        for n in range(5):
            hub.on_envelope(SimpleNamespace(event_type="starving_ticks_milestone", tick=50 + n, event_id=f"s{n}", entity_id=n, payload={}))
    report = hub.get_quality_report()
    assert report.pillars["SURVIVAL"].event_count == (5 if with_survival else 0)
    return report.overall_score, report.overall_grade, report.overall_status


@pytest.mark.parametrize("others", [4, 5])
def test_survival_counts_in_the_overall_data_rule(others):
    """11 weighted pillars: an overall needs 6 with data, and SURVIVAL is one of them."""
    weights = _weights()
    assert _overall(weights, others, with_survival=False)[2] != "ok"
    assert (_overall(weights, others, with_survival=True)[2] == "ok") is (others == 5)


@pytest.mark.parametrize("others", [4, 5])
def test_a_zero_weight_pillar_moves_neither_the_overall_score_nor_the_data_rule(tmp_path, others):
    """4 of 10 weighted pillars with data: no overall; 5: an overall. A zero-weight pillar full of events must move neither case."""
    weights = _weights_with_survival_at(tmp_path, 0.0)
    assert _overall(weights, others, with_survival=False) == _overall(weights, others, with_survival=True)
    assert (_overall(weights, others, with_survival=True)[2] == "ok") is (others == 5)


def test_the_table_gives_every_pillar_the_same_overall_weight():
    weights = _weights()
    assert {p.value: weights.pillar_weight(p.value) for p in PillarId} == {p.value: 1.0 for p in PillarId}


def _config_with_rows(tmp_path: Path, rows: str) -> Path:
    target = tmp_path / "simulation_quality"
    shutil.copytree(CFG, target)
    (target / "scoring_weights.yaml").write_text("rows:\n" + rows, encoding="utf-8")
    return target


@pytest.mark.parametrize("condition, message", [
    ("{payload: cause, in: [STARVATON]}", "unknown cause value"),
    ("{payload: casue, in: [STARVATION]}", "unknown payload field"),
    ("{payload: cause, in: []}", "at least 1"),
    ("{payload: cause, in: [STARVATION], extra: 1}", "Extra inputs"),
    ("{payload: cause, values: [STARVATION]}", "Field required"),
])
def test_a_bad_condition_is_refused_at_load(tmp_path, condition, message):
    rows = f"  - {{pillar: SURVIVAL, rule: r, weight: -1.0, events: [body_died], when: {condition}}}\n"
    with pytest.raises(ValueError, match=message):
        _weights(_config_with_rows(tmp_path, rows))


def test_a_condition_on_a_hand_scored_pillar_is_refused_at_build(tmp_path):
    real = (CFG / "scoring_weights.yaml").read_text(encoding="utf-8")
    changed = real.replace("rule: belief_active, category: routine, events: [belief_updated], baseline: true}", "rule: belief_active, category: routine, events: [belief_updated], baseline: true, when: {payload: cause, in: [HAZARD]}}")
    assert changed != real
    target = tmp_path / "simulation_quality"
    shutil.copytree(CFG, target)
    (target / "scoring_weights.yaml").write_text(changed, encoding="utf-8")
    with pytest.raises(ValueError, match="read only by the table scorer"):
        build_all_scorers(_weights(target))


@pytest.mark.parametrize("survival_weight, alerts", [(0.0, ["COMBAT"]), (1.0, ["COMBAT", "SURVIVAL"])])
def test_a_zero_weight_pillar_raises_no_alert_and_a_weighted_one_still_does(monkeypatch, tmp_path, survival_weight, alerts):
    """1.0 is the shipped table; 0.0 is a copy of it with SURVIVAL taken out of the overall score."""
    weights = _weights_with_survival_at(tmp_path, survival_weight)
    hub = QualityHub(build_all_scorers(weights), weights, persistence=SimpleNamespace(write=lambda record: None))
    hub._tick = 10
    for n in range(20):
        hub.on_envelope(SimpleNamespace(event_type="starving_ticks_milestone", tick=n + 1, event_id=f"s{n}", entity_id=n, payload={}))
        hub._accumulators[PillarId.COMBAT].add(SimpleNamespace(event_id=f"c{n}", tick=n + 1, delta=-9.0, tags=("x",)))
    survival = hub.get_quality_report().pillars["SURVIVAL"]
    assert survival.grade == "F" and survival.loop_detected  # it would alert on both counts
    monkeypatch.setattr(routes, "get_quality_hub", lambda: hub)
    assert [a["pillar_id"] for a in asyncio.run(routes.get_quality_alerts())["alerts"]] == alerts


def _real_events(prior, current, results=()):
    """The real extractor's events for two states, as the envelopes the hub receives."""
    update = SimpleNamespace(entity_updates={1: SimpleNamespace(intent_results=list(results))} if results else {})
    ctx = SimpleNamespace(tick=7, update=update, prior_state=SimpleNamespace(entities=prior, tick=6), current_state=SimpleNamespace(entities=current, tick=7))
    return [ObservabilityEventEnvelope.from_simulation_event(event) for event in body_events(ctx)]


def test_the_extractors_own_meal_and_death_events_score(monkeypatch):
    def body(hunger=50.0, alive=True, reason=None):
        life = SimpleNamespace(passive_death_cause=None, death_reason=reason, death_record=None)
        return SimpleNamespace(kind="orc", combat=SimpleNamespace(alive=alive, hp=10), biological=SimpleNamespace(hunger=hunger), lifecycle=life)

    monkeypatch.setattr(bodies, "kind_group", lambda e: "orcs")
    monkeypatch.setattr("src.observability.extraction.hunger.kind_group", lambda e: "orcs")
    monkeypatch.setattr("src.observability.extraction.hunger.current_watch", lambda: WatchSettings(stuck_ticks=8, meal_min_drop=1.0))
    weights = _weights()
    hub = QualityHub(build_all_scorers(weights), weights, persistence=SimpleNamespace(write=lambda record: None))
    envelopes = _real_events({1: body(hunger=60.0)}, {1: body(hunger=20.0)}) + _real_events({1: body()}, {1: body(alive=False, reason="STARVATION")})
    assert [e.event_type for e in envelopes] == ["meal_eaten", "body_died"]
    for envelope in envelopes:
        hub.on_envelope(envelope)
    survival = hub.get_quality_report().pillars["SURVIVAL"]
    assert (survival.event_count, survival.raw_score) == (2, -7.0)
