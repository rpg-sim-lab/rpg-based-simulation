# src/engine/closing_step.py
"""Two rules for a body that is closing on another body, so that two that want to meet do meet (COMB-012).

Both are judged on the movement phase's working state, carry nothing over to the next tick and read no role or kind."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, AbstractSet, Any, Mapping, Optional, Tuple

from src.core.movement_modes import MovementMode
from src.engine.legality import LegalityServiceV2

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.core.updates import EntityUpdate

# The wait count from which the congestion ladder runs unchanged: its reroute rung starts here, so no body stands longer because of these rules.
REROUTE_WAIT_COUNT = 2


@dataclass(frozen=True, slots=True)
class Quarry:
    """The body a closing move is after: the tile it stands on now in this tick, and whether it has moved there this tick."""
    at: Tuple[int, int]
    moved: bool


def quarry_of(entity: "EntityState", mode: MovementMode,
              entities: Mapping[int, "EntityState"], updates: Mapping[int, "EntityUpdate"], dead: AbstractSet[int] = frozenset()) -> Optional[Quarry]:
    """The quarry of ``entity``'s move this tick, or None unless the move closes on a living body: pursuit, intercept or bracketing.
    A retreat, a flight and a kiting step are never closing moves; `dead` is the bodies this tick already left dead."""
    own = updates.get(entity.id)
    task = own.task if own is not None else None
    payload = task.payload_set if task is not None and task.payload_set is not None else entity.task.payload
    bracketing = mode == MovementMode.REPOSITION and payload.get("reason") == "BRACKETING"
    if not (bracketing or mode in (MovementMode.PURSUE, MovementMode.INTERCEPT)):
        return None
    target_id = payload.get("target_id")
    target = entities.get(target_id) if target_id is not None else None
    if target is None or not target.lifecycle.active or not target.combat.alive or target.id in dead:
        return None
    staged = updates.get(target.id)
    stood = (int(target.navigation.position[0]), int(target.navigation.position[1]))
    if staged is None or staged.new_position is None:
        return Quarry(stood, False)
    now = (int(staged.new_position[0]), int(staged.new_position[1]))
    return Quarry(now, now != stood)


def came_into_reach(entity: "EntityState", quarry: Optional[Quarry], context: Any) -> bool:
    """True when the quarry has already moved this tick and now stands within attack reach: the walk has arrived, so the body does not step."""
    if quarry is None or not quarry.moved:
        return False
    dist = LegalityServiceV2.get_manhattan_dist(entity.navigation.position, quarry.at)
    return LegalityServiceV2.in_attack_reach(dist, LegalityServiceV2.effective_attack_range(entity, context))


def waits_for_claim(entity: "EntityState", step: Tuple[float, float], quarry: Optional[Quarry], context: Any) -> bool:
    """True when a closing body's refused step should be waited out, with no sidestep and no yield: another mover claimed the tile this tick, and that
    tile is orthogonally beside the quarry, so it touches both bodies. Only below the ladder's reroute wait count."""
    if quarry is None or entity.navigation.wait_count >= REROUTE_WAIT_COUNT:
        return False
    tile = (int(step[0]), int(step[1]))
    claims = getattr(context, "transient_claims", None) or ()
    return tile in claims and LegalityServiceV2.get_manhattan_dist(tile, quarry.at) == 1
