"""
src/engine/tactical_threat.py
───────────────────────────────────────────────────────────────────────────────
Who the catalog calls a perceived neighbour hostile (`perceived_threats`), and whether a hostile ACTS on the subject (`need_yields`, SURV-07 LAW P).
Pure reads of already-perceived entities: no state is written here.
"""
from __future__ import annotations

from typing import List, Sequence

from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.state import EntityState
from src.engine.body_verdicts import is_engaged
from src.engine.need_wake import NEED_WAKE_CADENCE

# What another body can be observed doing lives in the leaf module ``observed_acts``; imported back so existing imports from here keep working.
from src.engine.observed_acts import (  # noqa: F401
    ATTACKED_RECENTLY_WINDOW_TICKS,
    THREAT_RANGE,
    attacked_me_recently,
    closed_the_distance,
    coming_for,
    distance_to,
)
from src.engine.starvation import STARVING_LINE


def perceived_threats(entity: EntityState, neighbors: List[EntityState], tick: int) -> List[EntityState]:
    """Perceived LIVING neighbors the entity's appraisal counts as hostile (same predicate as
    AppraisalSystem.evaluate_emotional_state), so a retreat flees what the panic gate saw. A dead body is in the neighbour view but is not a threat.
    The pair's REAL engagement (``is_engaged``), so a body labelled an intruder or a contextual threat is none while no fight is on."""
    sx, sy = entity.navigation.position
    return [
        n for n in neighbors
        if n.combat.alive and are_entities_hostile(entity, n, RelationContext(
            distance=abs(n.navigation.position[0] - sx) + abs(n.navigation.position[1] - sy),
            combat_engaged=is_engaged(entity, n, tick),
        ))
    ]


def _hit_acts_on(hostile: EntityState, subject: EntityState, tick: int) -> bool:
    """(b) The hostile is one of the bodies that took hp from the subject in its last hit, and that hit is within one brain cadence (opportunity hits included: they are hits).

    A simultaneous group hit has several attackers; each of them struck the subject (`last_hit_attackers`). Past the starving line (the subject's hunger at or above
    `STARVING_LINE`) a hit acts only while ITS hitter can still reach the subject: Manhattan distance, at the decision tick, within max(1, that hitter's
    `combat.range`), with no line-of-sight test. Each member of a group hit is judged on its own reach. A hitter that pursues or attacks the subject still acts
    through term (a). Below the line the window is as before."""
    hit_tick = subject.combat.last_hit_tick
    if hit_tick is None or hostile.id not in subject.combat.last_hit_attackers or tick - hit_tick > NEED_WAKE_CADENCE:
        return False
    if subject.biological.hunger >= STARVING_LINE:
        return distance_to(subject, hostile.navigation.position) <= max(1, hostile.combat.range)
    return True


def hostile_acts_on(hostile: EntityState, subject: EntityState, tick: int) -> bool:
    """True when `hostile` acts on `subject` by what the subject can observe: its last step closed the distance within `closing_recent_ticks`, or it hit the subject within the window (PERC-02b: the hostile's task is
    never read). A hostile that stands still and has not struck is not acting on the subject yet, adjacent or not, and one that closed and has stood or slept longer than the window stops acting (the known limit, divergence 2.211)."""
    return closed_the_distance(hostile, subject, tick) or _hit_acts_on(hostile, subject, tick)


def need_yields(entity: EntityState, hostiles: Sequence[EntityState], tick: int) -> bool:
    """True when a pressing need gives way: one of `hostiles` ACTS on `entity` (SURV-07 LAW P, memo row 88; `hostile_acts_on`).

    The other half of the one predicate pair with `need_pull.need_is_pressing`: every site that weighs a pressing need against another goal or act calls both and
    re-derives neither. `src.ai.goals.present_threat.acting_threat_to` is this predicate over the subject's perceived hostiles. Flight still reads
    `read_threats` (AGENCY-07)."""
    return any(hostile_acts_on(h, entity, tick) for h in hostiles)
