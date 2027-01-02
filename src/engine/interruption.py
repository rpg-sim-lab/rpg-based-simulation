"""When a held action is interrupted (owner #1093 7652092887): a stimulus's strength at or above the action's hold, on a tick that stimulus is checked. An interrupted body decides again;
this says nothing about what it then does. No RNG and no stored state: a stimulus is read off the body as it stands. Numbers: ``src.content.interruption_settings``.

``hit_wakes``, ``swing_seen_wakes``, ``swing_is_over`` and ``fight_was_started`` are the events of a fight that hand a body back to its brain; no hold is weighed against them.
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Callable, Dict, Sequence

from src.content.actions import action_row, action_ticks
from src.content.interruption_settings import interruption_settings
from src.core.busy import EAT_ROW, swinging
from src.core.calendar import is_night
from src.core.danger_report_objective import has_new_report
from src.core.enums import ReasonCode
from src.core.held_intent import HeldAction
from src.core.strategic import GoalKind, ProjectStatus, same_kind
from src.engine.biological_needs import need_rates
from src.engine.body_verdicts import perceives
from src.engine.cadence import should_run
from src.engine.need_pull import need_is_pressing
from src.engine.sleep_debt import (
    debt_change_per_tick,
    is_asleep,
    is_rested_enough,
    must_collapse,
    stays_awake,
)
from src.engine.work_shift import shift_held

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


#: Ticks a woken sleeper needs before its meal can start: the wake tick, when it chooses, and the next, when the meal starts.
_TICKS_TO_START = 2


def _no_room_for_a_meal(ent: "EntityState") -> bool:
    """True for a sleeper that would collapse before a meal begun now had ended (the ``eat`` row's ``not_begun: collapse_due``)."""
    row = action_row(EAT_ROW)
    return "collapse_due" in row.not_begun and not stays_awake(ent.biological.sleep_debt, need_rates(ent)[1], action_ticks(EAT_ROW, ent.attributes) + _TICKS_TO_START)


def _hunger_strength(ent: "EntityState", tick: int, stimulus: Any) -> float:
    return 0.0 if is_asleep(ent) and _no_room_for_a_meal(ent) else ent.biological.hunger


def _hit_strength(ent: "EntityState", tick: int, stimulus: Any) -> float:
    """The data's strength on the one tick after a hit that took health (`combat.last_hit_tick`, written only for such a hit), else nothing: so one hit interrupts once, with no stored state."""
    return stimulus.strength if ent.combat.last_hit_tick == tick - 1 else 0.0


# Each stimulus named in the data and how its strength is read off the body.
STRENGTH_OF: Dict[str, Callable[["EntityState", int, Any], float]] = {"hunger": _hunger_strength, "hit": _hit_strength}


def is_interrupted(ent: "EntityState", tick: int, held_action: str) -> bool:
    """True when some stimulus checked on this tick is at least as strong as what holds `held_action`."""
    settings = interruption_settings()
    hold = settings.holds[held_action]
    return any(should_run(tick, ent.id, stimulus.check_every_ticks) and STRENGTH_OF[name](ent, tick, stimulus) >= hold for name, stimulus in settings.stimuli.items())


def hit_wakes(ent: "EntityState", tick: int) -> bool:
    """True on the one tick after a hit that took health, for a body that acts, moves or idles. Not for one holding STRIKE on a body that hit it (it is
    already answering), nor for a sleeper, whose hold ``is_interrupted`` weighs."""
    if ent.combat.last_hit_tick != tick - 1 or is_asleep(ent):
        return False
    held = ent.task.held_intent
    if held is None or held.action is not HeldAction.STRIKE or held.subject is None:
        return True
    return not set(held.subject.ids) & set(ent.combat.last_hit_attackers)


def swing_seen_wakes(ent: "EntityState", state: "AuthoritativeState", strikers: Sequence[int]) -> bool:
    """True when ``ent`` perceives one of ``strikers``, the bodies whose swing at it began on the tick before (``observed_acts.swings_begun_last_tick``). Not for a sleeper,
    a dead or collapsing body or one in its own swing, nor for a striker it already holds STRIKE on (as ``hit_wakes``)."""
    if not strikers or not (ent.combat.alive and ent.lifecycle.active) or is_asleep(ent) or swinging(ent) or must_collapse(ent.biological.sleep_debt):
        return False
    held = ent.task.held_intent
    answering = () if held is None or held.action is not HeldAction.STRIKE or held.subject is None else tuple(int(i) for i in held.subject.ids)
    night = is_night(state.world_time)
    return any(
        striker_id not in answering and (striker := state.entities.get(striker_id)) is not None
        and perceives(ent, striker, night=night, tick=state.tick)
        for striker_id in strikers
    )


def swing_is_over(ent: "EntityState") -> bool:
    """True for a held attack or skill that has been resolved, hit or miss. A swing still waiting on readiness is not over."""
    payload = ent.task.payload
    if payload.get("action") not in ("ATTACK", "SKILL") or "outcome" not in payload:
        return False
    return not (payload["outcome"] == "FAILURE" and payload.get("reason") == ReasonCode.INSUFFICIENT_READINESS.value)


def fight_was_started(ent: "EntityState", tick: int) -> bool:
    """True on the one tick after the strategic pass started the body's current engagement (``created_tick``), so a fight chosen just after the body's
    turn does not wait a whole cadence. Not for a sleeper, nor for a held shift: ``is_interrupted`` and ``held_work_is_threatened`` govern those."""
    if is_asleep(ent) or shift_held(ent):
        return False
    project = ent.strategic.projects.get(ent.strategic.current_project_id or "")
    return (project is not None and project.status == ProjectStatus.ACTIVE and same_kind(project, GoalKind.COMBAT_ENGAGE)
            and project.created_tick == tick - 1)


def wakes_now(ent: "EntityState", tick: int) -> bool:
    """A sleeper whose sleep a stimulus interrupts on this tick: the brain decides again and the strategic pass chooses a goal this same tick."""
    return is_asleep(ent) and is_interrupted(ent, tick, "sleep")


def busy_need_wakes(ent: "EntityState", tick: int) -> bool:
    """A need of a body with a running action came to press: true on the tick it crosses its line and the next (the plan, then the choice). Never the need
    the row serves, nor one that pressed when the action began. Worked out from the level now and the accrual of the steps before it; nothing is stored."""
    record = ent.action
    if record is None or swinging(ent) or not interruption_settings().busy_wakes["need"]:
        return False
    serves = action_row(record.action).serves_need
    steps = min(2, tick - record.since_tick)
    hunger_rate, rest_rate = need_rates(ent)
    hunger = 0.0 if serves == "hunger" else ent.biological.hunger
    debt = 0.0 if serves == "fatigue" else ent.biological.sleep_debt
    debt_step = debt_change_per_tick(rest_rate, asleep=False)
    return ((need_is_pressing(hunger, 0.0) and not need_is_pressing(hunger - steps * hunger_rate, 0.0))
            or (need_is_pressing(0.0, debt) and not need_is_pressing(0.0, debt - steps * debt_step)))


def busy_cry_wakes(ent: "EntityState", tick: int) -> bool:
    """A body with a running action has a new danger report, and the list says a cry wakes it."""
    return ent.action is not None and not swinging(ent) and interruption_settings().busy_wakes["cry"] and has_new_report(ent, tick)


def woken_ids(state: "AuthoritativeState") -> frozenset[int]:
    """The bodies `wakes_now`, `busy_need_wakes` or `busy_cry_wakes` holds for on this tick, for the strategic pass, which may not ask the engine itself."""
    return frozenset(e_id for e_id, ent in state.entities.items() if wakes_now(ent, state.tick) or busy_need_wakes(ent, state.tick) or busy_cry_wakes(ent, state.tick))


def sleeping_ids(state: "AuthoritativeState") -> frozenset[int]:
    """The bodies asleep, not yet rested, that no stimulus woke on this tick or the last: the strategic pass chooses no goal for them."""
    return frozenset(e_id for e_id, ent in state.entities.items()
                     if is_asleep(ent) and not is_rested_enough(ent.biological.sleep_debt) and not (wakes_now(ent, state.tick) or woke_last_tick(ent, state.tick)))


def woke_last_tick(ent: "EntityState", tick: int) -> bool:
    """A sleeper that `wakes_now` held for on the tick before, so the pass has since chosen: read with the hunger and the sleep debt the body had then
    (one step of hunger less, one step of sleep more)."""
    hunger_rate, rest_rate = need_rates(ent)
    debt = ent.biological.sleep_debt - debt_change_per_tick(rest_rate, asleep=True) if is_asleep(ent) else ent.biological.sleep_debt
    then = replace(ent, biological=replace(ent.biological, hunger=ent.biological.hunger - hunger_rate, sleep_debt=debt))
    return wakes_now(then, tick - 1)
