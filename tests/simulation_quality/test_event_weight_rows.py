"""Event-weight rows (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, step 1).

Step 1 is grade-neutral: the rows hold today's numbers verbatim. This file pins that (against the legacy file kept as a fixture until step 2 re-anchors), and it is the
missing-row check: every event type the code emits has a row, or is listed with a reason; every event a scorer listens to has a row or a reason.
"""
from __future__ import annotations

import glob
import re
from pathlib import Path
from types import SimpleNamespace

import yaml

import ast

import pytest

from src.simulation_quality import quality_hub
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.scorers import build_all_scorers, scorer_rule_keys
from src.simulation_quality.scorers.table import TableScorer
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


def _translation_targets() -> set[str]:
    """Every event type name the QualityHub translation produces: the simple table, the law table, and the string literals the _translate_* functions return."""
    targets = set(quality_hub._TRANSLATE_SIMPLE.values()) | set(quality_hub._LAW_ID_TO_EVENT_TYPE.values())
    for node in ast.walk(ast.parse((ROOT / "src" / "simulation_quality" / "quality_hub.py").read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_translate"):
            for ret in ast.walk(node):
                if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Constant) and isinstance(ret.value.value, str):
                    targets.add(ret.value.value)
    return targets


def _translated_sources() -> set[str]:
    """The raw engine event types the hub translates (they reach a scorer under their target names)."""
    return set(quality_hub._TRANSLATE_SIMPLE) | set(quality_hub._TRANSLATE_CONDITIONAL)


def _emitted_event_types() -> set[str]:
    """Every event type the code emits, as a scorer or the hub can see it: literals (any case), typed event class defaults (``event_type: str = "x"``), and translation targets."""
    found: set[str] = set()
    for path in glob.glob(str(ROOT / "src" / "**" / "*.py"), recursive=True):
        text = Path(path).read_text(encoding="utf-8")
        found |= set(re.findall(r'event_type\s*(?::\s*str\s*)?=\s*"([A-Za-z_]+)"', text))
        found |= set(re.findall(r'"event_type":\s*"([A-Za-z_]+)"', text))
        found |= set(re.findall(r'_event\(\s*"([A-Za-z_]+)"', text))
    return found | _translation_targets()


def _listened() -> dict[str, set[str]]:
    return {s.PILLAR_ID.value: set(s.EVENT_TYPES) for s in build_all_scorers(_weights())}


# Rows no scorer read, deleted with step 4 (the legacy fixture still holds their numbers).
DELETED_UNREAD = {
    ("COMBAT", "combat_unresolved"), ("FACTION", "war_without_conflict"), ("ECONOMY", "ecology_cycling"),
    ("ECONOMY", "ecology_broken"), ("ECONOMY", "gold_frozen"), ("ECONOMY", "monetary_paralysis"), ("ECONOMY", "ecology_cadence_broken"),
    ("SOCIAL", "social_structure_static"), ("SOCIAL", "social_isolation"), ("WORLD", "trauma_accumulation_broken"), ("NARRATIVE", "milestone_war"),
    ("NARRATIVE", "milestone_boss_kill"), ("NARRATIVE", "milestone_sovereignty"), ("NARRATIVE", "emergence_dormant"), ("NARRATIVE", "quest_retry_loop"),
}


def test_rows_hold_todays_numbers_verbatim():
    legacy = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
    rules = dict(_weights().pillar_rules)
    assert rules.pop("SURVIVAL")  # added after step 1 (TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS); it has no legacy numbers
    expected = {pillar: {rule: w for rule, w in section.items() if (pillar, rule) not in DELETED_UNREAD} for pillar, section in legacy.items()}
    assert rules == expected
    assert sum(len(v) for v in legacy.values()) == 150 and sum(len(v) for v in expected.values()) == 150 - len(DELETED_UNREAD)


def test_every_row_names_a_known_pillar_and_listened_events():
    weights, listened = _weights(), _listened()
    pillars = {p.value for p in PillarId}
    for row in weights.rows:
        assert row.pillar in pillars, row
        assert set(row.events) <= listened[row.pillar], (row.pillar, row.rule, set(row.events) - listened[row.pillar])


SURVIVAL_BASELINE = {("SURVIVAL", rule) for rule in ("meal_taken", "hunger_weakened", "hunger_starving", "stuck_starving", "need_death")}


def test_the_baseline_rows_are_the_legacy_rows_and_the_survival_rows_and_no_others():
    """A new row declares a rate; it cannot slip into the reference volumes as ``baseline: true``."""
    old = ScoringWeights.load(str(LEGACY), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")
    legacy = {(pillar, rule) for pillar, rules in old.pillar_rules.items() for rule in rules}
    assert {(row.pillar, row.rule) for row in _weights().rows if row.baseline} == (legacy - DELETED_UNREAD) | SURVIVAL_BASELINE


def test_every_emitted_event_type_has_a_row_or_a_reason():
    weights = _weights()
    rowed = {e for r in weights.rows for e in r.events}
    missing = _emitted_event_types() - rowed - set(weights.unscored_events) - set(weights.context_events) - _translated_sources()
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
    assert not set(weights.unscored_events) & _translated_sources(), "a translated source needs no reason: its targets are checked"
    assert not set(weights.unscored_events) & rowed, "an unscored event now has a row: drop its reason"
    listened = {e for ev in _listened().values() for e in ev}
    assert set(weights.context_events) <= listened
    assert not set(weights.context_events) & rowed


def test_no_emitter_events_are_exactly_the_listened_events_nothing_emits():
    weights = _weights()
    listened = {e for ev in _listened().values() for e in ev}
    assert set(weights.no_emitter_events) == listened - _emitted_event_types() - set(weights.context_events)


def _rules_the_table_scorer_scores(scorer: TableScorer) -> set[str]:
    """The rule names a table scorer's records carry when each of its rows is fed its own events with a payload its condition accepts."""
    scored: set[str] = set()
    for row in _weights().rows:
        if row.pillar != scorer.PILLAR_ID.value:
            continue
        payload = {row.when.payload: row.when.values[0]} if row.when else {}
        for event in row.events:
            record = scorer.score(SimpleNamespace(event_type=event, tick=1, event_id=event, entity_id=1, payload=payload), None)  # type: ignore[arg-type]
            scored |= set(record.tags) if record else set()
    return scored


def test_unread_rows_are_exactly_the_rows_no_scorer_reads():
    """Read from each scorer class's syntax tree (self.weights["key"]), not by text search; a scorer reading a key by a non-constant expression fails here."""
    read: dict[str, set[str]] = {}
    for scorer in build_all_scorers(_weights()):
        keys, dynamic = scorer_rule_keys(type(scorer))
        assert dynamic == 0, f"{type(scorer).__name__} reads a weight by a non-constant key; the unread check cannot see it"
        # a hand scorer reads the keys its source names; the table scorer names none, so its rows are read off what it actually scores
        read[scorer.PILLAR_ID.value] = _rules_the_table_scorer_scores(scorer) if isinstance(scorer, TableScorer) else set(keys)
    for row in _weights().rows:
        assert (row.rule in read[row.pillar]) != row.unread, (row.pillar, row.rule)


def test_every_key_a_scorer_reads_has_a_row():
    weights = _weights()
    for scorer in build_all_scorers(weights):
        keys, _ = scorer_rule_keys(type(scorer))
        assert keys <= set(weights.pillar_rules[scorer.PILLAR_ID.value]), type(scorer).__name__


def test_a_scorer_key_with_no_row_fails_at_build(tmp_path):
    text = (CFG / "scoring_weights.yaml").read_text(encoding="utf-8").replace("{pillar: COMBAT, rule: combat_active,", "{pillar: COMBAT, rule: renamed_rule,", 1)
    path = tmp_path / "w.yaml"
    path.write_text(text, encoding="utf-8")
    (tmp_path / "pillars.yaml").write_text((CFG / "pillars.yaml").read_text(encoding="utf-8"), encoding="utf-8")  # a rows-format weights file has its pillars file beside it
    weights = ScoringWeights.load(str(path), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")
    with pytest.raises(KeyError, match="combat_active"):
        build_all_scorers(weights)


def test_both_weight_sets_agree_through_for_pillar_for_every_rule():
    new, old = _weights(), ScoringWeights.load(str(LEGACY), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")
    count = 0
    for pillar in PillarId:
        for rule, value in old.pillar_rules.get(pillar.value, {}).items():  # SURVIVAL has no legacy section
            if (pillar.value, rule) in DELETED_UNREAD:
                continue
            assert new.for_pillar(pillar)[rule] == value, (pillar.value, rule)
            count += 1
    assert count == 150 - len(DELETED_UNREAD)
    kept = {p: {rule for rule in r if (p, rule) not in DELETED_UNREAD} for p, r in old.pillar_rules.items()}
    assert {p: set(r) for p, r in new.pillar_rules.items() if p != "SURVIVAL"} == {p: r for p, r in kept.items() if r}


def _load_text(tmp_path, text):
    path = tmp_path / "w.yaml"
    path.write_text(text, encoding="utf-8")
    (tmp_path / "pillars.yaml").write_text((CFG / "pillars.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    return ScoringWeights.load(str(path), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")


@pytest.mark.parametrize("text, message", [
    ("rows:\n  - {pillar: NOT_A_PILLAR, rule: a, weight: 1.0}\n", "not a PillarId"),
    ("rows:\n  - {pillar: COMBAT, rule: a, weight: 1.0}\nCOMBAT:\n  b: 2.0\n", "legacy pillar sections"),
    ("rows:\n  - {pillar: COMBAT, rule: a, weight: 1.0}\nsurprise: 1\n", "unknown keys"),
    ("rows: null\n", "empty or null"),
    ("rows: []\n", "empty or null"),
])
def test_a_malformed_rows_file_is_refused_with_a_clear_error(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        _load_text(tmp_path, text)


def test_a_duplicate_row_is_refused(tmp_path):
    bad = tmp_path / "w.yaml"
    bad.write_text("rows:\n  - {pillar: COMBAT, rule: a, weight: 1.0}\n  - {pillar: COMBAT, rule: a, weight: 2.0}\n", encoding="utf-8")
    try:
        ScoringWeights.load(str(bad), str(CFG / "grade_thresholds.yaml"), str(CFG / "detection_params.yaml"), "default")
    except ValueError as exc:
        assert "duplicate row" in str(exc)
    else:
        raise AssertionError("a duplicate (pillar, rule) row must be refused")
