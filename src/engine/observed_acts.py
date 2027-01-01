"""What one body can observe another doing to it: a recorded hit, a recent closing step and a swing under way at it (PERC-02b).

A leaf module (it imports neither ``appraisal``, ``tactical_threat`` nor ``hostility``), so the verdict modules and the power seam can read these without an import cycle. ``tactical_threat`` imports the names back.
"""
from __future__ import annotations

from typing import Dict, Mapping, Optional, Tuple, cast

from src.core.action_record import ActionRecord
from src.core.busy import swinging
from src.core.state import EntityState
from src.engine.engagement_hold import closing_recent_ticks

# A hostile counts as near enough to close on, or to outmatch, the subject within this Manhattan distance.
THREAT_RANGE = 4.0


def distance_to(a: EntityState, position: Tuple[float, float]) -> float:
    """Manhattan distance from ``a``'s position to ``position``."""
    ax, ay = a.navigation.position
    return abs(ax - position[0]) + abs(ay - position[1])


def closed_the_distance(other: EntityState, subject: EntityState, tick: Optional[int], within: float = THREAT_RANGE) -> bool:
    """True when ``other``'s last step closed the distance to ``subject``, it stands within ``within`` (``THREAT_RANGE``), and that step is RECENT: ``other`` moved within ``closing_recent_ticks`` ticks of ``tick``
    (typed ``last_position`` and ``navigation.last_moved_tick``; what any observer sees of a body coming closer; the same bound as the CLOSING term, so a passer-by far off is not coming for the
    subject). Closing is an act only while recent: a body that closed and then stands still or sleeps stops acting (TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP;
    divergence 2.211 as amended). ``tick`` is required (no default, so a caller cannot forget it); None, or a body that never stepped (``last_moved_tick`` None, e.g. restored from a checkpoint
    that predates the field), reads not closing. It reads no task, target or mode of ``other``: a body's intent is not observable (PERC-02).
    ``within`` is for the flight hold and the keeping-away rule of ``danger_reading``, which follow a body past ``THREAT_RANGE``; every other reader keeps the default."""
    moved = other.navigation.last_moved_tick
    previous = other.navigation.last_position
    if tick is None or moved is None or previous is None:
        return False
    distance_now = distance_to(subject, other.navigation.position)
    if not (distance_now <= within and distance_now < distance_to(subject, previous)):  # the geometry first: the settings read below happens only for a body that did close
        return False
    return 0 <= tick - moved <= closing_recent_ticks()


def drew_away(body: EntityState, other: EntityState, tick: Optional[int]) -> bool:
    """True when ``body``'s last step took it farther from ``other`` and that step is recent: the mirror of ``closed_the_distance``, with the same
    ``closing_recent_ticks`` bound and no range bound. It reads no task, target or mode of ``body``; a body that never stepped, or no ``tick``, reads False."""
    moved = body.navigation.last_moved_tick
    previous = body.navigation.last_position
    if tick is None or moved is None or previous is None:
        return False
    if not distance_to(other, body.navigation.position) > distance_to(other, previous):
        return False
    return 0 <= tick - moved <= closing_recent_ticks()


# D-13 (docs/plans/deferred_tuning_decisions_register.md): how recent a hit makes its attacker "attacking me" in target selection. 10 ticks today because that equals the row 88 act-test
# window (NEED_WAKE_CADENCE); a separate constant on purpose, since the two mean different things and may be retuned apart. No test pins them equal.
ATTACKED_RECENTLY_WINDOW_TICKS = 10


def attacked_me_recently(hostile: EntityState, subject: EntityState, tick: int, window: Optional[int] = None) -> bool:
    """True when `hostile` is one of the bodies that took hp from `subject` in its last hit and that hit is within ATTACKED_RECENTLY_WINDOW_TICKS (target_score's self-defence term).

    Reads the typed hit record (`last_hit_attackers`, `last_hit_tick`); a hostile that targets the subject but has not hit it does not count."""
    hit_tick = subject.combat.last_hit_tick
    limit = ATTACKED_RECENTLY_WINDOW_TICKS if window is None else window  # read at call time: the named constant stays the one tuning point (a test changes it)
    return hit_tick is not None and hostile.id in subject.combat.last_hit_attackers and tick - hit_tick <= limit


def swinging_at(other: EntityState, subject: EntityState) -> bool:
    """True while a living ``other`` has a blow under way on ``subject``: its open action record names it. The record only, never ``other``'s task (PERC-02b).
    Whether ``subject`` notices ``other`` is the caller's ordinary perception gate."""
    return other.combat.alive and swinging(other) and cast(ActionRecord, other.action).target.number == subject.id


def attacking_me(other: EntityState, subject: EntityState, tick: int, window: Optional[int] = None) -> bool:
    """True when ``other`` is attacking ``subject``: it hit it within ``window`` (``attacked_me_recently``) or its swing at it is under way (``swinging_at``).
    Whether ``subject`` notices the swing is the caller's ordinary perception gate."""
    return attacked_me_recently(other, subject, tick, window) or swinging_at(other, subject)


def swings_begun_last_tick(bodies: Mapping[int, EntityState], tick: int) -> Dict[int, Tuple[int, ...]]:
    """Target id -> the living bodies whose swing at it began on the tick before ``tick``, by id. Read once per tick off the records; nothing is stored."""
    found = [body_id for body_id, body in bodies.items() if body.combat.alive and swinging(body) and cast(ActionRecord, body.action).since_tick == tick - 1]
    begun: Dict[int, Tuple[int, ...]] = {}
    for body_id in sorted(found):  # only what was found is sorted
        target = cast(ActionRecord, bodies[body_id].action).target.number
        begun[target] = (*begun.get(target, ()), body_id)
    return begun


def coming_for(other: EntityState, entity: EntityState, tick: Optional[int] = None) -> bool:
    """True when ``other`` is coming for ``entity`` by what ``entity`` can observe: ``other``'s last step closed the distance to it within ``closing_recent_ticks``, or ``other`` hit it within
    ``ATTACKED_RECENTLY_WINDOW_TICKS`` (the typed hit record). With no ``tick`` neither half reads (False). The one predicate of 'coming for me' (appraisal THREATENING, the
    TARGETED term); it reads no task, target or movement mode of ``other``."""
    return closed_the_distance(other, entity, tick) or (tick is not None and attacked_me_recently(other, entity, tick))
