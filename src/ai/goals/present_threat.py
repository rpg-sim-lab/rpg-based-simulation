"""
src/ai/goals/present_threat.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07

World Rule SURV-07: only a present threat to life outranks a pressing need, so a need's escalation gives way while a present
threat holds (a need never outbids combat flight or engagement). "Present threat" is AGENCY-07's own test (`read_threats`:
wounded, a hostile adjacent, targeting or closing, or outmatching), over the hostiles the subject perceives, with the catalog
hostility the combat scorers use. A wound alone is not a threat here: with no hostile in view there is nothing to give way to.
A pure read of the state.

The goal layer reads the brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA): ``present_threat_to`` is now ``danger_to`` above 0
(``decision.danger_reading``, not ``read_threats``), and an engagement is worth holding only while ``decision.decide`` would strike that body rather than
keep away, never against a body that has landed a blow on the subject in the open fight. A fight to start and a running one are the same question
(``decide.beats_keeping_away``), in which the target is read as near whenever in view.

ACTING (TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE, owner decision memo row 88): a hostile ACTS on a subject only by an act, never by a state.
`present_threat_to` keeps AGENCY-07's full terms (they are why flight is warranted); `acting_threat_to` is the narrower test that decides whether a hostile
holds back an escalated need: the subject perceives it AND either (a) its current task is an attack or a pursuit aimed at the subject, or (b) it took hp
from the subject by a hit within `NEED_WAKE_CADENCE` ticks. Wounded, adjacent, closing without (a) and outmatched are not acts.
NEED_YIELDS (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED, SURV-07 LAW P, shape S1): `acting_threat_to` is `tactical_threat.need_yields` over the subject's perceived hostiles: the one test every site that weighs a pressing need (`need_pull.need_is_pressing`) against another goal or act reads, so a pressing need gives way only to a hostile that ACTS on the subject. Flight keeps `read_threats` (AGENCY-07), the in-place rest/eat steps keep those terms (S1). Hunt exemption: with HUNGER pressing, a hostile the subject regards as prey (`Relation.PREDATION`) does not hold the need path back from the fight with that prey (`tactical.py`, not here).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, NamedTuple, Optional

from src.core.busy import swinging
from src.core.navigation_purpose import CHASE_WALK_MODES
from src.core.strategic import GoalKind, live_projects, same_kind
from src.engine.cadence import should_run
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.decision.decide import beats_keeping_away
from src.engine.decision.motive import engage_motive_against
from src.engine.decision.strike_candidates import (
    chosen_target,
    may_start_on,
    pair_permitted,
)
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.huntable_prey import huntable_prey
from src.engine.need_wake import NEED_WAKE_CADENCE
from src.engine.observed_acts import attacked_me_recently, attacking_me
from src.engine.perceived_neighbours import perceived_hostiles, uncapped_perceived
from src.engine.tactical_hold import in_swing_reach
from src.engine.tactical_threat import need_yields
from src.strategy.destination_suppression import given_up

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState, ProjectState
    from src.engine.policy import GovernorPolicy


class Weighing(NamedTuple):
    """What the caller of an ending test already holds: the tick's policy, and the subject's danger reading if it has one. A caller outside this
    module hands it on and reads neither field."""

    policy: Optional["GovernorPolicy"] = None
    reading: Optional[DangerReading] = None

    def scorer_args(self) -> tuple[DangerReading, ...]:
        """What ``GoalRegistry.get_all_scores`` takes after the state: the reading held, or nothing."""
        return () if self.reading is None else (self.reading,)


def with_reading(entity: "EntityState", state: "AuthoritativeState", weighing: Weighing) -> Weighing:
    """``weighing`` holding ``entity``'s danger reading of ``state``, read now: the one reading a closing pass hands on."""
    return weighing._replace(reading=read_danger(entity, state))


def danger_to(entity: "EntityState", state: "AuthoritativeState", reading: Optional[DangerReading] = None) -> float:
    """The scored brain's one danger number for ``entity`` now. ``reading``, here and below, is ``entity``'s ``read_danger`` of this ``state``, for a
    caller that already holds it; None reads it."""
    return (read_danger(entity, state) if reading is None else reading).total


def present_threat_to(entity: "EntityState", state: "AuthoritativeState", reading: Optional[DangerReading] = None) -> bool:
    """True while there is danger to `entity`: the test a retreat begins and ends on, and the one an escalated need gives way to."""
    return danger_to(entity, state, reading) > 0


def still_beats_keeping_away(
    entity: "EntityState", target: "EntityState", state: "AuthoritativeState", reading: Optional[DangerReading] = None
) -> bool:
    """True while striking ``target`` still wins the comparison: the test a running engagement ends on. A blow from the target does not end it."""
    return beats_keeping_away(entity, target, state, read_danger(entity, state) if reading is None else reading)


def threat_holds(entity: "EntityState", state: "AuthoritativeState", weighing: Weighing) -> bool:
    """``present_threat_to`` on what ``weighing`` holds."""
    return present_threat_to(entity, state, weighing.reading)


def fight_running(entity: "EntityState", state: "AuthoritativeState", other: "EntityState") -> bool:
    """True while the two are at it: ``entity`` swings or has ``other`` in reach, or one hit the other (or ``other``'s swing is under way) within the engagement hold."""
    hold = engagement_hold_ticks()
    return (swinging(entity) or in_swing_reach(state, entity, other) or attacking_me(other, entity, state.tick, hold)
            or attacked_me_recently(entity, other, state.tick, hold))


