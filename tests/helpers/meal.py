"""The update of a whole meal, for tests that judge what a meal pays and gives: a meal is an action of the ``eat`` row, so its effects come at its last tick."""
from __future__ import annotations

from dataclasses import replace

from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases.body_actions import BodyActionPhase


def meal_update(entity: EntityState, state: AuthoritativeState, **payload) -> EntityUpdate:
    """``entity`` asks to eat what ``payload`` names: the update of the tick that refuses the meal, or else of its last tick."""
    asked = StateUpdate(entity_updates={entity.id: EntityUpdate(entity_id=entity.id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", **payload}))})
    begun = BodyActionPhase.run(state, asked).entity_updates[entity.id]
    if begun.action is None or begun.action.set_record is None:
        return begun
    record = begun.action.set_record
    then = replace(state, tick=record.until_tick, entities={**state.entities, entity.id: replace(entity, action=record)})
    return BodyActionPhase.run(then, StateUpdate()).entity_updates[entity.id]
