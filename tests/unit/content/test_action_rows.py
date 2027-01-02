"""The action rows are data (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): every wrong row stops the load, and a length follows the row and the attribute."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.action_schema import ActionContentError
from src.content.actions import action_row, action_settings, action_ticks, known_action
from src.content.repository import CatalogRepository
from src.content.settings_schema import BlowSettingsError
from src.core.state import AttributeComponent

REAL = Path("data/content")
ROWS = "actions/action_rows.yaml"
SETTINGS = "actions/action_settings.yaml"


def _catalog(root: Path) -> CatalogRepository:
    repo = CatalogRepository(root)
    repo.load_all()
    return repo


def _tree(tmp_path: Path, rows=None, settings=None) -> Path:
    """The real content, with the rows or the shared record replaced."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root)
    if rows is not None:
        (root / ROWS).write_text(yaml.safe_dump(rows), encoding="utf-8")
    if settings is not None:
        (root / SETTINGS).write_text(yaml.safe_dump(settings), encoding="utf-8")
    return root


def _row(**changes):
    row = {"id": "chop", "sort": "take", "ticks": 20, "stamina_per_tick": 0.0, "bar": "waits", "when_stopped": "lost"}
    row.update(changes)
    return {k: v for k, v in row.items() if v is not None}


def test_the_shipped_rows_load() -> None:
    repo = _catalog(REAL)
    assert {"harvest_heavy", "harvest_light", "pick_up", "loot", "paid_shift"} <= set(repo.action_rows)
    assert action_row("paid_shift", repo).ticks == 200
    assert action_row("loot", repo).ticks == action_row("pick_up", repo).ticks == 10
    assert action_settings(repo).most == 0.25


@pytest.mark.parametrize("changes", [
    {"sort": "cook"}, {"not_begun": ["too_dark"]}, {"quicker_with": "luck_of_the_draw"}, {"serves_need": "boredom"}, {"bar": "spins"}, {"when_stopped": "kept"},
    {"ticks": 0}, {"ticks": "soon"}, {"ticks": 2.5}, {"stamina_per_tick": -1.0}, {"hit_share": 1.5}, {"hit_points": 0.0},
    {"part_worth": 0.5}, {"when_stopped": "part", "part_worth": 1.5}, {"per_point": 0.01}, {"quicker_with": "strength", "most": 2.0},
    {"head_start": -1.0}, {"formula": "ticks / 2"},
])
def test_a_wrong_row_stops_the_load_naming_the_file_and_the_row(tmp_path: Path, changes) -> None:
    with pytest.raises(ActionContentError, match=r"actions/action_rows\.yaml: row 'chop': "):
        _catalog(_tree(tmp_path, rows=[_row(**changes)]))


@pytest.mark.parametrize(("name", "price", "message"), [
    ("paid_shift", 0.6, r"stamina_per_tick 0\.6 x 200 ticks .* 100"),
    ("harvest_heavy", 60.0, r"stamina_per_tick 60\.0 x \d+ ticks .* 100"),  # the longest thing that names the row counts
    ("paid_shift", 0.05, r"stamina_per_tick 0\.05 .* 0\.1"),  # the compactor would drop it
])
def test_a_price_no_body_could_pay_or_too_small_to_be_kept_stops_the_load(tmp_path: Path, name: str, price: float, message: str) -> None:
    shipped = yaml.safe_load((REAL / ROWS).read_text(encoding="utf-8"))
    rows = [{**row, "stamina_per_tick": price} if row["id"] == name else row for row in shipped]
    with pytest.raises(ActionContentError, match=rf"actions/action_rows\.yaml: row '{name}': {message}"):
        _catalog(_tree(tmp_path, rows=rows))


def test_a_price_on_a_strike_stops_the_load(tmp_path: Path) -> None:
    shipped = yaml.safe_load((REAL / ROWS).read_text(encoding="utf-8"))
    rows = [{**row, "stamina_per_tick": 0.2} if row["id"] == "blow" else row for row in shipped]
    with pytest.raises(ActionContentError, match=r"actions/action_rows\.yaml: row 'blow': .*price stands on the skill"):
        _catalog(_tree(tmp_path, rows=rows))


