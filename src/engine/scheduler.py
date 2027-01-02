# Compliance IDs: INFRA-116
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.content.blow_settings import full_readiness
from src.core.act_table import ACTION_REQUESTS
from src.core.enums import ReasonCode
from src.core.held_intent import HeldAction
from src.core.busy import ENDED_ACTION_KEY
from src.core.lodging_rules import awake_rest_is_where_its_goal_is, is_resting_awake
from src.core.calendar import is_night
from src.core.items import food_hunger_recovery
from src.core.state import AuthoritativeState
from src.core.work import WorkClass, WorkItem
from src.engine.action_wake import action_woken
from src.engine.appraisal import can_eat_item
from src.engine.body_verdicts import perceives
from src.engine.cadence import should_run
from src.engine.candidate_selector import CARRY_ON_DECIDED, MovementCandidateSelector
from src.engine.danger_reports import report_wants_brain
from src.engine.interruption import fight_was_started, hit_wakes, swing_is_over, swing_seen_wakes, wakes_now, woke_last_tick
from src.engine.observed_acts import swings_begun_last_tick
from src.engine.tactical_hold import in_swing_reach, just_left_swing_reach, swing_target_left
from src.engine.legality import LegalityServiceV2
from src.engine.need_pull import hunger_is_pressing, need_is_pressing
from src.engine.need_wake import NEED_WAKE_CADENCE
from src.content.pursuit_settings import pursuit_settings
from src.engine.sleep_debt import is_asleep
from src.engine.work_wake import held_work_is_threatened

# Ticks between the brain wakes of an entity beside an unengaged hostile (decision 32); the decision comes within this bound.
ADJACENCY_WAKE_COOLDOWN = 2

# Ticks between the brain wakes of a holder of a move while a need is pressing: the strategic cadence, the rate at which an idle
# entity already decides, so a held mover is no slower to decide than an idle one.

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.policy import GovernorPolicy


def _carries_edible_food(ent: "EntityState") -> bool:
    """True when the entity carries food its body can eat (SURV-06 carried food, decision 44 diet gate)."""
    return any(slot.quantity > 0 and food_hunger_recovery(slot.item_id) > 0.0 and can_eat_item(ent, slot.item_id) for slot in ent.inventory.items)


