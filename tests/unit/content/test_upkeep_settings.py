"""The upkeep period is a one-record catalog family (data/content/world/upkeep_settings.yaml), schema-validated and part of the catalog fingerprint.

No test pins the shipped number, so retuning the data does not turn one red.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.engine.upkeep_settings import upkeep_period_ticks

REAL = Path("data/content")
FILE = "world/upkeep_settings.yaml"


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def _content_with(tmp_path, value):
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    records = yaml.safe_load((root / FILE).read_text())
    records[0]["period_ticks"] = value
    (root / FILE).write_text(yaml.safe_dump(records))
    return root


def test_changing_the_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, report = _load(REAL)
    assert FILE not in report.schema_errors
    changed, _ = _load(_content_with(tmp_path, upkeep_period_ticks(shipped) + 1))
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize("value", [0, -1, None, 1.5])
def test_a_value_below_one_is_refused_and_there_is_no_silent_default(tmp_path, value):
    repo, report = _load(_content_with(tmp_path, value))
    assert FILE in report.schema_errors
    with pytest.raises(ValueError, match="upkeep_settings.yaml"):
        upkeep_period_ticks(repo)
