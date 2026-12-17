"""Category defaults, the per-event cap, and the reference-volume scaling of a pillar's positive score.

TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, steps 2-4. A new positive row carries a ``rate``; its pillar's positive score is
multiplied by ``V0 / V`` so that the new event does not inflate the pillar. No row added today, so no score moved in the 81 anchor runs; a single XP grant of 90 or more now scores at most 40.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.simulation_quality.pillar_accumulator import PillarAccumulator
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.quality_report import QualityReportBuilder
from src.simulation_quality.score_record import ScoreRecord
from src.simulation_quality.weights import ScoringWeights

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config" / "simulation_quality"
SAMPLE = Path(__file__).parent / "fixtures" / "weight_replay_sample.jsonl"  # scored records of the 81-key runs at 55f37f799, before this change


# The normalized scores of the sample at tick 2000 as main 780e5d07b gives them: its own ScoringWeights, PillarAccumulator and QualityReportBuilder over the sample, run
# once from an archive of that commit (no cap and no scaling exist there).
OLD_NORMALIZED = {
    "AGENCY": 0.056,
    "COGNITION": 0.0065252854812398045,
    "COMBAT": -0.045133991537376586,
    "ECONOMY": 0.012258064516129033,
    "FACTION": -0.184,
    "INFORMATION": 0.376,
    "NARRATIVE": 0.08,
    "PROGRESSION": 0.125,
    "SOCIAL": 0.122,
    "SURVIVAL": -0.023145712782745922,
    "WORLD": 0.08876560332871013,
}


def _load(folder: Path = CFG) -> ScoringWeights:
    return ScoringWeights.load(str(folder / "scoring_weights.yaml"), str(folder / "grade_thresholds.yaml"), str(folder / "detection_params.yaml"), "default")


def _with_rows(tmp_path: Path, extra: str) -> Path:
    """The live config with extra row lines appended to the rows list."""
    target = tmp_path / "simulation_quality"
    shutil.copytree(CFG, target)
    path = target / "scoring_weights.yaml"
    text = path.read_text(encoding="utf-8")
    assert "\nunscored_events:" in text
    path.write_text(text.replace("\nunscored_events:", "\n" + extra + "\nunscored_events:", 1), encoding="utf-8")
    return target


def _sample() -> list[dict]:
    return [json.loads(line) for line in SAMPLE.read_text(encoding="utf-8").splitlines()]


def _record(pillar: str, rule: str, delta: float, tick: int, event_id: str) -> ScoreRecord:
    return ScoreRecord(tick=tick, event_id=event_id, pillar=PillarId(pillar), delta=delta, reason="t", event_type="t", entity_id=1, region_id=None, tags=(rule,))


def _score(weights: ScoringWeights, records: list[ScoreRecord], tick: int) -> dict[str, float | None]:
    accumulators = {p: PillarAccumulator(p, weights) for p in PillarId}
    for record in records:
        accumulators[record.pillar].add(record)
    report = QualityReportBuilder.build(accumulators, tick, "replay", weights)
    return {name: snapshot.normalized_score for name, snapshot in report.pillars.items()}


def test_the_rows_of_the_reference_volumes_add_nothing_to_them():
    """Over the baseline rows alone V is V0 for every pillar, so none of them is scaled; a later row with a rate does not change this."""
    weights = _load()
    baseline = weights.model_copy(update={"rows": tuple(row for row in weights.rows if row.baseline)})
    for entry in baseline.pillar_table:
        volumes = baseline._reference_and_current_volume(entry.id)
        assert volumes is None or volumes[0] == volumes[1], entry.id
    assert baseline.pillars_over_volume_limit() == []
    assert weights.caps is not None and "categories" in (CFG / "scoring_weights.yaml").read_text(encoding="utf-8")


def test_stored_records_score_as_before():
    """Every stored delta is still its rows' weight (``xp_active`` scales with the XP amount), and the report gives the normalized scores stored from before."""
    weights, sample = _load(), _sample()
    for record in sample:
        rule = record["tags"][0]
        if rule != "xp_active":  # a record that fired two rows carries both rule names
            assert record["delta"] == sum(weights.for_pillar(record["pillar"])[tag] for tag in record["tags"]), record
        assert weights.capped(record["pillar"], record["tags"], record["delta"]) == record["delta"], record
    tick = 2000
    records = [_record(r["pillar"], r["tags"][0], r["delta"], r["tick"], r["event_id"]) for r in sample]
    scores = _score(weights, records, tick)
    assert {pillar: score for pillar, score in scores.items() if score is not None} == OLD_NORMALIZED


