"""Whether the resource_transactions phase must run for a rise check (engine side of the risen origin)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.engine.cadence import SystemCadence, should_run

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState


def rise_triggers_phase(phase_name: str, state: AuthoritativeState, cadence: Optional[SystemCadence]) -> bool:
    """The resource_transactions phase also runs on a rise check when the world holds a corpse: the rise sub-step lives at its end and a clean dirty set must not skip it."""
    return phase_name == "resource_transactions" and bool(state.corpses) and should_run(state.tick, None, (cadence or SystemCadence()).rises)
