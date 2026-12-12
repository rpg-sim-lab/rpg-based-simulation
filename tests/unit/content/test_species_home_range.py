"""Item 6 stage R1, slice 0 (owner #715 7280814649, "Home ranges first"): `species.home_range` content and a home position at placement, with NO reader and
`leash_radius` left at 0, so nothing about a body's decisions moves.

Pinned here: the vocabulary and the load check, the declared table by relations (people keep none, a pack or camp kind medium, a grazer large, a spider
small), the catalog fingerprint moving with the value, each build path (compiled body, archetype-native spawn, a newborn: none, the generator's three spawns
are not touched), and that every reader of `home_position` is silent while the leash is 0 (home set versus None).
"""
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from src.content.home_range import keeps_a_home
from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.content.schema import HOME_RANGE_BANDS, SpeciesDefinition
from src.content.validator import kind_property_gap_issues
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.engine.rpg_depth import LeashService
from src.engine.tactical_hold import leash_return_update
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract


@pytest.fixture(scope="module")
def repo() -> CatalogRepository:
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def test_every_species_declares_a_home_range_from_the_vocabulary(repo):
    assert kind_property_gap_issues(repo) == []
    assert HOME_RANGE_BANDS == ("none", "small", "medium", "large")
    assert all(s.home_range in HOME_RANGE_BANDS for s in repo.species.values())


def test_the_declared_table_by_relations(repo):
    ranges = {sid: s.home_range for sid, s in repo.species.items()}
    assert ranges["human"] == ranges["elf"] == ranges["dwarf"] == "none"  # people: a post or a leash is a duty, not a range
    assert ranges["wolf"] == ranges["goblin"] == ranges["orc"] == "medium"  # pack and camp kinds
    assert ranges["small_plant_eater"] == "large"  # a grazer
    assert ranges["spider"] == "small"
    assert ranges["troll"] == "medium" and ranges["slime"] == ranges["spirit"] == "small"  # a territorial, hungry or place-guarding kind keeps ground
    assert ranges["lizardfolk"] == ranges["undead"] == "none"  # settlement or purpose-bound kinds
    assert ranges["dragonkin"] == "small"  # guards a place (owner item 7 D, #1045 7332882672)


def test_every_species_with_a_territorial_drive_keeps_a_home(repo):
    """The designer's generic row (ruling 32162754): a kind whose drive is `territorial_predator` has a home_range other than none."""
    drives = {sid: s.drive_profile for sid, s in repo.species.items()}
    territorial = [sid for sid, d in drives.items() if d == "territorial_predator"]
    assert territorial, "non-vacuity: the catalog has territorial kinds"
    assert all(repo.species[sid].home_range != "none" for sid in territorial), territorial


def test_a_value_outside_the_vocabulary_is_refused_at_load(repo):
    base = repo.species["wolf"].model_dump()
    for bad in ("huge", "NONE", ""):
        with pytest.raises(ValidationError):
            SpeciesDefinition(**{**base, "home_range": bad})
    assert SpeciesDefinition(**{**base, "home_range": "none"}).home_range == "none"


def test_a_missing_home_range_is_a_gap_not_a_default(repo):
    original = repo.species["wolf"]
    repo.species["wolf"] = original.model_copy(update={"home_range": None})
    try:
        assert [i.target_id for i in kind_property_gap_issues(repo)] == ["wolf"]
    finally:
        repo.species["wolf"] = original


def test_the_catalog_fingerprint_moves_with_the_value(tmp_path):
    copy = tmp_path / "content"
    shutil.copytree("data/content", copy)
    first = CatalogRepository(str(copy))
    first.load_all()
    species_file = Path(copy) / "living" / "species.yaml"
    rows = yaml.safe_load(species_file.read_text())
    rows = rows["species"] if isinstance(rows, dict) else rows
    wolf = next(r for r in rows if r["id"] == "wolf")
    wolf["home_range"] = "large" if wolf["home_range"] != "large" else "small"
    species_file.write_text(yaml.safe_dump({"species": rows} if isinstance(yaml.safe_load(species_file.read_text()), dict) else rows))
    second = CatalogRepository(str(copy))
    second.load_all()
    assert first.fingerprint != second.fingerprint


