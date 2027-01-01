"""The scored brain's numbers are a one-record catalog family (data/content/strategy/decision_settings.yaml): schema-validated, part of the catalog fingerprint,
and refused at load and at catalog install when they break one of the design's checks.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.decision_settings import DecisionSettingsError, decision_settings
from src.content.repository import CatalogRepository
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.need_pull import hunger_pull

REAL = Path("data/content")
FILE = "strategy/decision_settings.yaml"

BROKEN = [
    ({"win_two_weaker": 0.0}, "cornered_body_fights"),
    ({"win_stronger": 1.0}, "stronger_rested_body_fights"),
    ({"win_equal": 0.7}, "equal_or_weaker_body_flees"),
    ({"struck_minimum": 170}, "being_struck_beats_eating"),
    ({"near_danger": 160}, "near_threat_never_beats_pressing_need"),
    ({"grudge_max": 90}, "grudge_alone_never_stands_against_stronger"),
    ({"carry_on_cap": 180}, "carry_on_cap_below_struck_minimum"),
    ({"danger_cap": 170}, "being_struck_beats_eating"),  # a cap under the struck minimum clips an engaged threat below a meal
    ({"win_two_weaker": 0.54}, "grudge_alone_never_stands_against_stronger"),  # holds one band up, breaks two bands up
    ({"grudge_max": 80}, "grudge_alone_never_stands_against_stronger"),  # holds for a new strike, breaks for a held one
]


def _content_with(tmp_path, **values):
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_shipped_record_loads():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    assert decision_settings(repo).floor > 0


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, head_start=decision_settings(shipped).head_start - 1))
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize("values,check", BROKEN, ids=[check for _, check in BROKEN])
def test_numbers_that_break_a_design_check_are_refused(tmp_path, values, check):
    repo, report = _load(_content_with(tmp_path, **values))
    assert FILE not in report.schema_errors
    with pytest.raises(DecisionSettingsError, match=check):
        decision_settings(repo)


@pytest.mark.parametrize("factors", [
    {"CHILD": 0.2, "ADULT": 1.0},
    {"CHILD": 0.2, "ADULT": 1.0, "ELDER": 0.5, "INFANT": 0.0},
    {"CHILD": 0.2, "ADULT": 1.0, "ELDER": 1.5},
], ids=["missing_stage", "unknown_stage", "above_one"])
def test_a_bad_life_stage_factor_row_is_refused(tmp_path, factors):
    repo, report = _load(_content_with(tmp_path, engage_motive_life_stage_factor=factors))
    assert FILE in report.schema_errors
    with pytest.raises(DecisionSettingsError, match="decision_settings.yaml"):
        decision_settings(repo)


@pytest.mark.parametrize("key,value", [("flight_way_tiles", 0), ("flight_blow_share", 1.5), ("flight_way_tiles", None), ("flight_blow_share", None)],
                         ids=["no_way", "share_above_one", "no_way_value", "no_share_value"])
def test_a_bad_flight_number_is_refused_naming_the_file(tmp_path, key, value):
    repo, report = _load(_content_with(tmp_path, **{key: value}))
    assert FILE in report.schema_errors
    with pytest.raises(DecisionSettingsError, match="decision_settings.yaml"):
        decision_settings(repo)


def test_a_missing_record_raises_and_names_the_file(tmp_path):
    root = _content_with(tmp_path)
    (root / FILE).write_text("[]\n")
    repo, _ = _load(root)
    with pytest.raises(DecisionSettingsError, match="decision_settings.yaml"):
        decision_settings(repo)


def test_a_catalog_with_a_broken_value_is_not_installed(tmp_path):
    repo, _ = _load(_content_with(tmp_path, carry_on_cap=180))
    try:
        with pytest.raises(DecisionSettingsError):
            configure_behavior_consumers(repo)
    finally:
        reset_behavior_consumers()


def test_the_need_values_are_the_engines_hunger_pull():
    """155 and 160 are written in the data file until the switch-over; this ties them to the engine's pull at the hunger line and at hunger 100."""
    repo, _ = _load(REAL)
    rules = decision_settings(repo)
    assert hunger_pull(95.0, 95.0, 0.0, 0.0) == pytest.approx(rules.pressing_need)
    assert hunger_pull(100.0, 100.0, 0.0, 0.0) == pytest.approx(rules.carry_on_cap)