def test_a_wrong_word_for_stamina_between_blows_stops_the_load(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    path = root / "combat/blow_settings.yaml"
    records = yaml.safe_load(path.read_text(encoding="utf-8"))
    records[0]["stamina_between_blows"] = "sometimes"
    path.write_text(yaml.safe_dump(records), encoding="utf-8")
    with pytest.raises(BlowSettingsError, match=r"(?s)combat/blow_settings\.yaml.*stamina_between_blows"):
        _catalog(root)


@pytest.mark.parametrize("changes", [
    {"per_point": -0.01}, {"most": 1.5}, {"head_start": -1.0}, {"stamina_return_per_tick": -1.0}, {"stamina_return_at_rest_per_tick": -1.0},
    {"stamina_return_per_tick": 0.0}, {"stamina_return_at_rest_per_tick": 0.0},
])
def test_a_wrong_shared_number_stops_the_load(tmp_path: Path, changes) -> None:
    record = {**yaml.safe_load((REAL / SETTINGS).read_text(encoding="utf-8"))[0], **changes}
    with pytest.raises(ActionContentError, match=r"actions/action_settings\.yaml: row 'action_settings': "):
        _catalog(_tree(tmp_path, settings=[record]))


@pytest.mark.parametrize(("strength", "ticks"), [(5, 20), (3, 20), (15, 18), (99, 15)])
def test_the_length_follows_the_attribute(strength: int, ticks: int) -> None:
    repo = _catalog(REAL)
    assert action_ticks("harvest_heavy", AttributeComponent(strength=strength), target_ticks=20, catalog=repo) == ticks


def test_a_from_target_row_takes_the_things_number_and_refuses_none() -> None:
    repo = _catalog(REAL)
    assert action_ticks("harvest_light", AttributeComponent(strength=99), target_ticks=8, catalog=repo) == 8
    with pytest.raises(ActionContentError, match="from the target"):
        action_ticks("harvest_light", AttributeComponent(), catalog=repo)


@pytest.mark.parametrize(("name", "changes"), [
    ("pick_up", None), ("loot", None), ("paid_shift", None),
    ("pick_up", {"sort": "work"}), ("loot", {"sort": "work"}), ("paid_shift", {"sort": "take"}),
    ("pick_up", {"ticks": "from_target"}), ("paid_shift", {"ticks": "from_target"}),
    ("harvest_heavy", {"when_stopped": "part"}),
], ids=["pick_up_gone", "loot_gone", "shift_gone", "pick_up_is_work", "loot_is_work", "shift_is_take", "pick_up_from_target", "shift_from_target", "part_of_a_node"])
def test_a_row_the_code_cannot_use_stops_the_load_naming_the_file_and_the_row(tmp_path: Path, name: str, changes) -> None:
    shipped = yaml.safe_load((REAL / ROWS).read_text(encoding="utf-8"))
    rows = [row if row["id"] != name else {**row, **(changes or {})} for row in shipped if changes is not None or row["id"] != name]
    if changes == {"sort": "take"}:  # a take row may not pay a part
        rows = [row if row["id"] != name else {k: v for k, v in {**row, "when_stopped": "lost"}.items() if k != "part_worth"} for row in rows]

    with pytest.raises(ActionContentError, match=rf"actions/action_rows\.yaml: row '{name}'"):
        _catalog(_tree(tmp_path, rows=rows))


def test_a_row_added_in_data_only_is_followed(tmp_path: Path) -> None:
    shipped = yaml.safe_load((REAL / ROWS).read_text(encoding="utf-8"))  # the resource rows name the gathering rows, so they stay
    repo = _catalog(_tree(tmp_path, rows=[*shipped, _row(quicker_with="agility", per_point=0.05, most=0.5)]))
    assert action_ticks("chop", AttributeComponent(agility=9), catalog=repo) == 16
    assert known_action("chop_more", repo) is None
    with pytest.raises(ActionContentError, match="no action 'chop_more'"):
        action_row("chop_more", repo)
