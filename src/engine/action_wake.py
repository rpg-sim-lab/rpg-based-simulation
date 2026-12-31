"""The one answer to "is this busy body woken now" (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), asked by the scheduler for every running action.

A body with a running action does not think at its usual turns. Which events wake it is one list in ``data/content/strategy/interruption_settings.yaml``
(``busy_wakes``); sleep and awake rest have no action record and keep their own rules. Read off the body and the state as they stand: nothing is stored."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.interruption_settings import interruption_settings
from src.core.busy import ENDED_ACTION_KEY
from src.core.danger_report_objective import has_new_report
from src.engine.danger_reports import report_wants_brain
from src.engine.interruption import busy_need_wakes, hit_wakes
from src.engine.need_wake import ADJACENCY_WAKE_COOLDOWN
from src.engine.sleep_debt import must_collapse
from src.engine.work_wake import held_work_is_threatened

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def action_woken(ent: "EntityState", state: "AuthoritativeState") -> bool:
    """True when an event of the list wakes this body now: it has a running action, or one of its ended or lost its target on the tick just resolved.
    The cheapest event is asked first. A threat is read every ``ADJACENCY_WAKE_COOLDOWN`` ticks, so one that stays does not wake every tick. A dead or
    collapsed body is woken by none."""
    ended = ent.task.payload.get(ENDED_ACTION_KEY) if ent.action is None else None
    if ent.action is None and ended is None:
        return False
    if not (ent.combat.alive and ent.lifecycle.active) or must_collapse(ent.biological.sleep_debt):
        return False
    wakes = interruption_settings().busy_wakes
    if ended is not None:
        return wakes[ended]
    if wakes["hit"] and hit_wakes(ent, state.tick):
        return True
    if wakes["cry"] and (has_new_report(ent, state.tick) or report_wants_brain(ent)):
        return True
    if busy_need_wakes(ent, state.tick):
        return True
    return wakes["threat"] and (state.tick + ent.id) % ADJACENCY_WAKE_COOLDOWN == 0 and held_work_is_threatened(ent, state)
