"""The pillars table and the generic TableScorer (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, PR1b).

PR1b is grade-neutral: the table holds the metadata and min-events the code held before, and the ten hand-written scorers are built in the same order.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.simulation_quality.pillars import PILLAR_METADATA, PILLAR_MIN_EVENTS, PillarId, load_pillar_table
from src.simulation_quality.quality_hub import QualityHub
from src.simulation_quality.scorers import build_all_scorers
from src.simulation_quality.scorers.table import TableScorer
from src.simulation_quality.weights import ScoringWeights

CFG = Path(__file__).resolve().parents[2] / "config" / "simulation_quality"
HAND_ORDER = ["AgencyScorer", "CognitionScorer", "CombatScorer", "EconomyScorer", "FactionScorer", "InformationScorer",
              "NarrativeScorer", "ProgressionScorer", "SocialScorer", "WorldDynamicsScorer"]
NAMES = {"COGNITION": "Cognition", "AGENCY": "Agency & Action", "COMBAT": "Combat", "FACTION": "Faction & Military", "ECONOMY": "Economy",
         "PROGRESSION": "Progression", "SOCIAL": "Social", "INFORMATION": "Information & Belief", "WORLD": "World Dynamics", "NARRATIVE": "Narrative"}


def _weights(tmp_path: Path, extra_rows: str = "") -> ScoringWeights:
    text = (CFG / "scoring_weights.yaml").read_text(encoding="utf-8").replace("rows:\n", "rows:\n" + extra_rows, 1)
    path = tmp_path / "scoring_weights.yaml"
    path.write_text(text, encoding="utf-8")
    return ScoringWeights.load(str(path), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")


def test_the_table_holds_the_metadata_and_min_events_the_code_held_before():
    assert {e["id"] for e in load_pillar_table()} == {p.value for p in PillarId}
    assert {p.value: m["name"] for p, m in PILLAR_METADATA.items()} == NAMES
    assert all(PILLAR_MIN_EVENTS[p] == 3 for p in PillarId)
    assert PILLAR_METADATA[PillarId.AGENCY]["phase_anchors"] == ["PP-12", "PP-13", "PP-14", "PP-15", "PP-30"]
    assert PILLAR_METADATA[PillarId.NARRATIVE]["d01_tier"] == "Tier 2 (10/25 partial)"


def test_the_same_ten_hand_scorers_are_built_in_the_same_order(tmp_path):
    scorers = build_all_scorers(_weights(tmp_path))
    assert sorted(type(s).__name__ for s in scorers) == sorted(HAND_ORDER)
    assert [s.PILLAR_ID.value for s in scorers] == [e["id"] for e in load_pillar_table()]


@pytest.mark.parametrize("entries, message", [
    ([], "no pillars listed"),
    ([{"id": "COMBAT", "scorer": "hand"}, {"id": "COMBAT", "scorer": "hand"}], "duplicate pillar"),
    ([{"id": "SURVIVAL", "scorer": "table"}], "no PillarId member"),
    ([{"id": "COMBAT", "scorer": "magic"}], "scorer must be"),
])
def test_a_malformed_pillar_table_is_refused(tmp_path, entries, message):
    import yaml
    path = tmp_path / "pillars.yaml"
    path.write_text(yaml.safe_dump({"pillars": entries}), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_pillar_table(path)


def test_a_pillar_set_to_table_is_scored_from_its_rows_alone(tmp_path):
    weights = _weights(tmp_path, "  - {pillar: COMBAT, rule: toy_a, weight: 2.0, events: [toy_event]}\n  - {pillar: COMBAT, rule: toy_b, weight: 3.0, events: [toy_event]}\n")
    table = [dict(e, scorer="table") if e["id"] == "COMBAT" else e for e in load_pillar_table()]
    scorers = build_all_scorers(weights, pillar_table=table)
    combat = next(s for s in scorers if s.PILLAR_ID == PillarId.COMBAT)
    assert isinstance(combat, TableScorer)
    assert "toy_event" in combat.EVENT_TYPES
    env = SimpleNamespace(event_type="toy_event", tick=7, event_id="e1", entity_id=4, payload={"region_id": "r"})
    record = combat.score(env, None)  # type: ignore[arg-type]
    assert record is not None and record.delta == 5.0 and record.tags == ("toy_a", "toy_b") and record.pillar == PillarId.COMBAT
    assert combat.score(SimpleNamespace(event_type="unlisted", tick=1, event_id="e2", entity_id=None, payload=None), None) is None  # type: ignore[arg-type]


def test_the_hub_routes_an_event_to_a_table_pillar(tmp_path):
    weights = _weights(tmp_path, "  - {pillar: COMBAT, rule: toy_a, weight: 2.0, events: [toy_event]}\n")
    table = [dict(e, scorer="table") if e["id"] == "COMBAT" else e for e in load_pillar_table()]
    hub = QualityHub(build_all_scorers(weights, pillar_table=table), weights, persistence=None)
    assert [type(s).__name__ for s in hub.SCORER_REGISTRY["toy_event"]] == ["TableScorer"]
