"""When a held action is interrupted (owner #1093 7652092887): a stimulus's strength at or above the action's hold, on a tick that stimulus is checked. An interrupted body decides again;
this says nothing about what it then does. No RNG and no stored state: a stimulus is read off the body as it stands. Numbers: ``src.content.interruption_settings``.
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Callable, Dict

from src.content.interruption_settings import interruption_settings
from src.engine.biological_needs import need_rates
from src.engine.cadence import should_run
from src.engine.sleep_debt import is_asleep

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def _hunger_strength(ent: "EntityState", tick: int, stimulus: Any) -> float:
    return ent.biological.hunger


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


def wakes_now(ent: "EntityState", tick: int) -> bool:
    """A sleeper whose sleep a stimulus interrupts on this tick: the brain decides again and the strategic pass chooses a goal this same tick."""
    return is_asleep(ent) and is_interrupted(ent, tick, "sleep")


def woken_ids(state: "AuthoritativeState") -> frozenset[int]:
    """The bodies `wakes_now` holds for on this tick, for the strategic pass, which may not ask the engine itself."""
    return frozenset(e_id for e_id, ent in state.entities.items() if wakes_now(ent, state.tick))


def woke_last_tick(ent: "EntityState", tick: int) -> bool:
    """A sleeper that `wakes_now` held for on the tick before, so the pass has since chosen: read with the hunger the body had then (one accrual step less)."""
    then = replace(ent, biological=replace(ent.biological, hunger=ent.biological.hunger - need_rates(ent)[0]))
    return wakes_now(then, tick - 1)
