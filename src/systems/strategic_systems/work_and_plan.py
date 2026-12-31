"""What the strategic pass knows about a body at work (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; docs/mechanics/04_strategic_cognition.md)."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.updates import StateUpdate


def ended_this_tick(update: "StateUpdate") -> frozenset[int]:
    """The bodies whose action ends or is stopped by this tick's update: each weighs its plan now, so that its next choice is made under the plan of now."""
    return frozenset(e_id for e_id, upd in update.entity_updates.items() if upd.action is not None and upd.action.clear)
