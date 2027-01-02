"""The values of mending are data (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR): a wrong one stops the load and names the file and the row."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.action_schema import ActionContentError
from src.content.actions import action_row, mend_settings
from src.content.repository import CatalogRepository

REAL = Path("data/content")
SETTINGS = "actions/mend_settings.yaml"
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


def test_the_shipped_values_and_the_repair_row_load() -> None:
    repo = _catalog(REAL)
    record = mend_settings(repo)

    assert (record.full_price_share, record.least_price, record.mend_at_or_below) == (0.5, 1, 50.0)
    row = action_row("repair", repo)
    assert (row.sort, row.ticks, row.stamina_per_tick, row.when_stopped, row.not_begun) == ("mend", 40, 0.0, "lost", ["under_blows"])
    assert repo.items["repair_kit"].used_by_action == "repair"


@pytest.mark.parametrize("changes", [
    {"full_price_share": 0.0}, {"full_price_share": "half"}, {"least_price": 0}, {"least_price": 1.5},
    {"mend_at_or_below": -1.0}, {"mend_at_or_below": 101.0}, {"kit_item": "repair_kit"},
])
def test_a_wrong_value_stops_the_load_naming_the_file_and_the_row(tmp_path: Path, changes: dict) -> None:
    record = {**_shipped(SETTINGS)[0], **changes}
    with pytest.raises(ActionContentError, match=r"actions/mend_settings\.yaml: row 'mend_settings': "):
        _catalog(_tree(tmp_path, SETTINGS, [record]))


def test_a_wrong_word_for_what_keeps_it_from_starting_stops_the_load(tmp_path: Path) -> None:
    rows = [{**row, "not_begun": ["rain"]} if row["id"] == "repair" else row for row in _shipped(ROWS)]
    with pytest.raises(ActionContentError, match=r"actions/action_rows\.yaml: row 'repair': not_begun"):
        _catalog(_tree(tmp_path, ROWS, rows))


def test_an_item_that_names_no_action_row_stops_the_load(tmp_path: Path) -> None:
    items = [{**item, "used_by_action": "polish"} if item["id"] == "repair_kit" else item for item in _shipped(ITEMS)]
    with pytest.raises(ActionContentError, match=r"world/items\.yaml: row 'repair_kit': used_by_action 'polish'"):
        _catalog(_tree(tmp_path, ITEMS, items))


def test_a_changed_value_moves_the_fingerprint(tmp_path: Path) -> None:
    record = {**_shipped(SETTINGS)[0], "full_price_share": 0.25}

    assert _catalog(_tree(tmp_path, SETTINGS, [record])).fingerprint != _catalog(REAL).fingerprint
