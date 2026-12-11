"""Event-weight rows (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, step 1).

Step 1 is grade-neutral: the rows hold today's numbers verbatim. This file pins that (against the legacy file kept as a fixture until step 2 re-anchors), and it is the
missing-row check: every event type the code emits has a row, or is listed with a reason; every event a scorer listens to has a row or a reason.
"""
from __future__ import annotations

import glob
import re
from pathlib import Path

import yaml

from src.simulation_quality.pillars import PillarId
from src.simulation_quality.scorers import build_all_scorers
from src.simulation_quality.weights import ScoringWeights

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config" / "simulation_quality"
LEGACY = Path(__file__).parent / "fixtures" / "legacy_scoring_weights_step1.yaml"
SCORER_FILE = {
    "AGENCY": "agency", "COGNITION": "cognition", "COMBAT": "combat", "ECONOMY": "economy", "FACTION": "faction", "INFORMATION": "information",
    "NARRATIVE": "narrative", "PROGRESSION": "progression", "SOCIAL": "social", "WORLD": "world_dynamics",
}


def _weights() -> ScoringWeights:
    return ScoringWeights.load(str(CFG / "scoring_weights.yaml"), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")


def _emitted_event_types() -> set[str]:
    """Every event type literal the code emits (static scan of src/, the same patterns the coverage audit used)."""
    found: set[str] = set()
    for path in glob.glob(str(ROOT / "src" / "**" / "*.py"), recursive=True):
        text = Path(path).read_text(encoding="utf-8")
        found |= set(re.findall(r'event_type\s*=\s*"([a-z_]+)"', text))
        found |= set(re.findall(r'"event_type":\s*"([a-z_]+)"', text))
        found |= set(re.findall(r'_event\(\s*"([a-z_]+)"', text))
    return found


def _listened() -> dict[str, set[str]]:
    return {s.PILLAR_ID.value: set(s.EVENT_TYPES) for s in build_all_scorers(_weights())}


def test_rows_hold_todays_numbers_verbatim():
    legacy = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
    assert _weights().pillar_rules == legacy
    assert sum(len(v) for v in legacy.values()) == 150


def test_every_row_names_a_known_pillar_and_listened_events():
    weights, listened = _weights(), _listened()
    pillars = {p.value for p in PillarId}
    for row in weights.rows:
        assert row.pillar in pillars, row
        assert set(row.events) <= listened[row.pillar], (row.pillar, row.rule, set(row.events) - listened[row.pillar])


def test_every_emitted_event_type_has_a_row_or_a_reason():
    weights = _weights()
    rowed = {e for r in weights.rows for e in r.events}
    missing = _emitted_event_types() - rowed - set(weights.unscored_events) - set(weights.context_events)
    assert not missing, f"emitted event types with no weight row and no unscored/context reason: {sorted(missing)}"


def test_every_listened_event_has_a_row_or_a_reason():
    weights = _weights()
    rowed = {e for r in weights.rows for e in r.events}
    missing = {e for ev in _listened().values() for e in ev} - rowed - set(weights.context_events)
    assert not missing, f"scorer-listened event types with no row and no context reason: {sorted(missing)}"


def test_the_reason_lists_hold_no_stale_entries():
    weights = _weights()
    rowed = {e for r in weights.rows for e in r.events}
    emitted = _emitted_event_types()
    assert set(weights.unscored_events) <= emitted, "an unscored_events entry is no longer emitted"
    assert not set(weights.unscored_events) & rowed, "an unscored event now has a row: drop its reason"
    listened = {e for ev in _listened().values() for e in ev}
    assert set(weights.context_events) <= listened
    assert not set(weights.context_events) & rowed


def test_no_emitter_events_are_exactly_the_listened_events_nothing_emits():
    weights = _weights()
    listened = {e for ev in _listened().values() for e in ev}
    assert set(weights.no_emitter_events) == listened - _emitted_event_types() - set(weights.context_events)


def test_unread_rows_are_exactly_the_rows_no_scorer_reads():
    for row in _weights().rows:
        text = (ROOT / "src" / "simulation_quality" / "scorers" / f"{SCORER_FILE[row.pillar]}.py").read_text(encoding="utf-8")
        read = re.search(r'weights(?:\.for_pillar\([^)]*\))?\[\s*"%s"\s*\]' % re.escape(row.rule), text) is not None
        assert read != row.unread, (row.pillar, row.rule, "read" if read else "unread")


def test_a_duplicate_row_is_refused(tmp_path):
    bad = tmp_path / "w.yaml"
    bad.write_text("rows:\n  - {pillar: COMBAT, rule: a, weight: 1.0}\n  - {pillar: COMBAT, rule: a, weight: 2.0}\n", encoding="utf-8")
    try:
        ScoringWeights.load(str(bad), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")
    except ValueError as exc:
        assert "duplicate row" in str(exc)
    else:
        raise AssertionError("a duplicate (pillar, rule) row must be refused")
