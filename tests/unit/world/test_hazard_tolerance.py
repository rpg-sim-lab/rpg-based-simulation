"""How much a hazard takes from a body follows its species (Bible ch05, "Hazard Impacts"): the table, its check at load, and the two readers of the one rate."""
import pytest
from pydantic import ValidationError

from src.content.repository import CatalogRepository
from src.content.schema import HAZARD_KINDS, SpeciesDefinition
from src.content_semantics.land_hazard import hazard_rate, hazard_tolerance_of
from src.core.builder import V2EntityBuilder
from src.core.state import RegionState

# Worked out by hand from the design table: the share of the damage each kind takes; a hazard a kind does not name takes the whole damage.
TABLE = {
    "human": {"NATURAL_TERRAIN": 0.5},
    "dwarf": {"NATURAL_TERRAIN": 0.5},
    "elf": {"NATURAL_TERRAIN": 0.5, "ARCANE_CORRUPTION": 0.5},
    "wolf": {"NATURAL_TERRAIN": 0.0},
    "spider": {"NATURAL_TERRAIN": 0.0},
    "goblin": {"NATURAL_TERRAIN": 0.0},
    "orc": {"NATURAL_TERRAIN": 0.0},
    "lizardfolk": {"NATURAL_TERRAIN": 0.0},
    "small_plant_eater": {"NATURAL_TERRAIN": 0.0},
    "troll": {"NATURAL_TERRAIN": 0.0},
    "slime": {"NATURAL_TERRAIN": 0.0},
    "spirit": {"NATURAL_TERRAIN": 0.0, "ARCANE_CORRUPTION": 0.0},
    "dragonkin": {"NATURAL_TERRAIN": 0.0, "ARCANE_CORRUPTION": 0.0},
    "undead": {"UNDEAD_CORRUPTION": 0.0},
}


def _catalog() -> CatalogRepository:
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _body(kind: str, faction: str = "town_council"):
    return V2EntityBuilder(7).kind(kind).location(5.0, 5.0).identity(properties={"faction_id": faction}).combat(hp=120, max_hp=120).build()


def _land(kind: str, level: float = 1.0) -> RegionState:
    return RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=level, hazard_kind=kind)


def test_every_species_declares_the_table() -> None:
    assert {species_id: dict(species.hazard_tolerance) for species_id, species in _catalog().species.items()} == TABLE


@pytest.mark.parametrize("kind", sorted(TABLE))
def test_the_rate_is_the_whole_rate_times_the_species_share(kind: str) -> None:
    """120 health on level 1.0 land loses 0.1 a tick at a share of 1."""
    for hazard in HAZARD_KINDS:
        share = TABLE[kind].get(hazard, 1.0)
        assert hazard_tolerance_of(_body(kind), hazard) == share
        assert hazard_rate(_land(hazard), _body(kind)) == pytest.approx(0.1 * share)


def test_a_body_without_a_species_row_takes_the_whole_damage() -> None:
    assert hazard_tolerance_of(_body("world_boss"), "NATURAL_TERRAIN") == 1.0
    assert hazard_rate(_land("NATURAL_TERRAIN"), _body("world_boss")) == pytest.approx(0.1)


def test_the_faction_changes_nothing() -> None:
    for faction in ("town_council", "wild_beast_pack", "goblin_warband"):
        assert hazard_rate(_land("NATURAL_TERRAIN"), _body("human", faction)) == pytest.approx(0.05)
        assert hazard_rate(_land("NATURAL_TERRAIN"), _body("goblin", faction)) == 0.0


@pytest.mark.parametrize("table", [{"NATURAL_TERAIN": 0.5}, {"NATURAL_TERRAIN": 1.5}, {"NATURAL_TERRAIN": -0.1}])
def test_a_wrong_row_stops_the_load(table: dict) -> None:
    row = _catalog().species["human"].model_dump()
    row["hazard_tolerance"] = table

    with pytest.raises(ValidationError):
        SpeciesDefinition(**row)
