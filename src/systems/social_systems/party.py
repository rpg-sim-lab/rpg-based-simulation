from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState


class PartyCoordinationSystem:
    """Authoritative logic for group-based strategic synchronization."""

    @staticmethod
    def validate_shared_target(
        group_id: int,
        state: AuthoritativeState
    ) -> Optional[int]:
        """
        Ensures the shared party target is still alive and valid.
        Clears if target is dead, inactive, or out of range.
        """
        group = state.groups.get(group_id)
        if not group or group.shared_target_id is None:
            return None

        target = state.entities.get(group.shared_target_id)
        if not target or not target.combat.alive or not target.lifecycle.active:
            # Clear target logic
            return None

        # Optional: range check against group anchor
        dx = target.navigation.position[0] - group.anchor[0]
        dy = target.navigation.position[1] - group.anchor[1]
        if (dx*dx + dy*dy) > (group.cohesion_radius * 2.0)**2:
             return None

        return group.shared_target_id
