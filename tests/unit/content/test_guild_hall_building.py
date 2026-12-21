"""The guild hall catalog entry and the guild_affinity an occupation declares (item 8 stage 8b and JOIN; ORG-05; owner Q1 = A)."""
from __future__ import annotations

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_affinity import guild_affinity_of
from src.content.schema import RoleDefinition
from src.content.validator import CatalogValidator
from src.worldassembly.building_profile import building_profile, building_spawn_region


def test_guild_hall_catalog_entry_resolves():
    hall = warmed_catalog().get_building("guild_hall")
    assert hall is not None and hall.hosts_guild and hall.maintenance_shifts == 0, "coin-neutral: no upkeep"
    assert not hall.starting_stock and not hall.starting_gold and hall.service_profile_id is None


def test_only_the_hall_hosts_a_guild():
    assert [bid for bid, b in warmed_catalog().buildings.items() if b.hosts_guild] == ["guild_hall"]


def test_the_adventurer_family_declares_the_hall_and_nobody_else_does():
    declared = {rid for rid, r in warmed_catalog().roles.items() if r.guild_affinity}
    assert declared == {"hero", "mage", "hunter", "shaman"}
    assert all(guild_affinity_of(rid) == "guild_hall" for rid in declared)
    assert guild_affinity_of("citizen") is None and guild_affinity_of(None) is None and guild_affinity_of("no_such_role") is None


def test_the_catalog_validator_rejects_an_affinity_that_is_not_a_guild_hall():
    repo = warmed_catalog()
    bad = RoleDefinition(id="zealot", display_name="Zealot", role_family="adventurer", legacy_engine_role="HERO", guild_affinity="town_hall")
    repo.roles["zealot"] = bad
    try:
        issues = []
        CatalogValidator(repo)._validate_role_relations(issues)
    finally:
        del repo.roles["zealot"]
    assert [(i.rule_id, i.target_id) for i in issues if i.target_id == "zealot"] == [("CAT-REL-020", "zealot")]


def test_resolver_fallback_keeps_the_default_region_when_there_is_one():
    class Recipe:
        def __init__(self, spawn_region):
            self.spawn_region = spawn_region

    class Spec:
        population_recipes = [Recipe(None), Recipe("town")]

    assert building_spawn_region("own_region", Spec, "mod_") == "own_region", "a module with a region of its own is placed there, as before"
    assert building_spawn_region("", Spec, "mod_") == "mod_town", "only a module with none falls back to where its first population spawns"
    assert building_spawn_region("", type("Empty", (), {"population_recipes": []}), "mod_") == ""


def test_building_profile_defaults_for_a_type_the_catalog_lacks_match_the_engine_defaults():
    profile = building_profile(None, {"hp": 500, "max_hp": 500})
    assert (profile.hp, profile.max_hp, profile.maintenance_shifts, profile.hosts_guild, profile.beds) == (500, 500, 1, False, 0)
