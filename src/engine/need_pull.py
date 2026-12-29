"""
src/engine/need_pull.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07

World Rule SURV-07: a need's pull on a subject's choice grows steeply as its consequence line approaches, so that well
before the line it outranks ordinary goals (work, trade, social errands, clearing a blocker), early enough for a subject
with a way to meet it to reach that way before the line. Only a present threat to life outranks a pressing need.

The curve and its constants are engineering's (the Rule leaves them to engineering). Justification, measured on the corpus
(`crowded_frontier` and `frontier_living_world`, seed 42, 1500 ticks, `audit_mode`): the highest ordinary goal utilities are
resolve_blocker 103.8, harvesting 95, and the need goals themselves are only the raw need
(hunger 0 to 100, fatigue sleep_debt plus 30 at night), so no need ever won. The ramp below takes a need above 104 by about
75% of its line, and above town_return's 134.8 by 85%; the worst walk to an inn is about 190 tiles, so the margin is the need
the subject will have ON ARRIVAL, not the need it has now. Travel is given in TICKS: the caller turns tiles into ticks once, by the subject's own pace
(``walking_clock.own_pace``), and nothing here knows a pace. Pure functions: no state, no randomness.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.content.activity_settings import sleep_numbers
from src.core.need_lines import (  # SLEEP_LINE is re-exported under its old name
    SLEEP_LINE,
    STARVING_LINE,
)

if TYPE_CHECKING:
    from src.core.state import EntityState

# The pull is the raw need below ESCALATION_ONSET (a fraction of the consequence line), then a smoothstep adds up to
# ESCALATION_AMPLITUDE by ESCALATION_FULL.
ESCALATION_ONSET = 0.6
ESCALATION_FULL = 0.85
ESCALATION_AMPLITUDE = 60.0

# The consequence lines of `src/engine/apply.py` (hunger damage from 95.0, sleep-deprivation damage from 98.0); kept here as
# named values, not re-derived. The per-tick accumulation is NOT here: it is per kind (SURV-05, `need_rates(entity)`), so callers
# pass the subject's own rate.
HUNGER_LINE = STARVING_LINE  # the same line as the starving line: one source, `src.core.need_lines`


def hunger_is_pressing(hunger: float) -> bool:
    """True when hunger has reached ESCALATION_ONSET of its consequence line: the point at which hunger wakes a sleeper (decision 41 x SURV-07)."""
    return hunger >= ESCALATION_ONSET * HUNGER_LINE


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    """0 at or below `edge0`, 1 at or above `edge1`, and a smooth S between."""
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def arrival_fraction(need: float, rate: float, travel_ticks: float, line: float) -> float:
    """The fraction of its consequence line the need will have reached when the subject gets where it can meet it."""
    return (need + rate * max(0.0, travel_ticks)) / line


def step_travel_ticks(position: Tuple[float, float], target_pos: Tuple[float, float], ticks_per_tile: float, ticks_at_target: float = 0.0,
                      onward_pos: Optional[Tuple[float, float]] = None) -> float:
    """The travel term of the arrival adjustment over a whole step (Standing Needs Escalate), in ticks: the walk to the step's target and the walk on to where the need is met (the meal), each tile at
    ``ticks_per_tile``, and what is spent at the target (a shift of work, already ticks). The one sum the pull and the earn step's takeable test both read; its result is not multiplied again."""
    walk = abs(position[0] - target_pos[0]) + abs(position[1] - target_pos[1])
    onward = 0.0 if onward_pos is None else abs(target_pos[0] - onward_pos[0]) + abs(target_pos[1] - onward_pos[1])
    return (walk + onward) * ticks_per_tile + ticks_at_target


def _escalated(raw_utility: float, fraction: float, onset: float, full: float) -> float:
    """`raw_utility` plus the SURV-07 escalation for a need at `fraction` of its line, between `onset` and `full`."""
    return raw_utility + ESCALATION_AMPLITUDE * smoothstep(onset, full, fraction)


def need_pull(raw_utility: float, need: float, rate: float, travel_ticks: float, line: float) -> float:
    """`raw_utility` (the need's utility today) plus the SURV-07 escalation for the need level on arrival."""
    return _escalated(raw_utility, arrival_fraction(need, rate, travel_ticks, line), ESCALATION_ONSET, ESCALATION_FULL)


def need_is_pressing(hunger: float, sleep_debt: float) -> bool:
    """True when either need is at or past the point where it starts to outrank ordinary goals (its escalation onset, a fraction of its
    consequence line, with no travel to add: the need the subject has now).

    The one test for "a pressing need" outside the pull itself: the scheduler wakes a holder of a move for it (a pressing need
    re-decides a held objective, decision 32 applied to hunger and sleep). The trigger is the RAW need while the pull it triggers
    is arrival-adjusted: the wake only starts a re-decision, and that decision computes the SURV-07 pull for the need the subject
    will have on arrival. At the human hunger rate (0.05 a tick) even a 190-tile walk at 1.25 ticks a tile adds about 12, so waking at 57 still leaves
    the decision well before the line of 95."""
    return hunger >= ESCALATION_ONSET * HUNGER_LINE or sleep_debt >= sleep_numbers().pull_onset * SLEEP_LINE


def entity_need_is_pressing(entity: "EntityState") -> bool:
    """`need_is_pressing` read off a subject: the one way a site asks "is this subject's need pressing" (the pair with `need_yields`)."""
    return need_is_pressing(entity.biological.hunger, entity.biological.sleep_debt)


def entity_hunger_is_pressing(entity: "EntityState") -> bool:
    """The hunger half of `need_is_pressing`, read off a subject: true when its hunger alone is at or past the escalation onset."""
    return entity.biological.hunger >= ESCALATION_ONSET * HUNGER_LINE


def hunger_pull(raw_utility: float, hunger: float, hunger_rate: float, travel_ticks: float) -> float:
    """The hunger goal's utility with the SURV-07 escalation for the hunger the subject will have on arrival."""
    return need_pull(raw_utility, hunger, hunger_rate, travel_ticks, HUNGER_LINE)


def sleep_pull(raw_utility: float, sleep_debt: float, sleep_rate: float, travel_ticks: float) -> float:
    """The fatigue goal's utility with the SURV-07 escalation for the sleep debt the subject will have on arrival."""
    numbers = sleep_numbers()  # sleep's own onset and full are data (`activity_settings.yaml`); hunger and retreat keep the two constants above
    return _escalated(raw_utility, arrival_fraction(sleep_debt, sleep_rate, travel_ticks, SLEEP_LINE), numbers.pull_onset, numbers.pull_full)


def retreat_pull(raw_utility: float, hp_ratio: float) -> float:
    """The retreat goal's utility with the same escalation, for the wound the subject has now: the damage fraction `1 - hp_ratio` is its need and death (hp 0, a
    fraction of 1.0) is its consequence line, so the pull is the raw utility plus the SURV-07 escalation. The caller applies it only while a hostile ACTS on
    the subject (memo row 88): a wound alone does not outbid a need."""
    return raw_utility + ESCALATION_AMPLITUDE * smoothstep(ESCALATION_ONSET, ESCALATION_FULL, 1.0 - hp_ratio)
