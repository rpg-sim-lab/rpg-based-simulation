"""The weight of an item that declares none comes from the content record of its sort (data/content/world/item_sort_weights.yaml)."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.core.items import ItemRegistry

FILE = "world/item_sort_weights.yaml"


def _repo(root: Path) -> CatalogRepository:
    repo = CatalogRepository(str(root))
    repo.load_all()
    return repo


def _content_with(tmp_path: Path, **changed: float) -> Path:
    content = tmp_path / "content"
    shutil.copytree("data/content", content)
    rows = yaml.safe_load((content / FILE).read_text(encoding="utf-8"))
    rows[0].update(changed)
    (content / FILE).write_text(yaml.safe_dump(rows), encoding="utf-8")
    return content


def _weights(repo: CatalogRepository) -> dict:
    record = repo.item_sort_weights["item_sort_weights"]
    return {sort: getattr(record, sort) for sort in ("armor", "weapon", "consumable", "currency", "other")}


@pytest.fixture
def table():
    """The item table as the test found it, weights included."""
    items, weights = ItemRegistry._items, ItemRegistry._sort_weights
    yield ItemRegistry
    ItemRegistry._items, ItemRegistry._sort_weights = items, weights


def test_the_shipped_numbers() -> None:
    assert _weights(_repo(Path("data/content"))) == {"armor": 8.0, "weapon": 3.0, "consumable": 0.2, "currency": 0.001, "other": 1.0}


def test_an_items_own_weight_wins_over_its_sort_and_a_changed_sort_number_moves_the_item(table) -> None:
    rows = {"plate": {"id": "plate", "categories": ["armor"], "base_value": 10},
            "feather": {"id": "feather", "categories": ["armor"], "base_value": 10, "metadata": {"weight": 0.5}}}
    weights = _weights(_repo(Path("data/content")))
    table.bootstrap(rows, weights)
    assert (table.get("plate").weight, table.get("feather").weight) == (8.0, 0.5)
    table.bootstrap(rows, {**weights, "armor": 12.0})
    assert (table.get("plate").weight, table.get("feather").weight) == (12.0, 0.5)


def test_an_item_that_needs_a_number_nobody_gave_is_refused_naming_the_file(table) -> None:
    with pytest.raises(ValueError, match="item_sort_weights.yaml"):
        table.bootstrap({"plate": {"id": "plate", "categories": ["armor"], "base_value": 10}}, {})


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path: Path) -> None:
    assert _repo(_content_with(tmp_path, armor=9.0)).fingerprint != _repo(Path("data/content")).fingerprint
