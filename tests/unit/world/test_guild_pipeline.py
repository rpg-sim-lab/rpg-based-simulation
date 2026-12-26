import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.registries import ResourceRegistry
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    RegionState,
    ResourceNodeState,
)
from src.core.treasury import treasury_key
from src.engine.apply import ApplyPath
from src.town.guild import GUILD_LEAD_RESOURCE_KIND, GuildAction

# M1 S3: the guild tells of every vein that lies in a region, by region only, so the worlds here hold one region with the guild (the visitor) and the vein.
GUILD_REGION = {"guild_land": RegionState(id="guild_land", name="Guild Land", bounds=(0, 0, 60, 60))}

HALL = 100
TOWN_HALL = {HALL: BuildingState(id=HALL, kind="town_hall", position=(50, 51), hp=500, max_hp=500, functional=True)}
TREASURY = {treasury_key(Faction.TOWN_COUNCIL): 100.0}


@pytest.mark.v2_contract
def test_guild_visit_leads():
    # 1. Setup: World with iron node
    # TCK-20260912-KNOWLEDGE-INVESTIGATION-LAYER-INERT-NO-FACTS-NO-LEADS: real content id is
    # "iron_vein" (was "iron", matching the same bug this fixture predates).
    node = ResourceNodeState(id=1, kind="iron_vein", position=(50, 50), yields_item="iron_ore", remaining_charges=10, max_charges=10, required_ticks=10)
    entity = (V2EntityBuilder(99)
        .kind("hero")
        .location(0, 0)
        .strategic()
        .build())
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity}, resource_nodes={1: node}, regions=GUILD_REGION)
    
    # 2. Guild Visit
    upd = GuildAction.visit(entity, state)
    assert upd is not None
    assert 99 in upd.entity_updates
    strat_upd = upd.entity_updates[99].strategic
    assert len(strat_upd.leads_add_or_update) > 0
    assert strat_upd.leads_add_or_update[0].subject == "iron_ore"

    # M1 S3 (rpg-planner, 2026-12-16): a guild report names the area and never the vein's tile.
    lead = strat_upd.leads_add_or_update[0]
    assert (lead.certainty.name, lead.area_region_id, lead.detail) == ("VAGUE", "guild_land", "")

    # 3. Apply
    state = ApplyPath.apply_generation(state, upd)
    assert len(state.entities[99].strategic.leads) > 0


def test_guild_lead_resource_kind_exists_in_the_real_content_catalog():
    """TCK-20260913-GUILD-LEAD-RESOURCE-ID-HARDCODE-SHAPE: the exact check that would have caught
    the original "iron" vs. "iron_vein" mismatch before it shipped -- fails loudly if
    GUILD_LEAD_RESOURCE_KIND ever stops matching a real entry in the content catalog (a rename, a
    removed resource), instead of silently producing zero leads forever."""
    assert ResourceRegistry.contains(GUILD_LEAD_RESOURCE_KIND), (
        f"GuildAction.visit()'s own GUILD_LEAD_RESOURCE_KIND ({GUILD_LEAD_RESOURCE_KIND!r}) no "
        "longer matches any resource in the real content catalog (data/content/world/resources.yaml) "
        "-- lead-generation is now silently producing zero leads again. Update the constant in "
        "src/town/guild.py to match the real content id."
    )


def test_guild_lead_subject_derives_from_the_catalog_not_a_second_hardcode():
    """The second hardcode this ticket's own investigation found (`subject="iron_ore"` alongside
    `node.kind == "iron_vein"`) is now derived from ResourceRegistry, not an independent literal --
    proven by asserting it matches the real catalog's own yield_item for GUILD_LEAD_RESOURCE_KIND,
    not a value copied into the test."""
    node = ResourceNodeState(
        id=1, kind=GUILD_LEAD_RESOURCE_KIND, position=(10, 10),
        yields_item="irrelevant_to_this_test", remaining_charges=10, max_charges=10, required_ticks=10,
    )
    entity = V2EntityBuilder(50).kind("hero").location(0, 0).strategic().build()
    state = AuthoritativeState(tick=1, seed=42, entities={50: entity}, resource_nodes={1: node}, regions=GUILD_REGION)

    upd = GuildAction.visit(entity, state)

    assert upd is not None
    lead = upd.entity_updates[50].strategic.leads_add_or_update[0]
    assert lead.subject == ResourceRegistry.get(GUILD_LEAD_RESOURCE_KIND).yield_item


@pytest.mark.v2_contract
def test_guild_visit_quests():
    # 1. Setup
    entity = (V2EntityBuilder(99)
        .kind("human")
        .location(50, 50)
        .strategic()
        .build())
    town = RegionState(id="town", name="Town", bounds=(0, 0, 100, 100), owner_faction_id=Faction.TOWN_COUNCIL)
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity}, buildings=TOWN_HALL, regions={"town": town}, global_resources=TREASURY)
    
    # 2. Guild Visit
    upd = GuildAction.visit(entity, state, HALL)
    assert upd is not None
    strat_upd = upd.entity_updates[99].strategic
    assert len(strat_upd.projects_add_or_update) == 1
    assert strat_upd.projects_add_or_update[0].kind == "quest_pursuit"
    
    # 3. Apply
    state = ApplyPath.apply_generation(state, upd)
    assert len(state.entities[99].strategic.projects) == 1

@pytest.mark.v2_contract
def test_guild_visit_determinism():
    # 1. Setup: Same state, same entity
    # TCK-20260912-KNOWLEDGE-INVESTIGATION-LAYER-INERT-NO-FACTS-NO-LEADS: real content id is
    # "iron_vein" (was "iron", matching the same bug this fixture predates).
    node = ResourceNodeState(id=1, kind="iron_vein", position=(50, 50), yields_item="iron_ore", remaining_charges=10, max_charges=10, required_ticks=10)
    entity = (V2EntityBuilder(99)
        .kind("hero")
        .location(0, 0)
        .strategic()
        .build())
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity}, resource_nodes={1: node}, regions=GUILD_REGION)
    
    # 2. Multiple visits in same tick/seed should be identical
    upd1 = GuildAction.visit(entity, state)
    upd2 = GuildAction.visit(entity, state)
    
    lead1 = upd1.entity_updates[99].strategic.leads_add_or_update[0]
    lead2 = upd2.entity_updates[99].strategic.leads_add_or_update[0]

    assert lead1.id == lead2.id


@pytest.mark.v2_contract
def test_guild_visit_quest_reflects_region_pressure():
    # 1. Setup: entity located in a region with high trauma (above the 50.0
    # instability threshold, normalizes to 1.0), no resource nodes.
    region = RegionState(id="dark_forest", name="Dark Forest", bounds=(0, 0, 100, 100), trauma_score=60.0, owner_faction_id=Faction.TOWN_COUNCIL)
    entity = (V2EntityBuilder(99)
        .kind("human")
        .location(50, 50)
        .navigation(region_id="dark_forest")
        .strategic()
        .build())
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity}, buildings=TOWN_HALL, regions={"dark_forest": region}, global_resources=TREASURY)

    # 2. Guild Visit
    upd = GuildAction.visit(entity, state, HALL)
    assert upd is not None
    strat_upd = upd.entity_updates[99].strategic
    assert len(strat_upd.projects_add_or_update) == 1
    assert strat_upd.projects_add_or_update[0].kind == "quest_pursuit"
