"""The rows a weapon and armour are put on by are data (TCK-20270102-CHANGING-GEAR-TAKES-TIME): a wrong one stops the load and names the file and the row."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.action_schema import ActionContentError
from src.content.actions import action_row, wear_row_of
from src.content.repository import CatalogRepository

REAL = Path("data/content")
ROWS = "actions/action_rows.yaml"
ITEMS = "world/items.yaml"


def _catalog(root: Path) -> CatalogRepository:
    repo = CatalogRepository(root)
    repo.load_all()
    return repo


def _tree(tmp_path: Path, name: str, records: list) -> Path:
    """The real content with one file replaced."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root)
    (root / name).write_text(yaml.safe_dump(records), encoding="utf-8")
    return root


def _shipped(name: str) -> list:
    return yaml.safe_load((REAL / name).read_text(encoding="utf-8"))


def test_every_weapon_and_armour_names_its_row_and_the_rows_hold_the_values() -> None:
    repo = _catalog(REAL)

    for item_id, item in repo.items.items():
        if "weapon" in item.categories or "armor" in item.categories:
            assert wear_row_of(item_id, repo) == ("put_on_weapon" if "weapon" in item.categories else "put_on_armour")
    for row_id, ticks in (("put_on_weapon", 5), ("put_on_armour", 20)):
        row = action_row(row_id, repo)
        assert (row.sort, row.ticks, row.quicker_with, row.stamina_per_tick, row.bar, row.when_stopped, row.stopped_by, row.not_begun) == (
            "wear", ticks, "agility", 0.0, "waits", "lost", ["target_leaves", "own_choice"], ["under_blows", "harmful_land"])


@pytest.mark.parametrize("change", [{"ticks": 0}, {"quicker_with": "luck_of_the_draw"}], ids=["no_length", "no_such_attribute"])
def test_a_wrong_value_of_the_row_stops_the_load(tmp_path: Path, change: dict) -> None:
    rows = [{**row, **change} if row["id"] == "put_on_armour" else row for row in _shipped(ROWS)]
    with pytest.raises(ActionContentError, match=r"actions/action_rows\.yaml: row 'put_on_armour'"):
        _catalog(_tree(tmp_path, ROWS, rows))


@pytest.mark.parametrize("named", [None, "repair"], ids=["no_row", "a_row_of_another_sort"])
def test_a_weapon_without_a_wear_row_stops_the_load(tmp_path: Path, named: str | None) -> None:
    items = [{**item, "used_by_action": named} if item["id"] == "iron_sword" else item for item in _shipped(ITEMS)]
    with pytest.raises(ActionContentError, match=r"world/items\.yaml: row 'iron_sword'"):
        _catalog(_tree(tmp_path, ITEMS, items))


def test_an_item_the_content_does_not_know_raises_when_its_row_is_asked_for() -> None:
    with pytest.raises(ActionContentError, match="great_sword_of_the_test"):
        wear_row_of("great_sword_of_the_test", _catalog(REAL))