class DeterministicScheduler:
    """
    Authoritative orchestrator for deterministic work selection.
    """

    def select_work(
        self, 
        state: AuthoritativeState, 
        policy: Optional[GovernorPolicy] = None
    ) -> tuple[List[WorkItem], int]:
        """
        Produce a deterministic sequence of work items for the current tick.
        """
        from src.engine.policy import GovernorPolicy

        policy = policy or GovernorPolicy()
        
        # M7 Law: Adaptive Level of Detail (LOD)
        # Focus points can be expanded in the future (e.g. from active regions or players)
        # A level-of-detail reference point, never a destination: with no town, detail is still measured from the origin.
        focus_points = [state.town_center or (0.0, 0.0)]
        
        work_sequence: List[WorkItem] = []

        # Decision 32 ("notice and decide"): an entity beside a perceived hostile it is not engaged with is woken for the brain ahead of its
        # cadence, every ADJACENCY_WAKE_COOLDOWN ticks while that holds. Stateless: the wake needs only this tick's positions.
        wake_index = MovementCandidateSelector.position_index(state.entities)

        swung_at = swings_begun_last_tick(state.entities, state.tick)  # once per tick; who swings at whom

        critical_items: List[WorkItem] = []
        for ent in state.entities.values():
            item = self._critical_item(ent, state, policy, focus_points, wake_index, swung_at.get(ent.id, ()))
            if item is not None:
                critical_items.append(item)

        critical_items.sort(key=lambda x: (-x.readiness, x.owner_id))
        work_sequence.extend(critical_items)

        # Nothing in this scheduler sheds work, so the dropped count is always 0 (kept so the kernel's accounting reads one place).
        return work_sequence, 0

    @staticmethod
    def _is_need_woken(ent: "EntityState", state: AuthoritativeState, work_kind: str) -> bool:
        """SURV-07 / decision 32 for a need: an entity holding a move while a biological need is pressing is woken for the brain on
        the strategic cadence (staggered by id), so the hunger or sleep goal it already ranks first can displace the held move.
        Waking is only a re-decision: a present threat to life (the only thing that outranks a pressing need, SURV-07) is seen again by
        that decision and re-issues the flight, so a held flight is woken too; one whose threat is gone (a retreat that never completes)
        is no longer held."""
        if work_kind == "ENTITY_ACT" and is_asleep(ent):
            # A sleeper is woken by a stimulus at least as strong as its sleep's hold (`src.engine.interruption`); its own debt is not one (decision 41 x
            # SURV-07, owner ruling 2026-10-11). Waking is a re-decision: while the debt is at the collapse line the decision is the collapse again (it holds),
            # below it the goals decide: eat if a way is open, else sleep.
            return wakes_now(ent, state.tick) or woke_last_tick(ent, state.tick)   # the wake tick, when the body chooses, and the next, when the step follows
        if is_resting_awake(ent.task):
            # An awake rest holds no brain either. The goal it rests for is gone, or names another place now: it decides now. Else a pressing need wakes it on the
            # cadence, and a threat engaged or closing at once.
            return (not awake_rest_is_where_its_goal_is(ent)
                    or (need_is_pressing(ent.biological.hunger, ent.biological.sleep_debt) and should_run(state.tick, ent.id, NEED_WAKE_CADENCE))
                    or held_work_is_threatened(ent, state))
        if work_kind == "ENTITY_ACT" and ent.task.payload.get("action") == "INTERACT":
            # A request to gather that has not started runs no brain, so a grazer on a regrowing patch is never released to eat
            # (TCK-20261012-A-HELD-GATHERER-ON-A-REGROWING-PATCH-IS-NEVER-RELEASED-TO-EAT). Hunger wakes it on the same cadence only when it carries food its
            # diet can eat: waking is a re-decision, so the hunger goal then decides EAT; with nothing to eat the gathering is the way to meet the need.
            return (hunger_is_pressing(ent.biological.hunger) and _carries_edible_food(ent)
                    and should_run(state.tick, ent.id, NEED_WAKE_CADENCE))
        return (
            work_kind == "ENTITY_MOVE"
            and need_is_pressing(ent.biological.hunger, ent.biological.sleep_debt)
            and should_run(state.tick, ent.id, NEED_WAKE_CADENCE)
        )

    @staticmethod
    def _is_pursuit_woken(ent: "EntityState", state: AuthoritativeState, work_kind: str) -> bool:
        """2.270: a held entity-tracking move is released to the brain on a bounded cadence (data: ``pursuit_settings``), staggered by id. The task is kept, so the brain
        sees what it was doing; an event like the need wake, so level of detail does not apply."""
        return (work_kind == "ENTITY_MOVE" and MovementCandidateSelector.tracked_move_kind(ent) is not None
                and should_run(state.tick, ent.id, pursuit_settings().redecide_cadence_ticks))

    @staticmethod
    def _is_decided_walk_turn(ent: "EntityState", state: AuthoritativeState, work_kind: str) -> bool:
        """A held ``CARRY_ON_DECIDED`` walk is brain work on the body's ordinary turn, so an enemy that starts closing is decided on; between turns it walks."""
        return (work_kind == "ENTITY_MOVE" and ent.task.payload.get("reason") == CARRY_ON_DECIDED
                and should_run(state.tick, ent.id, NEED_WAKE_CADENCE))

    @staticmethod
    def _is_fight_woken(ent: "EntityState", state: AuthoritativeState, work_kind: str) -> bool:
        """The events of a fight that hand a body back to its brain: an engagement the strategic cycle just started, a hit it took, its swing resolving or
        its target leaving the reach of a swing still waiting, and a held STRIKE left with no work where it can be acted on."""
        swing_done = work_kind == "ENTITY_ACT" and (swing_is_over(ent) or swing_target_left(state, ent))
        if fight_was_started(ent, state.tick) or hit_wakes(ent, state.tick) or swing_done:
            return True
        return work_kind == "ENTITY_ACT" and not ent.task.payload and ent.action is None and DeterministicScheduler._has_idle_strike(ent, state)

    @staticmethod
    def _has_idle_strike(ent: "EntityState", state: AuthoritativeState) -> bool:
        """True when the body holds STRIKE on a living body it perceives and stands in attack reach of it, or stepped on the previous tick (its move just
        ended), or the target stepped on the previous tick from a tile in reach. The last covers a pursuit that ended on reaching a quarry which then walked
        off: the ending takes no step, so nothing else tells. One that is only idle beside a target that did not just leave its reach, as when there is no way
        to it, waits for its turn. Not after the router refused a swing: that body waits for its turn."""
        held = ent.task.held_intent
        if held is None or held.action is not HeldAction.STRIKE or held.subject is None:
            return False
        if ent.navigation.last_failure_reason == ReasonCode.ACTION_NOT_THE_HELD_INTENT:
            return False
        night = is_night(state.world_time)
        just_stepped = ent.navigation.last_moved_tick == state.tick - 1
        return any(
            (other := state.entities.get(int(i))) is not None and other.combat.alive and perceives(ent, other, night=night, tick=state.tick)
            and (just_stepped or in_swing_reach(state, ent, other) or just_left_swing_reach(state, ent, other))
            for i in held.subject.ids
        )

    @staticmethod
    def _is_woken(ent: "EntityState", state: AuthoritativeState, work_kind: str, wake_index: Dict[Any, List[int]]) -> bool:
        """Decision 32: True when an entity that holds no action has a perceived hostile it is not engaged with within its attack reach (2.270) and
        this is one of its wake ticks (every ADJACENCY_WAKE_COOLDOWN ticks, staggered by id). An action holder is not interrupted."""
        return (
            (state.tick + ent.id) % ADJACENCY_WAKE_COOLDOWN == 0
            and not (work_kind == "ENTITY_ACT" and (ent.task.payload or ent.action is not None))
            and MovementCandidateSelector.unengaged_adjacent_hostile(
                ent, state.entities, wake_index, LegalityServiceV2.effective_attack_range(ent, state), context=state)
        )

    @staticmethod
    def _is_first_decision_of_a_born_body(ent: "EntityState", state: AuthoritativeState, work_kind: str) -> bool:
        """A body born into the world makes its first decision on the first tick it exists (ch04 scheduling; TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS).
        Without it an idle newborn waits for its (tick + id) % cadence turn, up to nine ticks, with a hostile in sight. A birth is stamped tick T and the body first exists in
        state T + 1; `parent_a_entity_id` marks a born body (a world-generated one has birth_tick 0 and no parent, so tick 1 is not a wake for the world start). It changes WHEN
        the first decision runs, never WHAT it decides; an action holder is not interrupted, as in `_is_woken`."""
        return (
            state.tick == ent.lifecycle.birth_tick + 1
            and ent.lifecycle.parent_a_entity_id is not None
            and not (work_kind in ("ENTITY_ACT", "ENTITY_MOVE") and ent.task.payload)
            and ent.action is None
        )

    def _is_free_body_woken(self, ent: "EntityState", state: AuthoritativeState, work_kind: str, wake_index: Dict[Any, List[int]]) -> bool:
        """True when an event hands a body with no running action to its brain ahead of its turn."""
        return (self._is_woken(ent, state, work_kind, wake_index) or self._is_need_woken(ent, state, work_kind)
                or self._is_pursuit_woken(ent, state, work_kind) or self._is_first_decision_of_a_born_body(ent, state, work_kind)
                or self._is_decided_walk_turn(ent, state, work_kind) or self._is_fight_woken(ent, state, work_kind)
                or MovementCandidateSelector.flight_leg_done(ent, state.tick) or MovementCandidateSelector.chase_arrived(ent, state)
                or report_wants_brain(ent))  # a report that won the project switch, held by a body doing other work

    @staticmethod
    def _throttled(ent: "EntityState", state: AuthoritativeState, policy: "GovernorPolicy", focus_points: List[Tuple[float, float]], is_brain: bool) -> bool:
        """True when level of detail or the brain cadence keeps the entity out of this tick (a decision-32 wake is never asked: it is an event,
        not background work)."""
        from src.engine.cadence import should_run
        from src.engine.lod import LODService

        if policy.lod_enabled and not LODService.should_execute(state.tick, ent, focus_points):
            return True
        return is_brain and not should_run(state.tick, ent.id, policy.system_cadence.strategic_intelligence)

    def _critical_item(  # noqa: PLR0913 -- one entity's inputs of this tick, one call site
        self, ent: "EntityState", state: AuthoritativeState, policy: "GovernorPolicy", focus_points: List[Tuple[float, float]], wake_index: Dict[Any, List[int]],
        strikers: Tuple[int, ...] = (),
    ) -> Optional[WorkItem]:
        """The CRITICAL work item for one entity this tick, or None when it is not scheduled (inactive, readiness, LOD, brain cadence)."""
        if not ent.lifecycle.active:
            return None

        # Milestone 2: Hardened TaskComponent intent
        work_kind = ent.task.work_kind
        if work_kind not in ("ENTITY_ACT", "ENTITY_MOVE"):
            work_kind = "ENTITY_BRAIN"

        # Milestone 3: Staggered Entity Execution
        # Gating non-critical work items based on strategic cadence.
        # A body whose action has just ended is idle, whether or not that event wakes it.
        is_idle_act = (work_kind == "ENTITY_ACT" and ent.action is None and (not ent.task.payload or ENDED_ACTION_KEY in ent.task.payload))
        # A running action has one list of wakes (`action_wake`); the others are for bodies without one.
        woken = action_woken(ent, state, threat_every=ADJACENCY_WAKE_COOLDOWN, strikers=strikers) or (
            ent.action is None and (swing_seen_wakes(ent, state, strikers) or self._is_free_body_woken(ent, state, work_kind, wake_index)))
        is_brain = woken or work_kind == "ENTITY_BRAIN" or is_idle_act

        # A body with a running action is not scheduled to act or walk: the action step carries it on.
        if not is_brain and ent.action is not None:
            return None
        # Readiness gate: thinking (brain) is free; only actual actions/movement
        # require a full readiness bar (Action Readiness Law, COMB-266). A request for an action record needs none (``act_table``).
        if not is_brain and ent.combat.readiness < full_readiness() and ent.task.payload.get("action") not in ACTION_REQUESTS:
            return None
        if not woken and self._throttled(ent, state, policy, focus_points, is_brain):
            return None
        if is_brain:
            work_kind = "ENTITY_BRAIN"  # an idle ENTITY_ACT or a woken held move runs the brain, not a no-op action

        return WorkItem(
            owner_id=ent.id,
            work_id=f"{state.tick}:{work_kind.lower()}:{ent.id}",
            work_class=WorkClass.CRITICAL,
            work_kind=work_kind,
            payload=ent.task.payload,
            readiness=ent.combat.readiness
        )
