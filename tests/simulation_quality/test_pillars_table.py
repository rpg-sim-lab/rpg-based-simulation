"""The pillars table and the generic TableScorer (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, PR1b).

PR1b is grade-neutral: the table holds the metadata and min-events the code held before, and the ten hand-written scorers are built in main's order.
"""
from __future__ import annotations

import copy
import random
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from src.simulation_quality.pillars import PillarId, load_pillar_table, validate_pillar_table
from src.simulation_quality.quality_hub import QualityHub
from src.simulation_quality.scorers import build_all_scorers
from src.simulation_quality.scorers.table import TableScorer
from src.simulation_quality.weights import ScoringWeights
from src.simulation_quality.wiring import build_quality_wiring

CFG = Path(__file__).resolve().parents[2] / "config" / "simulation_quality"
MAIN_ORDER = ["AgencyScorer", "CognitionScorer", "CombatScorer", "EconomyScorer", "FactionScorer", "InformationScorer",
              "NarrativeScorer", "ProgressionScorer", "SocialScorer", "WorldDynamicsScorer"]
NAMES = {"COGNITION": "Cognition", "AGENCY": "Agency & Action", "COMBAT": "Combat", "FACTION": "Faction & Military", "ECONOMY": "Economy",
         "PROGRESSION": "Progression", "SOCIAL": "Social", "INFORMATION": "Information & Belief", "WORLD": "World Dynamics", "NARRATIVE": "Narrative",
         "SURVIVAL": "Survival & Need"}


def _config_copy(tmp_path: Path, rows_text: str | None = None) -> Path:
    """A copy of the config dir (weights file, pillars.yaml beside it, grades, detection) so a test can change one file."""
    target = tmp_path / "config" / "simulation_quality"
    target.mkdir(parents=True)
    for name in ("scoring_weights.yaml", "pillars.yaml", "grade_thresholds.yaml", "detection_params.yaml"):
        shutil.copy(CFG / name, target / name)
    shutil.copytree(CFG / "profiles", target / "profiles")
    if rows_text is not None:
        (target / "scoring_weights.yaml").write_text(rows_text, encoding="utf-8")
    return target


def _load(target: Path) -> ScoringWeights:
    return ScoringWeights.load(str(target / "scoring_weights.yaml"), str(target / "grade_thresholds.yaml"), str(target / "detection_params.yaml"), "default")


def _toy_weights(tmp_path: Path, skip: str = "") -> ScoringWeights:
    rows = "".join(f"  - {{pillar: {p.value}, rule: toy, weight: 2.0, events: [toy_{p.value}]}}\n" for p in PillarId if p.value != skip)
    return _load(_config_copy(tmp_path, "rows:\n" + rows))


def _all_table(weights: ScoringWeights) -> list[dict]:
    return [dict(e.model_dump(), scorer="table") for e in weights.pillar_table]


def test_the_table_holds_the_metadata_and_min_events_the_code_held_before():
    weights = _load(CFG)
    assert {e.id: e.name for e in weights.pillar_table} == NAMES
    assert all(weights.min_events(p) == 3 for p in PillarId)
    by_id = {e.id: e for e in weights.pillar_table}
    assert by_id["AGENCY"].phase_anchors == ["PP-12", "PP-13", "PP-14", "PP-15", "PP-30"]
    assert by_id["NARRATIVE"].d01_tier == "Tier 2 (10/25 partial)"


def test_the_hand_scorers_are_built_in_mains_order_not_the_files(tmp_path):
    scorers = build_all_scorers(_load(CFG))
    assert [type(s).__name__ for s in scorers] == MAIN_ORDER + ["TableScorer"]  # SURVIVAL, a table pillar, after them; unsorted: the order fixes the persisted score-record order for a shared event
    assert [e["id"] for e in yaml.safe_load((CFG / "pillars.yaml").read_text(encoding="utf-8"))["pillars"]] != [s.PILLAR_ID.value for s in scorers]


def test_a_missing_or_broken_pillars_file_disables_simq_for_the_run_not_the_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    target = _config_copy(tmp_path)
    feed, hub = build_quality_wiring("r1", str(tmp_path / "run1"))
    assert feed is not None and hub is not None  # control: an intact copy builds
    (target / "pillars.yaml").write_text("pillars: [not a mapping]\n", encoding="utf-8")
    feed, hub = build_quality_wiring("r2", str(tmp_path / "run2"))
    assert feed is not None and hub is None
    (target / "pillars.yaml").unlink()
    feed, hub = build_quality_wiring("r3", str(tmp_path / "run3"))
    assert feed is not None and hub is None


def _valid_table() -> list[dict]:
    return [dict(e.model_dump()) for e in _load(CFG).pillar_table]


