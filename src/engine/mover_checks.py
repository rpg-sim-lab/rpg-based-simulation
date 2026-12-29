"""Whether a body itself may take a step now, whatever tile it steps to. Read-only."""
from __future__ import annotations

from typing import Tuple

from src.core.enums import ReasonCode
from src.core.state import EntityState


def verify_mover(entity: EntityState) -> Tuple[bool, ReasonCode]:
    """Not frozen or stunned. The readiness bar is for blows and skills: a step is timed by the walking clock alone."""
    if any(s.kind in ("frozen", "stunned") for s in entity.combat.status_effects):
        return False, ReasonCode.ATTACKER_STATUS_BLOCKED
    return True, ReasonCode.LEGAL
