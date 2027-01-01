"""The limit on creature cards is a one-record catalog family (data/content/social/creature_card_settings.yaml), schema-validated and part of the catalog fingerprint.

No test pins a shipped number, so retuning the data does not turn one red.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.creature_card_settings import (
    CreatureCardSettingsError,
    creature_card_settings,
)
from src.content.repository import CatalogRepository

REAL = Path("data/content")
FILE = "social/creature_card_settings.yaml"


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
    settings = creature_card_settings(repo)
    assert 0 <= settings.protected_max <= settings.cards_max
    assert settings.fresh_ticks >= 0
    assert -1.0 <= settings.heir_feeling_min <= 1.0


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, cards_max=creature_card_settings(shipped).cards_max + 1))
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize(
    "values",
    [
        {"cards_max": 0},
        {"protected_max": -1},
        {"cards_max": 2, "protected_max": 3},
        {"fresh_ticks": -1},
        {"grudge_max": 0},
        {"heir_feeling_min": -1.01},
        {"heir_feeling_min": 1.01},
    ],
)
def test_a_value_outside_the_schema_is_refused_and_there_is_no_silent_default(tmp_path, values):
    repo, report = _load(_content_with(tmp_path, **values))
    assert FILE in report.schema_errors
    with pytest.raises(CreatureCardSettingsError, match="creature_card_settings.yaml"):
        creature_card_settings(repo)
