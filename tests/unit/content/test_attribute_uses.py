"""What an attribute point gives is one data table (data/content/progression/attribute_uses.yaml, TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE)."""
from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import src.content.attribute_uses as reader
from src.content.attribute_uses import attribute_uses
from src.content.repository import CatalogRepository
from src.content.settings_schema import AttributeUsesError, check_attribute_use_rows
from src.core.builder import V2EntityBuilder
from src.core.derived_stats import AttributeUse, attribute_amount, attribute_stat_terms
from src.core.state import AttributeComponent
from src.progression.leveling import LevelingService

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

REAL = Path("data/content")
FILE = "progression/attribute_uses.yaml"


def _catalog(path: Path) -> CatalogRepository:
    repo = CatalogRepository(str(path))
    repo.load_all(strict=True)
    return repo


def _content_with(tmp_path: Path, edit) -> Path:
    """A copy of the shipped content with ``edit`` applied to the rows of the table."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    edit(records[0]["uses"])
    path.write_text(yaml.safe_dump(records))
    return root


def _derived(monkeypatch: pytest.MonkeyPatch, catalog: CatalogRepository) -> tuple:
    """(health, attack, defence, dodge) the derivation gives one fixed body under ``catalog``."""
    monkeypatch.setattr(reader, "warmed_catalog", lambda: catalog)
    body = AttributeComponent(strength=11, agility=9, vitality=13, endurance=7, intelligence=20)
    out = LevelingService.recalculate_combat_stats(body)
    return out["max_hp"], out["atk"], out["def_stat"], out["evasion"]


def test_the_shipped_rows_give_todays_formulas_at_every_height() -> None:
    uses = attribute_uses(_catalog(REAL))
    for point in range(1, 100):
        other = 100 - point
        body = AttributeComponent(strength=point, agility=point, vitality=point, endurance=other)
        chance = min(0.35, 0.01 * max(0, point - 5))
        assert attribute_stat_terms(body, uses) == (point * 2 + int(other * 0.5), point * 0.5, point * 0.3, pytest.approx(chance))


def test_every_stat_profile_comes_back_after_a_derivation() -> None:
    repo = _catalog(REAL)
    assert repo.stats_profiles
    for profile in repo.stats_profiles.values():
        for point in (1, 5, 6, 37, 99):
            combat = (V2EntityBuilder(1)
                      .attributes(strength=point, agility=point, vitality=point, endurance=point)
                      .combat(max_hp=profile.max_hp, atk=profile.atk, def_stat=profile.def_stat)
                      .spawn_combat_stats_are_final(attribute_uses(repo))
                      .build()).combat
            out = LevelingService.recalculate_combat_stats(
                AttributeComponent(strength=point, agility=point, vitality=point, endurance=point),
                base_hp=combat.base_hp, base_atk=combat.base_atk, base_def=combat.base_def, base_evasion=combat.base_evasion,
            )
            assert (out["max_hp"], out["atk"], out["def_stat"]) == (combat.max_hp, combat.atk, combat.def_stat), (profile.id, point)
            assert out["evasion"] == pytest.approx(combat.evasion, abs=1e-12), (profile.id, point)


@pytest.mark.parametrize(("change", "health_delta", "attack_delta"), [
    ({"per_point": 3.0}, 13, 0.0),
    ({"counted_from": 5}, -10, 0.0),
    ({"most": 4.0}, -22, 0.0),
    ({"attribute": "intelligence"}, 14, 0.0),
    ({"changes": "physical_attack"}, -26, 26.0),
])
def test_each_field_of_a_row_changes_the_derived_body(tmp_path, monkeypatch, change, health_delta, attack_delta) -> None:
    """The first row is vitality to largest health; ``how`` has one word, so another one stops the load below."""
    health, attack, defence, dodge = _derived(monkeypatch, _catalog(REAL))
    changed = _catalog(_content_with(tmp_path, lambda rows: rows[0].update(change)))
    assert _derived(monkeypatch, changed) == (health + health_delta, attack + attack_delta, defence, dodge)


def test_changing_an_amount_changes_the_catalog_fingerprint(tmp_path) -> None:
    changed = _catalog(_content_with(tmp_path, lambda rows: rows[2].update(per_point=0.75)))
    assert changed.fingerprint != _catalog(REAL).fingerprint


@pytest.mark.parametrize(("per_point", "most", "points", "added"), [
    (2.0, 7.0, 3, 6.0), (2.0, 7.0, 50, 7.0), (-2.0, -7.0, 3, -6.0), (-2.0, -7.0, 50, -7.0), (2.0, None, 50, 100.0),
])
def test_most_is_the_most_a_row_adds(per_point, most, points, added) -> None:
    uses = (AttributeUse("strength", "physical_attack", "adds", per_point, 0, most),)
    assert attribute_amount(uses, "physical_attack", AttributeComponent(strength=points)) == added


def test_points_below_the_start_add_nothing() -> None:
    uses = (AttributeUse("agility", "graze_chance", "adds", 0.5, 5, None),)
    assert [attribute_amount(uses, "graze_chance", AttributeComponent(agility=p)) for p in (2, 5, 7)] == [0.0, 0.0, 1.0]


@pytest.mark.parametrize(("edit", "row"), [
    (lambda rows: rows[1].update(attribute="luck"), "row 2"),
    (lambda rows: rows[2].update(changes="mana"), "row 3"),
    (lambda rows: rows[3].update(how="doubles"), "row 4"),
    (lambda rows: rows.append(dict(rows[0])), "row 11"),  # 10 shipped rows + the copy
    (lambda rows: (rows[8].pop("most"), rows[8].update(per_point=-0.01)), "row 9"),
    (lambda rows: (rows[9].pop("most"), rows[9].update(per_point=-0.05)), "row 10"),
    (lambda rows: rows[5].pop("half_at"), "row 6"),
    (lambda rows: rows[5].update(most=0.5), "row 6"),
    (lambda rows: rows[5].update(per_point=1.0), "row 6"),
    (lambda rows: rows[5].update(changes="physical_attack"), "row 6"),
    (lambda rows: rows[0].update(half_at=49.0), "row 1"),
    (lambda rows: rows[0].update(most=-1.0), "row 1"),
    (lambda rows: rows[4].pop("per_point"), "row 5"),
    (lambda rows: rows[4].pop("counted_from"), "row 5"),
    (lambda rows: rows[0].update(height=3), "row 1"),
    (lambda rows: rows[0].update(counted_from=3), "row 1"),
    (lambda rows: rows[0].update(per_point="2"), "row 1"),
])
@pytest.mark.parametrize("strict", [True, False])
def test_a_wrong_row_stops_the_load_naming_file_and_row(tmp_path, edit, row, strict) -> None:
    repo = CatalogRepository(str(_content_with(tmp_path, edit)))
    with pytest.raises(AttributeUsesError, match=rf"progression/attribute_uses\.yaml: .*{row} "):
        repo.load_all(strict=strict)


def test_two_ways_for_one_target_are_refused_naming_the_row() -> None:
    """Only one way has a word today, so the second one is handed to the check directly."""
    rows = [SimpleNamespace(attribute="vitality", changes="largest_health", how="adds"),
            SimpleNamespace(attribute="endurance", changes="largest_health", how="shares")]
    with pytest.raises(ValueError, match=r"row 2 \(endurance -> largest_health\).*already has the way 'adds'"):
        check_attribute_use_rows(rows)


def test_a_catalog_without_the_table_names_the_file() -> None:
    with pytest.raises(AttributeUsesError, match="data/content/progression/attribute_uses.yaml"):
        attribute_uses(SimpleNamespace(attribute_uses={}))