def test_keeps_a_home_reads_the_declared_band():
    assert keeps_a_home("wolf") and keeps_a_home("goblin") and keeps_a_home("spider") and keeps_a_home("small_plant_eater")
    assert not keeps_a_home("human") and not keeps_a_home("undead")
    assert not keeps_a_home("not_a_species") and not keeps_a_home(None)


# --- each build path -------------------------------------------------------------------------------------------------------------------------

def _contract(repo, archetype_id):
    return resolved_archetype_to_contract(EntityArchetypeResolver(repo).resolve(archetype_id))


def test_an_archetype_native_spawn_of_a_kind_that_keeps_a_home_keeps_its_placement_tile(repo):
    wolf = ArchetypeEntityFactory().build_entity(901, _contract(repo, "hungry_wolf"), EntitySpawnContext(position=(7.0, 9.0), current_tick=0), 42)
    assert wolf.navigation.home_position == (7.0, 9.0) and wolf.navigation.leash_radius == 0.0


def test_an_archetype_native_spawn_of_a_kind_that_keeps_none_has_no_home(repo):
    person = ArchetypeEntityFactory().build_entity(902, _contract(repo, "village_worker"), EntitySpawnContext(position=(7.0, 9.0), current_tick=0), 42)
    assert person.navigation.home_position is None and person.navigation.leash_radius == 0.0


def test_a_newborn_of_a_homed_kind_gets_its_mothers_home_and_leash(repo):
    # M1 item 4 S1 (designer ruling 5c5f5476 (2); owner #1045 7460797613): the held anchor copy is retired. This fixture's mother has home (1.0, 2.0) and leash 6.0 (real t0 mothers have 0).
    from tests.unit.entities.test_newborn_build import _newborn
    _, _, _, child = _newborn(repo, archetype_id="hungry_wolf")
    assert child.navigation.home_position == (1.0, 2.0) and child.navigation.leash_radius == 6.0


def test_a_compiled_world_gives_a_home_position_only_to_a_kind_that_keeps_one():
    from tests.helpers.scenario import compile_world
    state = compile_world("frontier_living_world", 42)
    homed = [e for e in state.entities.values() if e.navigation.home_position is not None]
    assert homed, "non-vacuity: at least one body of a kind with a home range"
    for e in state.entities.values():
        assert e.navigation.leash_radius == 0.0, f"entity {e.id}: no leash is written for a compiled body"
        assert (e.navigation.home_position is not None) == keeps_a_home(e.kind), f"entity {e.id} ({e.kind})"
    for e in homed:
        assert e.navigation.home_position == (float(e.navigation.position[0]), float(e.navigation.position[1])), f"entity {e.id}: home is the placement tile"


# --- silent-ness: every reader of home_position needs a leash --------------------------------------------------------------------------------

def _body(home):
    return (V2EntityBuilder(1).kind("wolf").location(30.0, 30.0).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=50, max_hp=50, atk=5, def_stat=1, readiness=100.0).navigation(home_position=home).build())


def test_every_reader_of_home_position_is_silent_while_the_leash_is_zero():
    far, none = _body((1.0, 1.0)), _body(None)
    for read in (LeashService.is_beyond_leash, LeashService.in_home_area, LeashService.should_give_up_chase):
        assert read(far) == read(none), read.__name__
    assert LeashService.way_in_range(far, (90.0, 90.0)) is True and LeashService.way_in_range(none, (90.0, 90.0)) is True
    assert leash_return_update(far, 100) is None and leash_return_update(none, 100) is None


def test_with_a_leash_the_same_readers_do_read_it_so_the_silence_is_the_zero_leash():
    leashed = replace(_body((1.0, 1.0)), navigation=replace(_body((1.0, 1.0)).navigation, leash_radius=5.0))
    assert LeashService.is_beyond_leash(leashed) is True  # the control: the mutant that ignores the leash would pass the silent test above for the wrong reason
