"""The ``person`` trait names the kinds of people (owner #1093 7859255892): a body that, by culture, may be protected from being eaten."""
from types import SimpleNamespace

import pytest

from src.ai.goals.kind_group import is_person
from src.content.repository import CatalogRepository

PEOPLE = {"human", "goblin", "orc", "elf", "dwarf", "lizardfolk"}


@pytest.fixture(scope="module")
def repo() -> CatalogRepository:
    """The loaded content catalogue."""
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def test_person_is_on_exactly_the_six_people_kinds(repo: CatalogRepository) -> None:
    """The trait is declared, and exactly the six people kinds carry it."""
    assert "person" in repo.traits
    assert {sid for sid, species in repo.species.items() if "person" in species.natural_traits} == PEOPLE


def test_is_person_and_the_person_trait_name_the_same_species(repo: CatalogRepository) -> None:
    """Tripwire: ``kind_group.is_person`` stays on the coin-and-trade trait (D43), so editing either trait alone fails here."""
    by_coin = {sid for sid in repo.species if is_person(SimpleNamespace(kind=sid))}
    by_trait = {sid for sid, species in repo.species.items() if "person" in species.natural_traits}
    assert by_coin == by_trait
