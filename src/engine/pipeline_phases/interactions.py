# Compliance IDs: TOWN-113, TOWN-116, TOWN-117, TOWN-118
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.engine.carcass import lootable_corpse

if TYPE_CHECKING:
    from src.core.models.world_records import CorpseState, GroundItemState
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

class InteractionPhase:
    """
    Pipeline phase responsible for routing interaction intents based on entity position and targets.
    """
    @staticmethod
    def _target_at(state: AuthoritativeState, entity: EntityState, target_pos: tuple[float, float]) -> Optional[int]:
        """The id of the node, ground item or lootable corpse at ``target_pos``, in that order of preference; None when there is nothing for this body."""
        from src.engine.spatial_query import SpatialQueryService

        # Use optimized spatial lookups
        # Logic ID: PERF-007 (Spatial Query Service)
        target_node = SpatialQueryService.get_node_at(state, target_pos)
        target_ground: Optional[GroundItemState] = SpatialQueryService.get_ground_item_at(state, target_pos)
        target_corpse: Optional[CorpseState] = SpatialQueryService.get_corpse_at(state, target_pos)
        if target_node:
            return target_node.id
        if target_ground:
            return target_ground.id
        if not target_corpse:
            return None
        lootable = lootable_corpse(entity, state, target_corpse)
        return lootable.id if lootable else None

    @staticmethod
    def route_interaction_intent(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        from src.core.updates import InteractionUpdate, EntityUpdate
        refined_entity_updates = dict(update.entity_updates)
        
        # Optimization: Only process entities that moved or proposed navigation changes
        # Logic ID: PERF-006 (Dirty Entity Tracking)
        from src.core.dirty import get_relevant_entity_ids
        relevant_ids_raw = get_relevant_entity_ids(state, update, "interactions")
        relevant_ids = sorted(list(relevant_ids_raw))
        
        for e_id in relevant_ids:
            entity = state.entities.get(e_id)
            if not entity or not entity.lifecycle.active:
                continue
            
            ent_upd = refined_entity_updates.get(e_id)
            target_pos = entity.navigation.target
            if ent_upd and ent_upd.navigation and ent_upd.navigation.target_set:
                target_pos = ent_upd.navigation.target_set
            
            if target_pos:
                # Use optimized spatial lookups
                # Logic ID: PERF-007 (Spatial Query Service)
                final_target_id = InteractionPhase._target_at(state, entity, target_pos)
                
                if final_target_id is not None:
                    ent_upd = ent_upd or EntityUpdate(entity_id=e_id)
                    current_int = ent_upd.interaction or InteractionUpdate()
                    if not current_int.reset:
                        p_delta = current_int.progress_delta if current_int.progress_delta > 0 else 1
                        refined_entity_updates[e_id] = replace(ent_upd,
                            interaction=replace(current_int, target_node_id=final_target_id, progress_delta=p_delta)
                        )
        
        return replace(update, entity_updates=refined_entity_updates)
