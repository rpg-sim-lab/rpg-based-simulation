# Compliance IDs: PROG-001, PROG-002, PROG-003, PROG-004, PROG-007, PROG-008
# src/engine/evolution.py
# Phase 8 Implementation: Handles Entity Growth Milestones (LEG-RPG-143). A level-up never renames an entity kind (D79).
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, Optional
from src.content.requirements import body_facts
from src.content.settings_schema import APTITUDE_OF, ATTRIBUTE_NAMES
from src.content.skills import birth_offers, learnable, level_offers
from src.engine.level_up_choice import choose_level_up_growth
from src.core.species import species_of
from src.core.state import EntityState
from src.core.updates import AttributeUpdate, EntityUpdate, IdentityUpdate, CombatUpdate, RewardUpdate
from src.content.progression_settings import ProgressionSettings, progression_settings

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

def xp_multiplier(entity: EntityState, tick: int) -> float:
    """What this body's experience gained at ``tick`` is multiplied by."""
    return 1.5 if entity.biological.well_rested_until >= tick else 1.0


def _with_learned_skills(id_upd: IdentityUpdate, entity: EntityState, attr_upd: AttributeUpdate, level: int, settings: ProgressionSettings) -> IdentityUpdate:
    """``id_upd`` with the offered skills this body learns at ``level``: asked with its attributes after the level's points and the skills it held before."""
    after = replace(entity.attributes, **{name: getattr(entity.attributes, name) + getattr(attr_upd, f"{name}_delta") for name in ATTRIBUTE_NAMES})
    species_id = species_of(entity)
    facts = body_facts(species_id, entity.identity.traits, after, entity.identity.learned_skills)
    # the kind's and the archetype's own too: a body saved before either offered one, or born with the kind's only, learns it here
    offers = (*level_offers(level, settings), *birth_offers(species_id, entity.identity.properties.get("archetype_id")))
    new = [offer for offer in learnable(offers, facts) if offer.skill_id not in id_upd.learned_skills]
    return replace(id_upd, learned_skills=sorted(set(id_upd.learned_skills) | {offer.skill_id for offer in new}),
                   skill_sources=(*id_upd.skill_sources, *((offer.skill_id, offer.source) for offer in new)))


class EvolutionSystem:
    """
    Law: Entities grow upon reaching growth milestones (LEG-RPG-143): levels and stats rise,
    the kind stays what content declared (D79; no name-keyed rename).
    """

    @staticmethod
    def evaluate(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Check for evolution triggers (level cap or XP thresholds) and apply transformations.
        Consolidates all XP sources and applies multipliers (e.g. Well Rested).
        The curve and the level-up gains are data (data/content/progression/progression_settings.yaml), read once per call.
        """
        settings: Optional[ProgressionSettings] = None
        for e_id, ent_upd in update.entity_updates.items():
            entity = state.entities.get(e_id)
            if not entity or not entity.lifecycle.active:
                continue
            
            # 1. Consolidate XP Sources
            raw_delta = 0
            if ent_upd.identity:
                raw_delta += ent_upd.identity.evolution_points_delta
            if ent_upd.reward:
                raw_delta += ent_upd.reward.xp_gain
            
            if raw_delta == 0 and not ent_upd.identity:
                continue
                
            # 2. Apply Multipliers (Pillar 2: Biological impacts)
            total_proposed_delta = int(raw_delta * xp_multiplier(entity, state.tick))
            total_points = entity.identity.evolution_points + total_proposed_delta
            
            # 3. Evaluate Level Ups (PROG-001: Dynamic Thresholds)
            from src.progression.leveling import LevelingService
            if settings is None:
                settings = progression_settings()
            levels_gained = 0
            remaining_points = total_points
            current_eval_level = entity.identity.evolution_level
            
            while current_eval_level < 100:
                req = LevelingService.get_xp_required(current_eval_level, settings)
                if remaining_points >= req:
                    remaining_points -= req
                    levels_gained += 1
                    current_eval_level += 1
                else:
                    break
            
            # If capped, excess XP is lost? Or kept?
            # Law says cap is 100. Usually XP stays at 0 or maxed.
            if current_eval_level >= 100:
                remaining_points = min(remaining_points, 0) # Cap XP too if at level 100?
            
            # 4. Finalize Components
            id_upd = ent_upd.identity or IdentityUpdate()
            cb_upd = ent_upd.combat or CombatUpdate()
            from src.core.updates import EquipmentUpdate
            eq_upd = ent_upd.equipment or EquipmentUpdate()
            
            # Zero out Reward XP (consumed)
            new_reward = ent_upd.reward
            if ent_upd.reward and ent_upd.reward.xp_gain != 0:
                from src.core.updates import RewardUpdate
                new_reward = replace(ent_upd.reward, xp_gain=0)
            
            # Default state (no level up)
            new_level = current_eval_level
            new_slots = eq_upd.slot_updates

            # Level Up Logic
            if levels_gained > 0:
                # M1 step 4: the goblin-gear block that stood here matched the substring "goblin" in `kind` and then a tier digit ("1"/"2") in it. No writer
                # produces a digit (the step-4 inventory, Table 1), so it never assigned a slot; with `kind` now the species id it would have matched "goblin"
                # and still assigned nothing. It is removed (a goblin evolution tier is not authored in content, so there is nothing to read).
                growth = choose_level_up_growth(entity, settings, state.seed, levels_gained)
                attr_upd = ent_upd.attributes or AttributeUpdate()
                grown = replace(attr_upd, **{
                    f"{attribute}_delta": getattr(attr_upd, f"{attribute}_delta") + int(total * getattr(entity.aptitude, APTITUDE_OF[attribute]))
                    for attribute, total in growth.points
                })
                ent_upd = replace(ent_upd, attributes=grown)
                id_upd = replace(id_upd, level_growth=growth)

                id_upd = _with_learned_skills(id_upd, entity, grown, new_level, settings)  # any body that meets a skill's requirements

            update.entity_updates[e_id] = replace(
                ent_upd,
                identity=replace(id_upd, 
                    evolution_level_set=new_level,
                    evolution_points_delta=remaining_points - entity.identity.evolution_points
                ),
                reward=new_reward,
                equipment=replace(eq_upd, slot_updates=new_slots) if new_slots != eq_upd.slot_updates else ent_upd.equipment,
                combat=cb_upd,
                property_updates={
                    **ent_upd.property_updates,
                    "evolved_this_tick": levels_gained > 0, 
                    "levels_gained": levels_gained
                }
            )
        
        return update
