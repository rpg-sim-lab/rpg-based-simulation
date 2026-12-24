from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional

from src.engine.corpse_goods import leave_decayed_goods
from src.engine.economy import ResourceTransactionSystem
from src.engine.risen import RisenService

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate
    from src.engine.cadence import SystemCadence


class ResourceTransactionPhase:
    """
    Resolves ResourceTransferIntent objects into inventory, identity, node,
    corpse, chest, or rejection updates.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate, cadence: Optional[SystemCadence] = None, *, generator_for_state: Callable[..., Any]) -> StateUpdate:
        """
        Resolve all resource transactions, then the two corpse sub-steps, which run on the outcome: a corpse a loot or meal took or shrank this tick neither
        leaves its goods by decay nor rises. Once a tick: a second call would leave the goods twice.
        """
        resolved = leave_decayed_goods(state, ResourceTransactionSystem.resolve_all(state, update))
        return RisenService.process_rises(state, resolved, cadence, generator_for_state=generator_for_state)
