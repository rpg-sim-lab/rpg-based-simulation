"""A newborn's home and leash (M1 item 4 S1, designer ruling 5c5f5476 (2); TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES).

A newborn of a kind that keeps a home takes its MOTHER's home position (the birth tile when she has none); a kind that keeps none gets none. The leash is inherited, or the kind's default from
data, never a fixed 0; no kind declares a default today, so the inherited value is the result."""
import pytest

from src.content.home_range import default_leash, keeps_a_home
from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.entities import archetype_factory
from src.entities.archetype_factory import ArchetypeEntityFactory, NewbornBirth, newborn_home
from src.entities.contract_builder import resolved_archetype_to_contract
from src.systems.lifecycle_systems.genetics import GeneticsSystem

HOMED, UNHOMED = "troll", "human"   # species.yaml: troll home_range medium, human none
BIRTH_TILE = (30.0, 40.0)
MOTHERS_HOME = (5.0, 6.0)


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _mother(kind, home=MOTHERS_HOME, leash=0.0):
    return V2EntityBuilder(1).kind(kind).location(31.0, 41.0).navigation(home_position=home, leash_radius=leash).build()


def test_the_two_kinds_are_what_the_tests_assume():
    assert keeps_a_home(HOMED) and not keeps_a_home(UNHOMED)


def test_a_homed_mother_gives_her_home_not_the_birth_tile():
    anchor, leash = newborn_home(_mother(HOMED), HOMED, BIRTH_TILE)
    assert anchor == MOTHERS_HOME and anchor != BIRTH_TILE
    assert leash == 0.0   # inherited: every mother's leash is 0 today (slice 0), so the home is inert


def test_an_unhomed_mother_of_a_homed_kind_gives_the_birth_tile():
    anchor, leash = newborn_home(_mother(HOMED, home=None), HOMED, BIRTH_TILE)
    assert anchor == BIRTH_TILE
    assert leash == 0.0   # no kind default exists, so the mother's own value


def test_a_kind_that_keeps_no_home_gets_none():
    assert newborn_home(_mother(UNHOMED), UNHOMED, BIRTH_TILE) == (None, None)


def test_the_leash_is_inherited_when_the_mother_has_a_home():
    anchor, leash = newborn_home(_mother(HOMED, leash=7.5), HOMED, BIRTH_TILE)
    assert (anchor, leash) == (MOTHERS_HOME, 7.5)


def test_the_leash_lookup_order_is_mother_then_kind_default_then_the_mothers_value(monkeypatch):
    assert default_leash(HOMED) is None   # no data declares one today
    monkeypatch.setattr(archetype_factory, "default_leash", lambda kind: 4.0)
    assert newborn_home(_mother(HOMED, leash=7.5), HOMED, BIRTH_TILE)[1] == 7.5               # a homed mother: her leash wins over the default
    assert newborn_home(_mother(HOMED, home=None, leash=7.5), HOMED, BIRTH_TILE)[1] == 4.0   # an unhomed mother: the kind's default
    monkeypatch.setattr(archetype_factory, "default_leash", lambda kind: None)
    assert newborn_home(_mother(HOMED, home=None, leash=7.5), HOMED, BIRTH_TILE)[1] == 7.5   # no default: the mother's value


def test_build_newborn_applies_the_rule(catalog):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve(catalog.species[HOMED].newborn_archetype))
    mother = V2EntityBuilder(1).kind(contract.species_id).location(31.0, 41.0).identity(role=EntityRole.CITIZEN, faction=Faction.MONSTER_HORDE).navigation(home_position=MOTHERS_HOME, leash_radius=0.0).build()
    mate = V2EntityBuilder(2).kind(contract.species_id).location(31.0, 41.0).identity(role=EntityRole.CITIZEN, faction=Faction.MONSTER_HORDE).build()
    birth = NewbornBirth(mother, mate, BIRTH_TILE, 120, 42, GeneticsSystem.generate_profile_from_seed(1), GeneticsSystem.generate_profile_from_seed(2), "r1")
    child = ArchetypeEntityFactory().build_newborn(900, contract, birth)
    assert child.navigation.home_position == MOTHERS_HOME   # the mother's home, with the birth set off it
    assert child.navigation.position == BIRTH_TILE
    assert child.navigation.leash_radius == 0.0
    assert child.navigation.home_fed_tick == 120   # own land: the home was given at the birth tick
