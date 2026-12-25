"""Body states in the engine: entered and left where health is committed, and paid for in step time (rows and rule: ``src.content.body_states``).

Movement names no state and no health: it asks ``step_cost``."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict

from src.content.body_states import MEASURES, body_state_rows, settled_effects
from src.core.state import EntityState


def _an_input_moved(entity: EntityState, changes: Dict[str, Any]) -> bool:
    """True when ``changes`` moves a field some measure reads: the cheap test that keeps a tick's readiness and stamina writes out of the rule."""
    for measure in MEASURES.values():
        new = changes.get(measure.component)
        if new is None:
            continue
        old = getattr(entity, measure.component)
        if any(getattr(new, name) != getattr(old, name) for name in measure.inputs):
            return True
    return False


def settle_body_states(entity: EntityState, changes: Dict[str, Any]) -> None:
    """Enter and leave the body's states for what ``changes`` is about to commit, writing ``changes["combat"]`` when the held states move."""
    if not _an_input_moved(entity, changes):
        return
    combat = changes.get("combat", entity.combat)
    before = tuple(combat.status_effects)
    after = settled_effects(combat.alive, before, lambda name: changes.get(name, getattr(entity, name)), body_state_rows())
    if after != before:
        changes["combat"] = replace(combat, status_effects=after)


def step_cost(entity: EntityState, tile_cost: float) -> float:
    """The time a step onto a tile of ``tile_cost`` takes this body. With a held state: the slowest held ``pace`` (not their product) times what a healthy body really needs, never
    under one tick. With none: ``tile_cost`` itself, the half tick a road saves up included."""
    effects = entity.combat.status_effects
    if not effects:
        return tile_cost
    held = {effect.kind for effect in effects}
    paces = [row.pace for row in body_state_rows() if row.id in held]
    if not paces:
        return tile_cost
    return max(tile_cost, 1.0) * max(paces)