def closed_to_chase(entity: "EntityState", state: "AuthoritativeState", other: "EntityState", kind: GoalKind) -> bool:
    """True when the body has given up, for a goal of ``kind``, on reaching a body where ``other`` stands now (`given_up`, by the walks of a chase). One that has moved more than a tile away is open again.
    A goal that goes after a body asks this (ch04 "Hunting"; divergence 2.220): the hunt and the fight goal alike, so a chase one of them drops the other does not hold on to."""
    return given_up(entity, other.navigation.position, state.tick, kind, CHASE_WALK_MODES)


def remembers_a_give_up(entity: "EntityState") -> bool:
    """False for a body that has given up on nothing, so that no chase of it is closed and none need be asked."""
    return bool(entity.navigation.giveup_records or entity.cognition.memory.navigation.records)


def fight_is_out_of_reach(entity: "EntityState", state: "AuthoritativeState", other: "EntityState") -> bool:
    """True when the fight goal gave up on reaching ``other`` where it stands and no fight between them is running."""
    return remembers_a_give_up(entity) and closed_to_chase(entity, state, other, GoalKind.COMBAT_ENGAGE) and not fight_running(entity, state, other)


def engagement_holds(entity: "EntityState", target: "EntityState", state: "AuthoritativeState", weighing: Weighing) -> bool:
    """``still_beats_keeping_away`` on what ``weighing`` holds."""
    return still_beats_keeping_away(entity, target, state, weighing.reading)


def still_worth_engaging(
    entity: "EntityState", target: "EntityState", state: "AuthoritativeState", reading: Optional[DangerReading] = None
) -> bool:
    """True when ``entity`` may start, resume or go on engaging ``target``: a body that has landed a blow on it in the open fight earns no engagement
    unless it is already the chosen one."""
    if target.id == chosen_target(entity):
        return still_beats_keeping_away(entity, target, state, reading)
    if _landed_a_blow(entity, target.id):
        return False
    return beats_keeping_away(entity, target, state, read_danger(entity, state) if reading is None else reading)


def most_wanted_worth_engaging(
    entity: "EntityState", hostiles: Iterable["EntityState"], state: "AuthoritativeState", reading: Optional[DangerReading] = None
) -> Optional["EntityState"]:
    """Of ``hostiles`` that pass ``still_worth_engaging``, the one with the highest motive (``engage_motive_against``), the nearest among equals; None
    when there is none. A body the motive is 0 against is not offered. Danger is read once for all of them, and only if one needs it."""
    x, y = entity.navigation.position
    chosen = chosen_target(entity)
    wanted = [(engage_motive_against(entity, n, state), n) for n in hostiles]
    for motive, other in sorted(wanted, key=lambda w: (-w[0], abs(w[1].navigation.position[0] - x) + abs(w[1].navigation.position[1] - y))):
        if motive <= 0 or (other.id != chosen and _landed_a_blow(entity, other.id)):
            continue
        if reading is None:
            reading = read_danger(entity, state)
        if beats_keeping_away(entity, other, state, reading):
            return other
    return None


def _brain_cadence(policy: Optional["GovernorPolicy"]) -> int:
    """The cadence the scheduler gives brain turns on under ``policy`` (the tick's ``current_policy_set``)."""
    return NEED_WAKE_CADENCE if policy is None else policy.system_cadence.strategic_intelligence


def engagement_end_is_asked(entity: "EntityState", tick: int, policy: Optional["GovernorPolicy"] = None) -> bool:
    """True on the ticks a running engagement is weighed again: the body's ordinary brain turn, the tick before it, and the tick after a hit it
    took (``combat.last_hit_tick``). Stateless."""
    cadence = _brain_cadence(policy)
    return should_run(tick, entity.id, cadence) or should_run(tick + 1, entity.id, cadence) or entity.combat.last_hit_tick == tick - 1


def engagement_is_weighed(
    entity: "EntityState", tick: int, project: "ProjectState", objective: "ObjectiveState", weighing: Weighing
) -> bool:
    """True when the end of this engagement is asked on this tick."""
    if objective.target_entity_id is None or not same_kind(project, GoalKind.COMBAT_ENGAGE):
        return False
    return engagement_end_is_asked(entity, tick, weighing.policy)


def sights_a_fight(entity: "EntityState", state: "AuthoritativeState", policy: Optional["GovernorPolicy"] = None) -> bool:
    """True when the strategic pass must weigh ``entity``'s goals off its cadence: the body's ordinary brain turn is the next tick, no fight, hunt or flight is
    under way, and it perceives a living body it may start a fight with, or, once hungry enough, prey as far as a hunt reaches (``huntable_prey``). What the pass
    writes now, that turn reads. ``policy`` is the tick's ``current_policy_set``, whose cadence the scheduler gives brain turns on. Stateless."""
    if not should_run(state.tick + 1, entity.id, _brain_cadence(policy)) or chosen_target(entity) is not None:
        return False
    if any(same_kind(p, GoalKind.COMBAT_ENGAGE) or same_kind(p, GoalKind.COMBAT_RETREAT) for p in live_projects(entity.strategic.projects).values()):
        return False
    return any(
        other.combat.alive and pair_permitted(entity, other, state) and may_start_on(entity, other, state)
        for other in uncapped_perceived(entity, state)
    ) or bool(huntable_prey(entity, state))


def _landed_a_blow(entity: "EntityState", other_id: int) -> bool:
    record = entity.combat.fight_record
    return record is not None and record.hurt_by(other_id)


def acting_threat_to(entity: "EntityState", state: "AuthoritativeState") -> bool:
    """True when a perceived hostile is acting on `entity` (see the module docstring). A pure read of the state."""
    return need_yields(entity, perceived_hostiles(entity, state), state.tick)
