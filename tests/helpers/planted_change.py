"""A real difference of state, planted on purpose: the control that a two-run hash comparison can still go red."""
from __future__ import annotations

from dataclasses import replace

from src.core.state import AuthoritativeState


def with_one_hp_more(state: AuthoritativeState) -> AuthoritativeState:
    """``state`` with one hp added to the lowest-id entity; ``state`` itself is not changed."""
    eid = min(state.entities)
    entity = state.entities[eid]
    bumped = replace(entity, combat=replace(entity.combat, hp=entity.combat.hp + 1))
    return replace(state, entities={**state.entities, eid: bumped})
