"""The apply path's writer of the action record (``EntityState.action``), and what a restored checkpoint does with a name the data no longer has."""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from src.content.actions import action_row, known_action
from src.content.blow_settings import blow_settings, full_readiness
from src.core.action_record import ActionRecord, ActionUpdate
from src.core.state import EntityState

logger = logging.getLogger(__name__)


def apply_action_update(entity: EntityState, update: Optional[ActionUpdate], changes: Dict[str, Any]) -> None:
    """The one writer of the record, called by the apply step: stages the record ``update`` leaves into ``changes``."""
    if update is None:
        return
    stored = changes.get("action", entity.action)
    record = update.applied_to(stored)
    if record != stored:
        changes["action"] = record


def bar_waits(record: Optional[ActionRecord]) -> bool:
    """True when the running action keeps the readiness bar standing."""
    return record is not None and action_row(record.action).bar == "waits"


def costs_stamina(record: Optional[ActionRecord]) -> bool:
    """True when the running action is paid in stamina."""
    return record is not None and action_row(record.action).stamina_per_tick > 0


def stamina_comes_back(record: Optional[ActionRecord], readiness: float, asleep: bool) -> bool:
    """Does stamina return to this body now; ``readiness`` is its bar after what this tick takes from it. Not while a priced action runs, and not while the bar, filling,
    is short of full: the whole time between two blows. An unpriced running action that is no strike is no such time, whatever the bar does, and neither is sleep
    (which takes the bar)."""
    if costs_stamina(record):
        return False
    at_an_act = record is not None and action_row(record.action).sort != "strike"
    return asleep or at_an_act or readiness >= full_readiness() or blow_settings().stamina_between_blows == "returns"


def idle_unknown_actions(state: Any, catalog: Optional[Any] = None) -> None:
    """A restored body whose action the data no longer has is idle, with a note. Records are frozen, so the slot is set the way the restore's own field fill sets it."""
    for entity_id in sorted(state.entities):
        entity = state.entities[entity_id]
        if entity.action is None or known_action(entity.action.action, catalog) is not None:
            continue
        logger.warning("restored entity %s: action %r is not in the data any more; the body is idle", entity_id, entity.action.action)
        object.__setattr__(entity, "action", None)
