"""The power judgement's numbers are a one-record catalog family (data/content/strategy/power_settings.yaml), schema-validated and part of the catalog fingerprint.

No test pins a shipped number, so retuning the data does not turn one red.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.power_settings import PowerSettingsError, band_of, power_settings
from src.content.repository import CatalogRepository

REAL = Path("data/content")
FILE = "strategy/power_settings.yaml"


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


def test_the_shipped_record_loads_with_increasing_cuts_and_a_step_above_one():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    settings = power_settings(repo)
    assert len(settings.band_cuts) == 3 and list(settings.band_cuts) == sorted(set(settings.band_cuts))
    assert settings.band_step > 1


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, company_min_bodies=power_settings(shipped).company_min_bodies + 1))
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize(
    "values",
    [
        {"band_cuts": [1.0, 2.0]},
        {"band_cuts": [1.0, 2.0, 3.0, 4.0]},
        {"band_cuts": [1.0, 1.0, 2.0]},
        {"band_cuts": [3.0, 2.0, 1.0]},
        {"band_cuts": [0.0, 1.0, 2.0]},
        {"band_cuts": [1.0, 2.0, float("nan")]},
        {"band_step": 1.0},
        {"basis_confidence": {"observed": 0.5, "fought": 0.5}},
        {"basis_confidence": {"observed": 0.5, "fought": 0.5, "kind_belief": 1.5}},
        {"condition_fraction": 0.0},
        {"company_radius_tiles": 0},
        {"company_enemy_radius_tiles": 0},
        {"company_enemy_radius_tiles": 5.5},
        {"company_min_bodies": 0},
    ],
)
def test_a_value_outside_the_schema_is_refused_and_there_is_no_silent_default(tmp_path, values):
    repo, report = _load(_content_with(tmp_path, **values))
    assert FILE in report.schema_errors
    with pytest.raises(PowerSettingsError, match="power_settings.yaml"):
        power_settings(repo)


def test_the_enemy_radius_is_required(tmp_path):
    root = _content_with(tmp_path)
    records = yaml.safe_load((root / FILE).read_text())
    del records[0]["company_enemy_radius_tiles"]
    (root / FILE).write_text(yaml.safe_dump(records))
    _repo, report = _load(root)
    assert FILE in report.schema_errors


def test_a_value_on_a_cut_is_in_the_upper_band():
    cuts = (10.0, 20.0, 30.0)
    assert [band_of(p, cuts) for p in (0.0, 9.9, 10.0, 10.1, 20.0, 29.9, 30.0, 10_000.0)] == [0, 0, 1, 1, 2, 2, 3, 3]
