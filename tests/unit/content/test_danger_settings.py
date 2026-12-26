"""The town-defence numbers are a one-record catalog family (data/content/perception/danger_settings.yaml), schema-validated and part of the catalog fingerprint.

No test pins a shipped number, so retuning the data does not turn one red.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.danger_settings import DangerSettingsError, danger_settings
from src.content.repository import CatalogRepository, DefendWeightError
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS

REAL = Path("data/content")
FILE = "perception/danger_settings.yaml"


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


def test_the_shipped_record_loads_with_factors_no_greater_than_one():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    s = danger_settings(repo)
    assert s.alarm_hear_radius_tiles >= ENTITY_TARGET_PERCEPTION_RADIUS
    factors = (s.defend_far_factor, s.same_faction_factor, s.trusted_factor, s.other_factor, s.hostile_factor, s.cannot_win_factor)
    assert all(0.0 <= f <= 1.0 for f in factors)


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, danger_reports_max=danger_settings(shipped).danger_reports_max + 1))
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize(
    "values",
    [
        {"alarm_hear_radius_tiles": int(ENTITY_TARGET_PERCEPTION_RADIUS) - 1},
        {"cry_noise_level": "deafening"},
        {"danger_reports_max": 0},
        {"danger_report_forget_ticks": 0},
        {"report_merge_radius_tiles": -1},
        {"defend_far_factor": 1.5},
        {"cannot_win_factor": -0.1},
        {"relation_factor": {"same_faction": 1.0, "trusted": 0.8, "other": 0.3}},
        {"relation_factor": {"same_faction": 1.2, "trusted": 0.8, "other": 0.3, "hostile": 0.0}},
        {"life_stage_answer_factor": {"CHILD": 0.0, "ADULT": 1.0}},
        {"life_stage_answer_factor": {"CHILD": 0.0, "ADULT": 1.0, "ELDER": 1.5}},
    ],
)
def test_a_value_outside_the_schema_is_refused_and_there_is_no_silent_default(tmp_path, values):
    repo, report = _load(_content_with(tmp_path, **values))
    assert FILE in report.schema_errors
    with pytest.raises(DangerSettingsError, match="danger_settings.yaml"):
        danger_settings(repo)


ARCHETYPES_FILE = "entities/entity_archetypes.yaml"
# The accepted values (docs/plans/systemic_world/own_land_goal_design.md, "Help for their own"): unlike the settings above, these are pinned on purpose.
DEFEND_WEIGHTS = {
    "frontier_guard": 1.0, "town_hero": 0.8, "adventurer_hero": 0.8, "village_blacksmith": 0.3, "village_worker": 0.1,
    "traveling_merchant": 0.1, "town_healer": 0.1, "goblin_scout": 0.3, "bandit_scout": 0.3,
    "bandit_cutpurse": 0.4, "goblin_raider": 0.6, "goblin_archer": 0.6, "lizardfolk_scout": 0.6,
    "orc_brute": 0.7, "dwarven_hunter": 0.7, "dragon_cult_champion": 0.7, "goblin_warlord": 0.8,
    "forest_ranger": 0.8, "orc_warchief": 0.9, "forest_druid": 0.6, "spirit_guardian": 0.6,
    "undead_sentinel": 0.5, "lizardfolk_shaman": 0.5, "moon_cult_sorcerer": 0.5, "arcane_mage": 0.4,
    "apprentice_mage": 0.3, "hungry_wolf": 0.5, "alpha_wolf": 0.8, "cave_spider": 0.0,
    "swamp_troll": 0.0, "wild_small_plant_eater": 0.0,
}


def _content_with_archetype_weight(tmp_path, archetype_id, **change):
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / ARCHETYPES_FILE
    records = yaml.safe_load(path.read_text())
    record = next(r for r in records if r["id"] == archetype_id)
    del record["defend_weight"]
    record.update(change)
    path.write_text(yaml.safe_dump(records))
    return root


def test_every_shipped_archetype_declares_its_accepted_defend_weight():
    repo, report = _load(REAL)
    assert ARCHETYPES_FILE not in report.schema_errors
    assert {i: a.defend_weight for i, a in repo.entity_archetypes.items()} == DEFEND_WEIGHTS


@pytest.mark.parametrize("change", [{}, {"defend_weight": None}], ids=["missing", "null"])
def test_an_archetype_with_no_defend_weight_is_refused_at_load_by_id(tmp_path, change):
    repo = CatalogRepository(str(_content_with_archetype_weight(tmp_path, "cave_spider", **change)))
    with pytest.raises(DefendWeightError, match="cave_spider"):
        repo.load_all()


def test_a_declared_zero_loads(tmp_path):
    repo, report = _load(_content_with_archetype_weight(tmp_path, "cave_spider", defend_weight=0.0))
    assert ARCHETYPES_FILE not in report.schema_errors
    assert repo.entity_archetypes["cave_spider"].defend_weight == 0.0


def test_a_record_with_no_life_stage_factor_is_refused(tmp_path):
    root = _content_with(tmp_path)
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    del records[0]["life_stage_answer_factor"]
    path.write_text(yaml.safe_dump(records))
    repo, report = _load(root)
    assert FILE in report.schema_errors
    with pytest.raises(DangerSettingsError, match="danger_settings.yaml"):
        danger_settings(repo)
