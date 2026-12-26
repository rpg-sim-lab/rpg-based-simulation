from __future__ import annotations

from typing import Optional
from src.core.state import AuthoritativeState, EntityState
from src.quests.generator import QuestGenerator, QuestPressureProfile
from src.town.quest_offer import dares, has_quest_to_offer, quest_budget
from src.core.registries import ResourceRegistry
from src.core.strategic import LeadState, LeadCertainty
from src.core.updates import StateUpdate, EntityUpdate, StrategicUpdate
from src.core.enums import Domain
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from src.platform.rng import DeterministicRNG

# TCK-20260913-GUILD-LEAD-RESOURCE-ID-HARDCODE-SHAPE: the single resource kind GuildAction.visit()
# generates rumor leads about. A named constant instead of an inline literal so a rename shows up
# as one clear diff site, and so tests/unit/town/test_guild_lead_resource_kind_matches_catalog.py
# can assert it still exists in the real content catalog -- the exact check that would have caught
# the original "iron" vs. "iron_vein" mismatch before it shipped. Deliberately NOT a full
# content-declared tag mechanism on ResourceDef: this ticket's own Out of Scope forecloses
# broadening lead-generation beyond this one resource kind, so building that taxonomy now would be
# infrastructure for a need that isn't there. If lead-generation is ever deliberately expanded to
# cover more kinds, ResourceDef already has a precedented `tags`-field shape on a sibling class in
# src/core/registries.py to extend from at that point.
GUILD_LEAD_RESOURCE_KIND = "iron_vein"


def _vein_region_leads(entity: EntityState, state: AuthoritativeState) -> list[LeadState]:
    """A VAGUE lead naming the region of each vein in the world that the subject holds no lead for.

    Limit: this reads the TRUE MAP. It is a stopgap exception (owner #1093 7791882043), at region granularity only, until guilds keep
    records of what their members observe (TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS). A vein outside every region is not told of: there is no region to name.
    """
    found: list[LeadState] = []
    for node in state.resource_nodes.values():
        if node.kind != GUILD_LEAD_RESOURCE_KIND or f"iron_lead_{node.id}" in entity.strategic.leads:
            continue
        region = SpatialQueryService.get_region_at(state, node.position)
        if region is None:
            continue
        # The subject is the yield item (the catalog's own), never a literal: TCK-20260913-GUILD-LEAD-RESOURCE-ID-HARDCODE-SHAPE.
        subject = ResourceRegistry.get(node.kind).yield_item if ResourceRegistry.contains(node.kind) else node.kind
        found.append(LeadState(id=f"iron_lead_{node.id}", kind="location", subject=subject, discovered_tick=state.tick,
                               certainty=LeadCertainty.VAGUE, source_entity_id=None,  # None = the guild
                               area_region_id=region.id))  # M1 S3: a guild report names the area, never the vein's tile
    return found


class GuildAction:
    """Action to visit the Guild for quests and world intelligence."""

    @staticmethod
    def has_anything_for(entity: EntityState, state: AuthoritativeState, building_id: int) -> bool:
        """True when a visit to this hall could give the body a quest or a vein lead it does not hold."""
        return has_quest_to_offer(state, entity, building_id) or bool(_vein_region_leads(entity, state))

    @staticmethod
    def visit(entity: EntityState, state: AuthoritativeState, building_id: Optional[int] = None) -> Optional[StateUpdate]:
        """
        Provide 1-2 new strategic leads: VAGUE, naming only a vein's region (M1 item 4 S3). No coordinate is written into a lead. Deterministic: uses world state and entity identity.
        """
        # 1. Gather potential intelligence: every vein, by region only (read off the true map until the guild keeps records).
        potential_leads = _vein_region_leads(entity, state)

        # 2. Select 1-2 leads (Deterministic choice based on seed + entity ID)
        rng = DeterministicRNG(state.seed)
        selected_leads = rng.sample(Domain.SOCIAL, state.tick, entity.id, potential_leads, min(2, len(potential_leads)))
        
        # 3. Create a quest if the entity has space
        new_projects = []
        budget = quest_budget(state, entity, building_id)  # None: no quest for this body here (no hall given: no holder to pay)
        if budget is not None:
            # Resolve region for pressure-driven quest selection.
            # Mirrors ResourceOpportunityProvider.get_opportunities() exactly:
            # src/world/providers/resources.py:40 (region fallback) and :60-66 (node->region match).
            region_id = getattr(entity.navigation, "region_id", None) or "hometown"
            region = state.regions.get(region_id) if getattr(state, "regions", None) else None

            trauma = min(1.0, region.trauma_score / 50.0) if region else 0.0
            hazard = region.hazard_level if region else 0.0

            # Scarcity ratio: average (1 - remaining_charges/max_charges) across resource nodes
            # whose ResourceRegistry definition tags them into this region -- same node/region
            # match as src/world/providers/resources.py:60-66, but aggregated into one scalar
            # instead of per-node Opportunity objects.
            # ResourceRegistry.get() raises KeyError on an unregistered kind (unlike a dict
            # .get()), so contains() is checked first -- nodes with an ad hoc/unregistered
            # `kind` (e.g. test fixtures) are skipped rather than crashing the visit.
            ratios = []
            for node in getattr(state, "resource_nodes", {}).values():
                if not ResourceRegistry.contains(node.kind):
                    continue
                res_def = ResourceRegistry.get(node.kind)
                if region_id in res_def.source_region_tags and node.max_charges > 0:
                    ratios.append(node.remaining_charges / node.max_charges)
            scarcity = (1.0 - (sum(ratios) / len(ratios))) if ratios else 0.0

            pressure_profile = QuestPressureProfile(trauma=trauma, hazard=hazard, scarcity=scarcity)

            # Generate 1 quest scaled to entity level
            quests = QuestGenerator.generate_quests(
                seed=state.tick + entity.id,
                level=entity.identity.evolution_level,
                tick=state.tick,
                building_id=building_id,
                count=1,
                pressure_profile=pressure_profile,
                origin_pos=entity.navigation.position,
                max_gold=budget,
                is_open=lambda tile: LegalityServiceV2.is_statically_open(tile, state),
                dares=lambda template: dares(entity, template),
            )
            new_projects.extend(quests)
            
        if not selected_leads and not new_projects:
            return None
            
        # 4. Emit StrategicUpdate
        return StateUpdate(
            entity_updates={
                entity.id: EntityUpdate(
                    entity_id=entity.id,
                    strategic=StrategicUpdate(
                        leads_add_or_update=selected_leads,
                        projects_add_or_update=new_projects
                    )
                )
            }
        )
