# Compliance IDs: TOWN-113, TOWN-116, TOWN-117, TOWN-118
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.core.arrival import has_arrived
from src.core.updates import EntityUpdate, InteractionUpdate
from src.engine.pipeline_phases.actor_validity import acts_refused
from src.engine.tile_offer import first_takeable, held_on_tile

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate


def held_node_of(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Optional[int]:
    """The node whose gathering this body holds after this tick's update: a stored or staged INTERACT task on it; else None."""
    work_kind, payload = entity.task.work_kind, entity.task.payload
    task = ent_upd.task if ent_upd is not None else None
    if task is not None:
        work_kind = task.work_kind_set if task.work_kind_set is not None else work_kind
        payload = task.payload_set if task.payload_set is not None else payload
    if work_kind != "ENTITY_ACT" or payload.get("action") != "INTERACT":
        return None
    target = payload.get("target_id")
    return target if target in state.resource_nodes else None


def _gathers(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], node_id: int) -> bool:
    """Whether the held work gives its point this tick: started by the act, the body has not moved, stands within reach, may act,
    and the node has a charge. Bag, hit and target-change rules are `InteractionSystem.enforce`'s."""
    staged = ent_upd.interaction if ent_upd is not None else None
    if staged is not None and staged.reset:
        return False
    started = entity.interaction.target_node_id == node_id or (staged is not None and staged.target_node_id == node_id)
    if not started or acts_refused(entity) or (ent_upd is not None and ent_upd.moved_this_tick):
        return False
    node = state.resource_nodes[node_id]
    position = ent_upd.new_position if ent_upd is not None and ent_upd.new_position is not None else entity.navigation.position
    return node.remaining_charges > 0 and has_arrived(position, node.position)


def gathering_triggers_phase(phase_name: str, state: AuthoritativeState, update: StateUpdate) -> bool:
    """A held or half-done gather must be seen on a tick that marks nobody dirty."""
    if phase_name == "interaction_routing":
        return any(e.interaction.target_node_id is not None or e.task.payload.get("action") == "INTERACT" for e in state.entities.values())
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
    def advance_held_gathering(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """The one path that advances a gather: +1 a tick for every body that holds started work on a node, whatever else touched it.
        A body with started node work that does not qualify is reset. Untouched bodies get no update."""
        refined = dict(update.entity_updates)
        for e_id in sorted(state.entities):
            entity = state.entities[e_id]
            if not entity.lifecycle.active:
                continue
            ent_upd = refined.get(e_id)
            stored = entity.interaction
            node_id = held_node_of(state, entity, ent_upd)
            if node_id is not None and _gathers(state, entity, ent_upd, node_id):
                staged = (ent_upd.interaction if ent_upd is not None else None) or InteractionUpdate()
                refined[e_id] = replace(ent_upd or EntityUpdate(entity_id=e_id),
                                        interaction=replace(staged, target_node_id=node_id, progress_delta=1))
            elif stored.kind != "work" and stored.target_node_id in state.resource_nodes:
                refined[e_id] = replace(ent_upd or EntityUpdate(entity_id=e_id), interaction=InteractionUpdate(reset=True))
        return replace(update, entity_updates=refined)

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
            if held_node_of(state, entity, ent_upd) is not None:
                continue  # it works its node; nothing else on the tile is started
            target_pos = entity.navigation.target
            if ent_upd and ent_upd.navigation and ent_upd.navigation.target_set:
                target_pos = ent_upd.navigation.target_set
            
            if target_pos:
                # Use optimized spatial lookups
                # Logic ID: PERF-007 (Spatial Query Service)
                final_target_id = InteractionPhase._target_at(state, entity, target_pos)
                
                # A node is gathered only by held work; an item or corpse is still taken by the walk target.
                if final_target_id is not None and final_target_id not in state.resource_nodes:
                    taken = _take_update(e_id, ent_upd, final_target_id)
                    if taken is not None:
                        refined_entity_updates[e_id] = taken
        
        return replace(update, entity_updates=refined_entity_updates)