@pytest.mark.parametrize("field, bad", [
    ("min_events", None), ("min_events", 1.5), ("min_events", True), ("min_events", "3"), ("min_events", 0), ("min_events", -2),
    ("scorer", "Hand"), ("scorer", "magic"), ("scorer", None), ("phase_anchors", "PP-1"), ("phase_anchors", None), ("name", ""), ("description", ""), ("d01_tier", ""),
])
def test_a_bad_field_in_any_entry_is_refused_with_the_source_in_the_error(field, bad):
    table = _valid_table()
    table[3][field] = bad
    with pytest.raises(ValueError, match="my_source"):
        validate_pillar_table(table, "my_source")


@pytest.mark.parametrize("field", ["name", "description", "d01_tier", "phase_anchors", "min_events", "scorer"])
def test_a_missing_required_field_is_refused(field):
    table = _valid_table()
    del table[0][field]
    with pytest.raises(ValueError, match="my_source"):
        validate_pillar_table(table, "my_source")


def test_any_table_that_is_not_exactly_one_valid_entry_per_pillar_raises_and_every_valid_mix_passes():
    rng = random.Random(1211)
    for _ in range(300):
        table = copy.deepcopy(_valid_table())
        for entry in table:
            entry["scorer"] = rng.choice(["hand", "table"])
        validate_pillar_table(table, "mix")  # a valid mix of kinds always passes
        broken = copy.deepcopy(table)
        kind = rng.choice(["drop", "dup", "unknown", "rename"])
        index = rng.randrange(len(broken))
        if kind == "drop":
            del broken[index]
        elif kind == "dup":
            broken.append(copy.deepcopy(broken[index]))
        elif kind == "unknown":
            broken.append(dict(broken[index], id="NOT_A_PILLAR"))
        else:
            broken[index]["id"] = "NOT_A_PILLAR"
        with pytest.raises(ValueError):
            validate_pillar_table(broken, "broken")


def test_a_pillar_table_argument_gets_the_same_validation():
    weights = _load(CFG)
    table = _valid_table()
    table[0]["scorer"] = "HAND"
    with pytest.raises(ValueError, match="pillar_table argument"):
        build_all_scorers(weights, pillar_table=table)
    with pytest.raises(ValueError, match="duplicate"):
        build_all_scorers(weights, pillar_table=_valid_table() + [_valid_table()[0]])
    with pytest.raises(ValueError, match="no entry"):
        build_all_scorers(weights, pillar_table=_valid_table()[:-1])


def test_a_file_pillar_table_is_loaded_once_with_the_weights(tmp_path):
    weights = _load(CFG)
    assert weights.pillar_table == load_pillar_table(CFG / "pillars.yaml")


def test_pillars_set_to_table_are_scored_from_their_rows_alone(tmp_path):
    weights = _toy_weights(tmp_path)
    scorers = build_all_scorers(weights, pillar_table=_all_table(weights))
    assert all(isinstance(s, TableScorer) for s in scorers)
    combat = next(s for s in scorers if s.PILLAR_ID == PillarId.COMBAT)
    env = SimpleNamespace(event_type="toy_COMBAT", tick=7, event_id="e1", entity_id=4, payload={"region_id": "r"})
    record = combat.score(env, None)  # type: ignore[arg-type]
    assert record is not None and record.delta == 2.0 and record.tags == ("toy",) and record.pillar == PillarId.COMBAT
    assert combat.score(SimpleNamespace(event_type="toy_WORLD", tick=1, event_id="e2", entity_id=None, payload=None), None) is None  # type: ignore[arg-type]


def test_a_table_scorer_skips_unread_rows(tmp_path):
    rows = "rows:\n  - {pillar: COMBAT, rule: toy_a, weight: 2.0, events: [toy_event]}\n  - {pillar: COMBAT, rule: toy_dead, weight: 9.0, events: [toy_dead_event], unread: true}\n"
    scorer = TableScorer(_load(_config_copy(tmp_path, rows)), PillarId.COMBAT)
    assert scorer.EVENT_TYPES == ("toy_event",)


def test_a_table_pillar_with_state_rules_or_no_rows_is_refused_at_build(tmp_path):
    real = _load(CFG)
    table = [dict(e.model_dump(), scorer="table" if e.id == "COMBAT" else "hand") for e in real.pillar_table]
    with pytest.raises(ValueError, match="needs a hand scorer"):
        build_all_scorers(real, pillar_table=table)
    toy = _toy_weights(tmp_path, skip="COMBAT")
    with pytest.raises(ValueError, match="no scoring rows"):
        build_all_scorers(toy, pillar_table=_all_table(toy))


def test_the_hub_routes_an_event_to_a_table_pillar(tmp_path):
    weights = _toy_weights(tmp_path)
    hub = QualityHub(build_all_scorers(weights, pillar_table=_all_table(weights)), weights, persistence=None)
    assert [type(s).__name__ for s in hub.SCORER_REGISTRY["toy_SOCIAL"]] == ["TableScorer"]
