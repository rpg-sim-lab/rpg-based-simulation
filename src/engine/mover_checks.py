"""Whether a body itself may take a step now, whatever tile it steps to. Read-only."""
from __future__ import annotations

from typing import Tuple

from src.core.enums import ReasonCode
from src.core.state import EntityState


def verify_mover(entity: EntityState, move_speed_mult: float = 1.0) -> Tuple[bool, ReasonCode]:
    """Not frozen or stunned, and readiness enough for one step."""
    if any(s.kind in ("frozen", "stunned") for s in entity.combat.status_effects):
        return False, ReasonCode.ATTACKER_STATUS_BLOCKED
    if entity.combat.readiness < entity.combat.move_cost / max(0.1, move_speed_mult):
        return False, ReasonCode.ACTION_EXHAUSTION
    return True, ReasonCode.LEGAL
