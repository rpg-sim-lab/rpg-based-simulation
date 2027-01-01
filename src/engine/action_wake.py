"""The one answer to "is this busy body woken now" (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), asked by the scheduler for every running action.

A body with a running action does not think at its usual turns. Which events wake it is one list in ``data/content/strategy/interruption_settings.yaml``
(``busy_wakes``); sleep and awake rest have no action record and keep their own rules. Read off the body and the state as they stand: nothing is stored."""
from __future__ import annotations

from typing import TYPE_CHECKING, Sequence

from src.content.action_schema import OWN_CHOICE
from src.content.actions import action_row
from src.content.interruption_settings import interruption_settings
from src.core.busy import ENDED_ACTION_KEY
from src.core.danger_report_objective import has_new_report
from src.engine.danger_reports import report_wants_brain
from src.engine.interruption import busy_need_wakes, hit_wakes, swing_seen_wakes
from src.engine.sleep_debt import must_collapse
from src.engine.work_wake import held_work_is_threatened

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def _held_to_its_end(ent: "EntityState") -> bool:
    """A body that cannot break off its action itself is not woken: it weighs what happened when the action is over."""
    return ent.action is not None and OWN_CHOICE not in action_row(ent.action.action).stopped_by


def _need_or_seen_swing_wakes(ent: "EntityState", state: "AuthoritativeState", strikers: Sequence[int]) -> bool:
    """A need come to press, or a swing seen at the body."""
    return busy_need_wakes(ent, state.tick) or (interruption_settings().busy_wakes["swing_seen"] and swing_seen_wakes(ent, state, strikers))


def action_woken(ent: "EntityState", state: "AuthoritativeState", *, threat_every: int, strikers: Sequence[int] = ()) -> bool:
    """True when an event of the list wakes this body now: it has a running action, or one of its ended or lost its target on the tick just resolved.
    The cheapest event is asked first. A threat is read every ``threat_every`` ticks (the scheduler's adjacency cooldown), so one that stays does not wake
    every tick. A dead or collapsed body is woken by none."""
    ended = ent.task.payload.get(ENDED_ACTION_KEY) if ent.action is None else None
    if ent.action is None and ended is None:
        return False
    if not (ent.combat.alive and ent.lifecycle.active) or must_collapse(ent.biological.sleep_debt) or _held_to_its_end(ent):
        return False
    wakes = interruption_settings().busy_wakes
    if ended is not None:
        return wakes[ended]
    if wakes["hit"] and hit_wakes(ent, state.tick):
        return True
    if wakes["cry"] and (has_new_report(ent, state.tick) or report_wants_brain(ent)):
        return True
    if _need_or_seen_swing_wakes(ent, state, strikers):
        return True
    return wakes["threat"] and (state.tick + ent.id) % threat_every == 0 and held_work_is_threatened(ent, state)
