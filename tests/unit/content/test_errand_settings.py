"""The errand settings family: one record, read from the catalog, part of its fingerprint."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.errand_settings import (
    ERRAND_SETTINGS_FILE,
    ErrandSettingsError,
    errand_settings,
)
from src.content.repository import CatalogRepository
from src.core.strategic import ErrandAct
from src.strategy.errand import ERRAND_ACTS

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("unit")]

REAL = Path("data/content")
FILE = "strategy/errand_settings.yaml"


def _load(tmp_path, name, option=None, **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    records[0]["options"][0].update(option or {})
    path.write_text(yaml.safe_dump(records))
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_record_loads_with_its_visit_option():
    record = errand_settings()
    assert [(o.id, o.drive, o.act, o.places) for o in record.options] == [("visit_building", "curiosity", ErrandAct.LOOK, ["building"])]
    assert (record.look_ticks, record.rest_ticks) == (10, 2400)


def test_every_act_has_its_function():
    assert set(ERRAND_ACTS) == {act.value for act in ErrandAct}


def test_a_catalog_without_the_record_is_refused():
    class Empty:
        errand_settings = {}

    with pytest.raises(ErrandSettingsError, match=ERRAND_SETTINGS_FILE):
        errand_settings(Empty())


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    a, a_again, b = (_load(tmp_path, name, **values)[0] for name, values in (("a", {}), ("a_again", {}), ("b", {"look_ticks": 11})))
    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint


@pytest.mark.parametrize("name, option, field", [("act", {"act": "sing"}, "act"), ("place", {"places": ["carcass"]}, "places")])
def test_an_unknown_act_or_place_class_is_refused_at_load(tmp_path, name, option, field):
    repo, report = _load(tmp_path, name, option=option)
    assert field in str(report.schema_errors)
    with pytest.raises(ErrandSettingsError):
        errand_settings(repo)


def test_a_row_naming_an_unknown_place_class_fails_at_load_naming_the_row_and_the_class(tmp_path):
    repo, report = _load(tmp_path, "unknown_class", option={"places": ["node"]})
    errors = str(report.schema_errors)
    assert "visit_building" in errors and "unknown place class" in errors and "node" in errors
    with pytest.raises(ErrandSettingsError):
        errand_settings(repo)
