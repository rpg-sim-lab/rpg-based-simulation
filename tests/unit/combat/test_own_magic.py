"""A body's own magic: what its magic attack starts from before its attributes, by the stat profile of its archetype (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK).

The expected number of the first test was written down from the code before the stat profiles carried the value: 8 plus half of intelligence 5."""
from __future__ import annotations

from pathlib import Path

from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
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


def test_the_magic_attack_of_every_archetype_is_what_it_was() -> None:
    catalog = _catalog(REAL)
    got = {archetype_id: attack_of(_body(catalog, archetype_id), MAGIC) for archetype_id in catalog.entity_archetypes}
    assert got == dict.fromkeys(catalog.entity_archetypes, 10.5)
