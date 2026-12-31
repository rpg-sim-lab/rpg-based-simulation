# Compliance IDs: TOWN-113, TOWN-116, TOWN-117, TOWN-118
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.core.updates import EntityUpdate, InteractionUpdate
from src.engine.pipeline_phases.body_actions import actions_trigger_phase, requested_node
from src.engine.tile_offer import first_takeable, held_on_tile

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate


def gathering_triggers_phase(phase_name: str, state: AuthoritativeState, update: StateUpdate) -> bool:
    """A running action, a request for one, or a half-done pick-up must be seen on a tick that marks nobody dirty."""
    if phase_name == "interaction_routing":
        return actions_trigger_phase(state, update) or any(e.interaction.target_node_id is not None for e in state.entities.values())
    return phase_name == "interaction_enforcement" and any(u.interaction is not None for u in update.entity_updates.values())


def _take_update(e_id: int, ent_upd: Optional[EntityUpdate], target_id: int) -> Optional[EntityUpdate]:
    """The walk target's point on an item or a corpse; None when the body's channel is being reset."""
    ent_upd = ent_upd or EntityUpdate(entity_id=e_id)
    current = ent_upd.interaction or InteractionUpdate()
    if current.reset:
        return None
    p_delta = current.progress_delta if current.progress_delta > 0 else 1
    return replace(ent_upd, interaction=replace(current, target_node_id=target_id, progress_delta=p_delta))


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
            if entity.action is not None or requested_node(state, entity, ent_upd) is not None:
                continue  # it works its node; nothing else on the tile is started
            target_pos = entity.navigation.target
            if ent_upd and ent_upd.navigation and ent_upd.navigation.target_set:
                target_pos = ent_upd.navigation.target_set

            if target_pos:
                # Use optimized spatial lookups
                # Logic ID: PERF-007 (Spatial Query Service)
                final_target_id = InteractionPhase._target_at(state, entity, target_pos)

                # A node is gathered only by an action; an item or corpse is still taken by the walk target.
                if final_target_id is not None and final_target_id not in state.resource_nodes:
                    taken = _take_update(e_id, ent_upd, final_target_id)
                    if taken is not None:
                        refined_entity_updates[e_id] = taken

        return replace(update, entity_updates=refined_entity_updates)
