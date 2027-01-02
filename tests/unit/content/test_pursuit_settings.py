"""Divergence 2.270: the held-pursuit law's numbers are a one-record catalog family (data/content/movement/pursuit_settings.yaml), schema-validated and part of the catalog fingerprint."""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.pursuit_settings import PursuitSettings, PursuitSettingsError, pursuit_settings
from src.content.repository import CatalogRepository

REAL = Path("data/content")
FILE = "movement/pursuit_settings.yaml"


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
    assert pursuit_settings(repo) == PursuitSettings(10, 3, 0.5, 0.6, 0.2, 0.8, 10, 5, 0.5)


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, "c", redecide_cadence_ticks=5))
    assert pursuit_settings(changed).redecide_cadence_ticks == 5
    assert changed.fingerprint != shipped.fingerprint


def test_a_lower_bound_above_the_upper_one_is_refused_and_there_is_no_silent_default(tmp_path):
    repo, report = _load(_content_with(tmp_path, "bad", press_on_min=0.9, press_on_max=0.1))
    assert FILE in report.schema_errors
    with pytest.raises(PursuitSettingsError, match="pursuit_settings.yaml"):
        pursuit_settings(repo)
