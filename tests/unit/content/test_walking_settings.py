"""What a load does to a step is a one-record catalog family (data/content/movement/walking_settings.yaml), schema-validated and part of the catalog fingerprint."""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.walking_settings import WalkingSettingsError, walking_settings

REAL = Path("data/content")
FILE = "movement/walking_settings.yaml"


def _content_with(tmp_path, name, **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_shipped_values_load_without_a_schema_error():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    settings = walking_settings(repo)
    assert (settings.capacity_base, settings.capacity_per_strength, settings.capacity_strength_floor) == (50.0, 3.0, 5)
    assert dict(settings.size_factor) == {"small": 0.7, "medium": 1.0, "large": 1.6}
    assert (settings.load_free_share, settings.load_full_share, settings.load_full_factor) == (0.25, 1.0, 1.4)
    assert settings.claim_wait_credit_max == 5


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, "c", load_full_factor=1.5))
    assert walking_settings(changed).load_full_factor == 1.5
    assert changed.fingerprint != shipped.fingerprint


def test_a_free_share_above_the_full_one_is_refused_and_there_is_no_silent_default(tmp_path):
    repo, report = _load(_content_with(tmp_path, "bad", load_free_share=0.9, load_full_share=0.5))
    assert FILE in report.schema_errors
    with pytest.raises(WalkingSettingsError, match="walking_settings.yaml"):
        walking_settings(repo)
