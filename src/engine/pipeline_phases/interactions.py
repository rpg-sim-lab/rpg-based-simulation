# Compliance IDs: TOWN-113, TOWN-116, TOWN-117, TOWN-118
"""When the interaction phases run. What a body takes is taken by an action (`pipeline_phases.body_actions`)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.engine.pipeline_phases.body_actions import actions_trigger_phase

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate


def gathering_triggers_phase(phase_name: str, state: AuthoritativeState, update: StateUpdate) -> bool:
    """A running action, or a request for one, must be seen on a tick that marks nobody dirty."""
    if phase_name == "interaction_routing":
        return actions_trigger_phase(state, update)
    return phase_name == "interaction_enforcement" and any(u.interaction is not None for u in update.entity_updates.values())