def test_a_new_row_that_behaves_like_an_old_one_leaves_the_pillar_score_where_it_was(tmp_path):
    """ECONOMY's V0 is 0.30. A second row of weight 4 firing at its declared rate adds as much to V as to the fired sum."""
    old = _load()
    v0 = next(e for e in old.pillar_table if e.id == "ECONOMY").reference_volume
    assert v0 is not None
    tick, weight = 1000, 4.0
    fired = round(v0 * tick / weight)  # the old events fire exactly the reference volume
    rate = 100.0 * fired / tick
    new = _load(_with_rows(tmp_path, f"  - {{pillar: ECONOMY, rule: toy_new, category: notable, rate: {rate}, events: [resource_harvested]}}"))
    old_records = [_record("ECONOMY", "harvest_active", weight, tick, f"a{i}") for i in range(fired)]
    new_records = old_records + [_record("ECONOMY", "toy_new", weight, tick, f"b{i}") for i in range(fired)]
    before = _score(old, old_records, tick)["ECONOMY"]
    after = _score(new, new_records, tick)["ECONOMY"]
    assert before is not None and after == pytest.approx(before)
    assert _score(new, old_records, tick)["ECONOMY"] < before  # a declared row that never fires lowers the pillar


def test_a_penalty_is_not_scaled(tmp_path):
    new = _load(_with_rows(tmp_path, "  - {pillar: ECONOMY, rule: toy_new, category: notable, rate: 100.0, events: [resource_harvested]}"))
    records = [_record("ECONOMY", "zero_crafting", -10.0, 100, f"n{i}") for i in range(3)]
    assert _score(new, records, 100)["ECONOMY"] == pytest.approx(-0.3)


@pytest.mark.parametrize("rate", ["", ", rate: 0.0"])
def test_a_positive_row_without_a_rate_above_zero_is_refused(tmp_path, rate):
    folder = _with_rows(tmp_path, f"  - {{pillar: ECONOMY, rule: toy_new, category: notable, events: [resource_harvested]{rate}}}")
    with pytest.raises(ValueError, match="needs 'rate' above 0"):
        _load(folder)


def test_an_unread_row_adds_no_volume(tmp_path):
    weights = _load(_with_rows(tmp_path, "  - {pillar: SURVIVAL, rule: toy_new, category: notable, rate: 100.0, events: [], unread: true}"))
    assert weights.positive_factor("SURVIVAL") == 1.0


@pytest.mark.parametrize(("row", "message"), [
    ("  - {pillar: ECONOMY, rule: toy_new, category: huge, rate: 1.0}", "unknown category"),
    ("  - {pillar: ECONOMY, rule: toy_new, category: notable, weight: 4.0, rate: 1.0}", "repeats its category"),
    ("  - {pillar: ECONOMY, rule: toy_new, rate: 1.0}", "needs a weight or a category"),
])
def test_a_bad_category_row_is_refused(tmp_path, row, message):
    with pytest.raises(ValueError, match=message):
        _load(_with_rows(tmp_path, row))


def test_added_rows_past_twice_the_reference_volume_are_reported_by_pillar(tmp_path, caplog):
    """SURVIVAL's V0 is 0.004: one notable row at 1 firing per 100 ticks adds 0.04."""
    folder = _with_rows(tmp_path, "  - {pillar: SURVIVAL, rule: toy_new, category: notable, rate: 1.0, events: [meal_eaten]}")
    weights = _load(folder)
    assert weights.pillars_over_volume_limit() == ["SURVIVAL"]
    assert "SURVIVAL" in caplog.text


def test_one_event_is_bounded_by_its_cap():
    weights = _load()
    assert weights.capped("PROGRESSION", ("pillar_trait_milestone",), 75.0) == 40.0
    assert weights.capped("ECONOMY", ("conservation_violated",), -80.0) == -50.0
    assert weights.capped("ECONOMY", ("harvest_active",), 8.0) == 8.0
    assert weights.capped("COMBAT", ("attrition", "combat_hard_law"), -80.0) == -50.0  # a violation row listed second still gives the violation cap
    assert weights.capped("COMBAT", (), -80.0) == -40.0
    assert weights.capped("COMBAT", ("extinction_degenerate",), -50.0) == -50.0


def test_a_record_over_the_cap_adds_only_the_cap():
    accumulator = PillarAccumulator(PillarId.PROGRESSION, _load())
    accumulator.add(_record("PROGRESSION", "pillar_trait_milestone", 75.0, 1, "c1"))
    assert accumulator.snapshot()["raw_score"] == 40.0 and accumulator.snapshot()["positive_score"] == 40.0


def test_an_accumulator_without_weights_takes_the_record_as_it_is():
    accumulator = PillarAccumulator(PillarId.PROGRESSION)
    accumulator.add(SimpleNamespace(event_id="x", tick=1, delta=75.0, tags=()))
    assert accumulator.snapshot()["raw_score"] == 75.0
