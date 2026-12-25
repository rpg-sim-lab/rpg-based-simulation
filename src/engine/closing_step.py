# src/engine/closing_step.py
"""Two rules for a body that is closing on another body, so that two that want to meet do meet (COMB-012).

Both are judged on the movement phase's working state, carry nothing over to the next tick and read no role or kind. The movement phase settles two moves of
one tick: as the engine it reads the quarry's held move too, to tell a quarry that came to meet the hunter from one that only passes by. The body learns nothing from it."""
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
    """The body a closing move is after: the tile it stands on now in this tick, whether it has moved there this tick, and whether its own held move closes
    on the body that is after it. ``body_id`` is the quarry itself: the sidestep sort does not count it among the hostiles to keep away from."""
    at: Tuple[int, int]
    moved: bool
    closing_on_me: bool = False
    body_id: Optional[int] = None


def _closes_on(body: "EntityState", mode: MovementMode, own: Optional["EntityUpdate"]) -> Optional[int]:
    """The id a move of ``body`` in ``mode`` closes on: pursuit, intercept or bracketing. A retreat, a flight and a kiting step close on nobody."""
    task = own.task if own is not None else None
    payload = task.payload_set if task is not None and task.payload_set is not None else body.task.payload
    bracketing = mode == MovementMode.REPOSITION and payload.get("reason") == "BRACKETING"
    if not (bracketing or mode in (MovementMode.PURSUE, MovementMode.INTERCEPT)):
        return None
    return payload.get("target_id")


def _holds_a_move_closing_on(body: "EntityState", other_id: int, own: Optional["EntityUpdate"]) -> bool:
    """True when the move ``body`` holds this tick closes on ``other_id``. An action task that names the other body is no move."""
    task = own.task if own is not None else None
    kind = task.work_kind_set if task is not None and task.work_kind_set is not None else body.task.work_kind
    nav = own.navigation if own is not None else None
    mode = nav.movement_mode_set if nav is not None and nav.movement_mode_set is not None else body.navigation.movement_mode
    return kind == "ENTITY_MOVE" and _closes_on(body, mode, own) == other_id


def quarry_of(entity: "EntityState", mode: MovementMode,
              entities: Mapping[int, "EntityState"], updates: Mapping[int, "EntityUpdate"], dead: AbstractSet[int] = frozenset()) -> Optional[Quarry]:
    """The quarry of ``entity``'s move this tick, or None unless the move closes on a living body; `dead` is the bodies this tick already left dead."""
    target_id = _closes_on(entity, mode, updates.get(entity.id))
    target = entities.get(target_id) if target_id is not None else None
    if target is None or not target.lifecycle.active or not target.combat.alive or target.id in dead:
        return None
    staged = updates.get(target.id)
    closing_on_me = _holds_a_move_closing_on(target, entity.id, staged)
    stood = (int(target.navigation.position[0]), int(target.navigation.position[1]))
    if staged is None or staged.new_position is None:
        return Quarry(stood, False, closing_on_me, target.id)
    now = (int(staged.new_position[0]), int(staged.new_position[1]))
    return Quarry(now, now != stood, closing_on_me, target.id)


def came_into_reach(entity: "EntityState", quarry: Optional[Quarry], context: Any) -> bool:
    """True when the quarry, itself closing on this body, has already moved this tick and now stands within attack reach: the walk has arrived, so the
    body does not step. A quarry that only passes by is stepped after."""
    if quarry is None or not (quarry.moved and quarry.closing_on_me):
        return False
    dist = LegalityServiceV2.get_manhattan_dist(entity.navigation.position, quarry.at)
    return LegalityServiceV2.in_attack_reach(dist, LegalityServiceV2.effective_attack_range(entity, context))


def waits_for_claim(entity: "EntityState", step: Tuple[float, float], quarry: Optional[Quarry], context: Any) -> bool:
    """True when a closing body's refused step should be waited out, with no sidestep and no yield. Either the step is the tile the quarry stands on now,
    so the body is beside its quarry already; or another mover claimed the tile this tick, and that tile is orthogonally beside the quarry, so it touches
    both bodies. Only below the ladder's reroute wait count."""
    if quarry is None or entity.navigation.wait_count >= REROUTE_WAIT_COUNT:
        return False
    tile = (int(step[0]), int(step[1]))
    if tile == quarry.at:
        return True
    claims = getattr(context, "transient_claims", None) or ()
    return tile in claims and LegalityServiceV2.get_manhattan_dist(tile, quarry.at) == 1
