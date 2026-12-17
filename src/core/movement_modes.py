from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.core.updates import EntityUpdate

class MovementMode(str, Enum):
    """
    Semantic intention for movement behavior.
    VERIFIED v2: movement_intent_modes
    """
    PURSUE = "PURSUE"         # Aggressive closing of distance
    RETREAT = "RETREAT"       # Priority movement away from threats
    HOLD = "HOLD"             # Staying in place, refusing to yield
    REPOSITION = "REPOSITION" # Tactical shifting (e.g. to cover or flank)
    INTERCEPT = "INTERCEPT"   # Moving to cut off a target's path
    GUARD = "GUARD"           # Staying near a target/location
    REGROUP = "REGROUP"       # Moving toward allies
    WANDER = "WANDER"         # Low-priority exploration


def holds_move(entity: "EntityState", ent_upd: Optional["EntityUpdate"] = None) -> bool:
    """True when ``entity`` holds an ``ENTITY_MOVE`` after this tick's pending update. A held move owns the direction: the strategic pass's town
    fallbacks stay quiet while one is held (the town walk is the default for a body nothing else is driving)."""
    task_upd = ent_upd.task if ent_upd is not None else None
    kind = task_upd.work_kind_set if task_upd is not None and task_upd.work_kind_set is not None else entity.task.work_kind
    return kind == "ENTITY_MOVE"
