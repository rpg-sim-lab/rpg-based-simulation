"""The gear settings family: one record, read from the catalog, part of its fingerprint."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.gear_settings import (
    GEAR_SETTINGS_FILE,
    GearSettingsError,
    gear_settings,
)
from src.content.repository import CatalogRepository
from src.core.strategic import ErrandAct, GoalKind
from src.engine.errand_ways import way_of

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("unit")]


def _load(tmp_path, name, **values):
    root = tmp_path / name
    shutil.copytree(Path("data/content"), root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / "strategy/gear_settings.yaml"
    records = yaml.safe_load(path.read_text())
    records[0]["options"][0].update(values)
    path.write_text(yaml.safe_dump(records))
    repo = CatalogRepository(str(root))
    repo.load_all()
    return repo


def test_the_record_loads_with_buy_first_and_every_row_has_its_way():
    options = gear_settings().options

    assert (options[0].id, options[0].act, options[0].places, options[0].serves) == ("buy", ErrandAct.BUY, ["shop"], "BUY")
    assert (options[0].bid_base, options[0].bid_per_gain, options[0].bid_cap) == (20.0, 1.0, 40.0)
    assert (options[1].id, options[1].act, options[1].places, options[1].serves) == ("mend", ErrandAct.MEND, ["blacksmith"], "REPAIR")
    assert (options[1].bid_base, options[1].bid_per_gain, options[1].bid_cap) == (20.0, 1.0, 40.0)
    assert all(way_of(GoalKind.GEAR, o.act.value) is not None for o in options)


def test_a_catalog_without_the_record_is_refused():
    class Empty:
        gear_settings: dict = {}

    with pytest.raises(GearSettingsError, match=GEAR_SETTINGS_FILE):
        gear_settings(Empty())


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    a, a_again, b = _load(tmp_path, "a"), _load(tmp_path, "a_again"), _load(tmp_path, "b", bid_cap=41.0)

    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint
