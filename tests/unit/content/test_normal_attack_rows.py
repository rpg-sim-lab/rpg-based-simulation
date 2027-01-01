"""The rows of normal attacks and what their load refuses (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK, step 2)."""
from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from src.content.normal_attack_checks import (
    NormalAttackError,
    refuse_reaching_population_without_archetype,
)
from src.content.repository import CatalogRepository

ATTACKS = "entities/normal_attacks.yaml"
ITEMS = "world/items.yaml"
ARCHETYPES = "entities/entity_archetypes.yaml"


def _row(rows: list, row_id: str) -> dict:
    return next(row for row in rows if row["id"] == row_id)


def _load_changed(tmp_path: Path, file: str, change: Callable[[list], None]) -> None:
    root = tmp_path / "content"
    shutil.copytree("data/content", root)
    rows = yaml.safe_load((root / file).read_text(encoding="utf-8"))
    change(rows)
    (root / file).write_text(yaml.safe_dump(rows, sort_keys=False), encoding="utf-8")
    CatalogRepository(str(root)).load_all()


def test_the_shipped_content_loads_with_one_basic_row_a_type() -> None:
    """Control: nothing is refused, and every type of weapon has its one basic blow."""
    repo = CatalogRepository("data/content")
    repo.load_all()
    basic = sorted(a.weapon_types[0] for a in repo.normal_attacks.values() if not a.special)
    assert basic == sorted(repo.weapon_types)


@pytest.mark.parametrize(
    ("file", "change", "named"),
    [
        (ITEMS, lambda rows: _row(rows, "iron_sword").pop("weapon_type"), "iron_sword"),
        (ITEMS, lambda rows: _row(rows, "iron_sword").update(weapon_type="spear"), "spear"),
        (ATTACKS, lambda rows: rows.remove(_row(rows, "axe_blow")), "axe"),
        (ATTACKS, lambda rows: rows.append({**_row(rows, "axe_blow"), "id": "second_axe_blow"}), "second_axe_blow"),
        (ARCHETYPES, lambda rows: _row(rows, "arcane_mage").update(special_attack="no_such_attack"), "no_such_attack"),
        (ARCHETYPES, lambda rows: _row(rows, "arcane_mage").update(special_attack="axe_blow"), "axe_blow"),
        (ATTACKS, lambda rows: _row(rows, "arcane_bolt").update(strength=0), "arcane_bolt"),
        (ATTACKS, lambda rows: _row(rows, "arcane_bolt").update(pace=0), "arcane_bolt"),
        (ATTACKS, lambda rows: _row(rows, "arcane_bolt").update(range=0), "arcane_bolt"),
    ],
    ids=["weapon without a type", "unknown type", "type without a basic row", "type with two", "unknown attack", "basic row as special", "strength 0", "pace 0", "reach 0"],
)
def test_a_broken_row_stops_the_load_and_is_named(tmp_path: Path, file: str, change: Callable[[list], None], named: str) -> None:
    """Every refusal of the load names the row."""
    with pytest.raises(NormalAttackError, match=named):
        _load_changed(tmp_path, file, change)


def test_a_population_without_archetype_may_not_carry_a_longer_reach() -> None:
    """Without an archetype there is no special attack to keep the reach, so the population is refused."""
    with pytest.raises(NormalAttackError, match="sentries"):
        refuse_reaching_population_without_archetype("sentries", "mage", None, 3)
    refuse_reaching_population_without_archetype("sentries", "mage", "arcane_mage", 3)
    refuse_reaching_population_without_archetype("sentries", "guard", None, 1)
