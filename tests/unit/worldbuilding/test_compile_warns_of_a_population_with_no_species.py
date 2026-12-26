"""A population content declares no species for is said once at compile, however many bodies it has."""
from __future__ import annotations

import logging

from src.worldassembly.context import CompileContext
from src.worldassembly.models import ResolvedEntityProfile
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.schema import WorldSpec

LOGGER = "src.worldbuilding.founder_content"


def _spec() -> WorldSpec:
    population = {"count": 3, "faction": "villagers", "spawn_region": "wilds"}
    return WorldSpec.model_validate({
        "schema_version": "worldspec.v1", "world_id": "species_warning_probe", "name": "Species Warning Probe",
        "topology": {"width": 50, "height": 50, "coordinate_system": "grid"},
        "regions": [{"id": "wilds", "type": "wilderness", "bounds": [0, 0, 40, 40], "terrain": "forest"}],
        "factions": [{"id": "villagers", "type": "civilian"}],
        "entities": [{"id": "undeclared", "role": "citizen", **population}, {"id": "humans", "role": "citizen", **population}],
        "resources": [], "buildings": [],
    })


def test_one_warning_for_the_undeclared_population_and_none_for_the_human_one(caplog):
    context = CompileContext()
    context.register_entity("humans", ResolvedEntityProfile(hp=30, max_hp=30, atk=5, def_stat=2, speed=1.0, attack_range=1, readiness=100.0, legacy_role=1, legacy_faction=1, species_id="human", faction_id="villagers"))
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        state, _ = WorldCompiler.compile(_spec(), seed=1, context=context)
    messages = [r.getMessage() for r in caplog.records if r.name == LOGGER]
    assert messages == ["compile of population 'undeclared': content declares no species; its bodies keep kind 'citizen', never change life stage and never die of age"]
    by_kind = {e.kind: e.lifecycle.max_age_ticks for e in state.entities.values()}
    assert by_kind["citizen"] is None and by_kind["human"] is not None
