# Compliance IDs: TOWN-113, TOWN-116, TOWN-117, TOWN-118
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.engine.tile_offer import first_takeable, held_on_tile

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

class InteractionPhase:
    """
    Pipeline phase responsible for routing interaction intents based on entity position and targets.
    """
    @staticmethod
    def _target_at(state: AuthoritativeState, entity: EntityState, target_pos: tuple[float, float]) -> Optional[int]:
        """The id of the first thing at ``target_pos`` this body can take (`tile_offer`); None when there is none. A held target that is still there
        and can no longer be taken is returned all the same, so `InteractionSystem.enforce` resets the channel."""
        chosen = first_takeable(state, entity, target_pos)
        return chosen if chosen is not None else held_on_tile(state, entity, target_pos)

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
