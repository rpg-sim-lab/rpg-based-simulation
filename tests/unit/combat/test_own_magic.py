"""A body's own magic: what its magic attack starts from before its attributes, by the stat profile of its archetype (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK).

The expected number of the first test was written down from the code before the stat profiles carried the value: 8 plus half of intelligence 5."""
from __future__ import annotations

import dataclasses
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from src.content import attribute_uses as uses_reader
from src.content import blow_settings as settings_reader
from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.content.schema import OwnMagicError
from src.core.builder import V2EntityBuilder
from src.core.skills import SkillCategory
from src.core.state import EntityState
from src.engine.blow_numbers import attack_of
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract

MAGIC = SkillCategory.MAGICAL
REAL = Path("data/content")


def _catalog(path: Path) -> CatalogRepository:
    repo = CatalogRepository(str(path))
    repo.load_all(strict=True)
    return repo


def _body(catalog: CatalogRepository, archetype_id: str) -> EntityState:
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve(archetype_id))
    return ArchetypeEntityFactory().build_entity(1, contract, EntitySpawnContext(position=(5.0, 5.0)), 42)


def test_the_magic_attack_of_every_archetype_is_its_profile_s_own_magic_and_half_its_intelligence() -> None:
    """10.5 for an ordinary body; the full magic users, the spirit and the dragon have more of their own (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC)."""
    catalog = _catalog(REAL)
    got = {archetype_id: attack_of(_body(catalog, archetype_id), MAGIC) for archetype_id in catalog.entity_archetypes}
    more = dict.fromkeys(("arcane_mage", "moon_cult_sorcerer", "lizardfolk_shaman"), 13.5) | {"spirit_guardian": 14.5, "dragon_cult_champion": 24.5}
    assert got == dict.fromkeys(catalog.entity_archetypes, 10.5) | more


def _content_with(tmp_path: Path, file: str, edit: Callable[[list], None]) -> Path:
    """A copy of the shipped content with ``edit`` applied to the records of ``file``."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    records = yaml.safe_load((root / file).read_text(encoding="utf-8"))
    edit(records)
    (root / file).write_text(yaml.safe_dump(records, sort_keys=False), encoding="utf-8")
    return root


def _row(records: list, row_id: str) -> dict:
    return next(row for row in records if row["id"] == row_id)


def _ask(monkeypatch: pytest.MonkeyPatch, catalog: CatalogRepository) -> None:
    monkeypatch.setattr(uses_reader, "warmed_catalog", lambda: catalog)
    monkeypatch.setattr(settings_reader, "warmed_catalog", lambda: catalog)


def test_own_magic_of_one_profile_moves_its_bodies_and_no_others(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The value is read when asked, by the profile the archetype names."""
    shipped = _catalog(REAL)
    bodies = {archetype_id: _body(shipped, archetype_id) for archetype_id in shipped.entity_archetypes}  # made before the change: nothing is stored on them
    of_ranger = {archetype_id for archetype_id, row in shipped.entity_archetypes.items() if row.stat_profile == "ranger_base"}
    assert of_ranger and of_ranger != set(bodies)
    before = {archetype_id: attack_of(body, MAGIC) for archetype_id, body in bodies.items()}
    _ask(monkeypatch, _catalog(_content_with(tmp_path, "entities/stat_profiles.yaml", lambda records: _row(records, "ranger_base").update(own_magic=13.0))))
    assert {archetype_id: attack_of(body, MAGIC) for archetype_id, body in bodies.items()} == {a: 15.5 if a in of_ranger else before[a] for a in bodies}


def test_a_body_without_an_archetype_starts_from_the_settings_number(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No archetype, or an unknown one: the numbers of a blow."""
    plain =V2EntityBuilder(1).kind("human").build()
    unknown = dataclasses.replace(plain, identity=dataclasses.replace(plain.identity, properties={"archetype_id": "no_such_archetype"}))
    _ask(monkeypatch, _catalog(_content_with(tmp_path, "combat/blow_settings.yaml", lambda records: records[0].update(first_magic_attack=13.0))))
    assert (attack_of(plain, MAGIC), attack_of(unknown, MAGIC)) == (15.5, 15.5)


@pytest.mark.parametrize("edit", [lambda row: row.pop("own_magic"), lambda row: row.update(own_magic=-1.0)], ids=["missing", "negative"])
def test_a_stat_profile_without_a_usable_own_magic_stops_the_load(tmp_path: Path, edit: Callable[[dict], None]) -> None:
    """The refusal names the file and the row."""
    root = _content_with(tmp_path, "entities/stat_profiles.yaml", lambda records: edit(_row(records, "ranger_base")))
    with pytest.raises(OwnMagicError, match=r"stat_profiles\.yaml: row 'ranger_base'"):
        CatalogRepository(str(root)).load_all()
