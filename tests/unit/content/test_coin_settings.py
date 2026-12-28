"""The coin settings family: one record, read from the catalog, part of its fingerprint."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.coin_settings import (
    COIN_SETTINGS_FILE,
    CoinSettingsError,
    coin_settings,
)
from src.content.repository import CatalogRepository
from src.engine.coin_reserve import coin_reserve
from src.engine.service_prices import EAT_PRICE_GOLD

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("unit")]

REAL = Path("data/content")
FILE = "strategy/coin_settings.yaml"


def _load(tmp_path, name, **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    repo = CatalogRepository(str(root))
    repo.load_all()
    return repo


def test_the_reserve_is_its_meals_at_the_inn_price():
    record = coin_settings()
    assert (record.coin_reserve_meals, record.coin_want_base, record.coin_want_per_drive) == (4, 0.5, 0.5)
    assert coin_reserve() == 4 * EAT_PRICE_GOLD
    assert (record.shop_buy_price_factor, record.shop_sell_price_factor) == (1.2, 0.8)


def test_a_catalog_without_the_record_is_refused():
    class Empty:
        coin_settings = {}

    with pytest.raises(CoinSettingsError, match=COIN_SETTINGS_FILE):
        coin_settings(Empty())


def test_changing_the_reserve_changes_the_catalog_fingerprint(tmp_path):
    a, a_again, b = (_load(tmp_path, name, **values) for name, values in (("a", {}), ("a_again", {}), ("b", {"coin_reserve_meals": 5})))
    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint
