# Compliance IDs: COMBAT-019, SOC-009
# Compliance IDs: COMB-013, COMB-014, COMB-015, COMB-016, COMB-209, COMB-210, COMB-215, COMB-254, COMB-255, COMB-263, COMB-264, COMB-265, COMB-267, COMB-268, COMB-269, COMB-270, COMB-271, COMB-274, COMB-275, COMB-276, COMB-277, STRAT-188
# Compliance IDs: COMB-014, COMB-015, COMB-016
from __future__ import annotations
from dataclasses import replace
from functools import partial
from typing import TYPE_CHECKING, List, Optional, Tuple

from src.core.updates import EntityUpdate, StrategicUpdate, TaskUpdate, NavigationUpdate
from src.engine.legality import LegalityServiceV2
from src.engine.positioning import PositioningService
from src.core.act_table import ACTION_REQUESTS
from src.core.held_intent import HeldAction, IntentSubject, SubjectKind
from src.core.strategic import GoalKind, ProjectStatus, gives_direction, same_kind, suspend_record
from src.core.movement_modes import MovementMode
from src.core.trust import regard_share_in
from src.core.navigation_purpose import TargetPurpose, purpose_of, ungated_purpose
from src.core.enums import ActionStyle, ReasonCode, EntityRole, Faction
from src.core.decision_bids import Proposal, ThreatStanding
from src.content.blow_settings import full_readiness
from src.content.decision_settings import decision_settings
from src.engine.blow_choice import choose_blow
from src.engine.candidate_selector import CARRY_ON_DECIDED, MovementCandidateSelector
from src.engine.rpg_depth import WoundService
from src.engine.rest_tile import harms_more_than_here
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.decision.decide import carry_on_proposal, comparison_due, comparison_row, decide, eat_here_proposal, may_carry_on, with_intent
from src.engine.decision.flight_end import notes_flight_end
from src.engine.decision.strike_candidates import chosen_target
from src.engine.tactical_destinations import wander_destination
from src.strategy.destination_suppression import propose_target  # F2 v2.2 D2: the one proposal point of a place target
from src.engine.observed_acts import attacking_me
from src.engine.tactical_rest import Meal, food_at_hand, gear_at_hand, meal_to_begin, rest_in_place_update
from src.engine.sleep_debt import COLLAPSE_LINE, SLEEP_DEBT, collapse_update, must_collapse
from src.content.pursuit_settings import pursuit_settings
from src.engine.tactical_approach import approach_now, await_quarry_update, hasten_chase, remember_approach, with_haste
from src.engine.tactical_hold import held_swing_update, leash_return_update, stalemate_break_update
from src.engine.hostility import source_identity
from src.engine.tactical_objective import arrived_meal, pursue_objective, step_aside_update, walk_off_the_door
from src.engine.danger_reports import reported_ally_attackers
from src.engine.tactical_avoid import classify_neighbours, flight_from
from src.core.reflex_id import ReflexId, ReflexInput
from src.engine.tactical_reflex import note_comparison, note_reflex
from src.core.busy import ENDED_ACTION_KEY, STEP_OFF_DOOR, eating, foe_of, gathering
from src.core.action_record import TargetSort
from src.content.actions import request_of

if TYPE_CHECKING:
    from src.core.state import EntityState, AuthoritativeState, TaskComponent
    from src.core.action_record import ActionRecord
    from src.core.strategic import ObjectiveState

# See TCK-20260824-TACTICAL-WOUND-SCAR-WIRING plan.md "Resolved Design Decisions" for full derivation.
# WOUND_DISTRESS_COVER_THRESHOLD = summed WoundService.get_wound_stat_penalties() output for a
# single active wound at severity == 0.6 -- the exact boundary WoundService.create_wound()
# (rpg_depth.py:120-123) already uses to select "SLASH" as the wound kind:
# atk_penalty=int(0.6*3)=1, def_penalty=int(0.6*2)=1, speed_penalty=int(0.6*2)=1,
# max_hp_penalty=int(0.6*10)=6, sum = 9.0.
WOUND_DISTRESS_COVER_THRESHOLD = 9.0
# PROTECTOR_GUARD_DISTRESS_THRESHOLD = the same style of boundary at severity == 0.4 (a softer
# threshold than WOUND_DISTRESS_COVER_THRESHOLD since guarding a teammate is a softer response
# than fleeing): atk_penalty=int(0.4*3)=1, def_penalty=int(0.4*2)=0, speed_penalty=int(0.4*2)=0,
# max_hp_penalty=int(0.4*10)=4, sum = 5.0.
PROTECTOR_GUARD_DISTRESS_THRESHOLD = 5.0
# SCAR_DISTRESS_HP_THRESHOLD_BUMP_PER_POINT / _CAP: a capped, per-scar-point bump to the
# cover-seeking gate's hp_percent threshold (ScarState has no `severity` field, src/core/state.py,
# so this proxies "scar severity" via the same aggregator-summed distress scalar as wounds).
SCAR_DISTRESS_HP_THRESHOLD_BUMP_PER_POINT = 0.01
SCAR_DISTRESS_HP_THRESHOLD_BUMP_CAP = 0.10


def _wound_distress(wounds) -> float:
    """Single distress scalar from active wound penalties.
    Reuses WoundService.get_wound_stat_penalties (rpg_depth.py:139-157) -- sums its
    returned dict, never re-derives w.atk_penalty/etc. inline."""
    return sum(WoundService.get_wound_stat_penalties(wounds).values())


def _scar_distress(scars) -> float:
    """Single distress scalar from scar penalties.
    Reuses WoundService.get_scar_stat_penalties (rpg_depth.py:159-173) -- sums its
    returned dict. Note the dict has no 'max_hp_penalty' key (ScarState has no such
    field, src/core/state.py:104-112); summing .values() never indexes by key name,
    so that asymmetry cannot KeyError here."""
    return sum(WoundService.get_scar_stat_penalties(scars).values())


def _combined_wound_scar_distress(wounds, scars) -> float:
    """Combined wound + scar distress signal, used only by the PROTECTOR guard
    branch (AC #2's 'ally wound/scar severity as an additional signal')."""
    return _wound_distress(wounds) + _scar_distress(scars)


def _open_or_none(entity: "EntityState", destination: Optional[Tuple[float, float]], tick: int, purpose: TargetPurpose) -> Optional[Tuple[float, float]]:
    """A destination through `propose_target` (F2 v2.2a, class W): None when absent or suppressed, so the existing hold applies."""
    return propose_target(entity, destination, tick, purpose) if destination is not None else None


def _destination_or_hold(entity: "EntityState", destination: Optional[Tuple[float, float]]) -> Tuple[float, float]:
    """MOV-03: with no valid destination the entity holds position; never a sentinel coordinate."""
    return destination if destination is not None else entity.navigation.position


def _purpose_and_gated(entity: "EntityState", destination: Optional[Tuple[float, float]], purpose: TargetPurpose, mode: MovementMode) -> Tuple[TargetPurpose, bool]:
    """The purpose and gate flag the target of `_destination_or_hold` is stored with (the #996 rework): a destination that came through the gate carries the caller's bound ``purpose`` as gated; with none
    the entity holds its own tile, a by-value write that skipped the gate, stored with `ungated_purpose` and as NOT gated."""
    if destination is not None:
        return purpose, True
    return ungated_purpose(entity, mode), False


def _suspend_project_for_threat(entity: "EntityState", hostiles: List["EntityState"], tick: int) -> Optional[StrategicUpdate]:
    """If hostiles are present, SUSPEND the entity's current project if it is active (Pillar 5.1 strategic persistence)."""
    if not (hostiles and entity.strategic.current_project_id):
        return None
    project = entity.strategic.projects.get(entity.strategic.current_project_id)
    if project and project.status == ProjectStatus.ACTIVE:
        return StrategicUpdate(
            projects_add_or_update=[suspend_record(project, tick)],
            current_project_id_set="",
            current_objective_id_set="",
        )
    return None


def _suspension_for(entity: "EntityState", struck: Optional[int], hostiles: List["EntityState"], tick: int) -> Optional[StrategicUpdate]:
    """The suspension a won flight or strike brings (``_suspend_project_for_threat``): never of a retreat project, and none when the body struck is
    the one the project itself chose, nor of one whose objective is finished (it gives no direction; the goal pass ends it)."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None or same_kind(project, GoalKind.COMBAT_RETREAT) or (struck is not None and struck == chosen_target(entity)):
        return None
    if any(o.id == project.active_objective_id and not gives_direction(o) for o in project.objectives):
        return None
    return _suspend_project_for_threat(entity, hostiles, tick)


def _is_decided_task(task: "TaskComponent") -> bool:
    """True for a held task the brain's comparison issued: a swing, a meal, a move at or away from a body, or the walk that won over them."""
    payload = task.payload
    if payload.get("action") in ("ATTACK", "SKILL", "EAT") or ENDED_ACTION_KEY in payload:  # an ended action's mark is emptied by the next decision
        return True
    reason = payload.get("reason")
    return task.work_kind == "ENTITY_MOVE" and (payload.get("target_id") is not None or reason in ("KEEP_DISTANCE", CARRY_ON_DECIDED, STEP_OFF_DOOR) or reason in MovementCandidateSelector.FLIGHT_REASONS)


def _leave(entity: "EntityState", update: EntityUpdate, tick: int, action: Optional[HeldAction] = None, subject: Optional[IntentSubject] = None) -> EntityUpdate:
    """The one exit of every decision after the legality guard: it sets or clears the held intent, and an update that issues no task ends a held
    one of the four actions with an explicit idle task (sticky task law, ``docs/engine/kernel.md``)."""
    task = update.task
    if (task is None or task.work_kind_set is None) and _is_decided_task(entity.task):
        idle = replace(task or TaskUpdate(), work_kind_set="ENTITY_ACT", payload_set={})
        update = replace(update, task=idle, navigation=update.navigation or NavigationUpdate(target_clear=True))
    return with_intent(entity, update, action, subject, tick)


def _out_of_the_door(state: "AuthoritativeState", entity: "EntityState") -> Optional[EntityUpdate]:
    """What a body on a door tile does before it takes up food or gear of its bag: the step to a free tile, or None when it may begin where it is.
    The walk is a held move: it replaces the act in hand or the request for one (a busy body does not walk), and no plan re-points it before it arrives."""
    aside = walk_off_the_door(state, entity)
    if aside is None or aside.navigation is None:
        return None
    payload = {"target_position": aside.navigation.target_set, "reason": STEP_OFF_DOOR}
    aside = replace(aside, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set=payload))
    return _leave(entity, note_reflex(state, entity, ReflexId.STEP_ASIDE, (ReflexInput("tile_found", True, None, None),), aside), state.tick)


def _eat(state: "AuthoritativeState", entity: "EntityState", meal: Meal) -> EntityUpdate:
    """A won, or unopposed, eat-here: the meal's update, traced and held. Carried food is eaten off a door tile; a meal at a corpse or the inn is eaten where it is."""
    subject, update = meal
    if subject.kind is SubjectKind.ITEM and (aside := _out_of_the_door(state, entity)) is not None:
        return aside
    reflex = {SubjectKind.ITEM: ReflexId.EAT_CARRIED, SubjectKind.CORPSE: ReflexId.EAT_AT_CORPSE}.get(subject.kind, ReflexId.OBJECTIVE_STEP)
    noted = note_reflex(state, entity, reflex, (ReflexInput("hunger", entity.biological.hunger, None, None),), update)
    return _leave(entity, noted, state.tick, HeldAction.EAT_HERE, subject)


def _act_at_hand(state: "AuthoritativeState", entity: "EntityState", meal: Optional[Meal]) -> Optional[EntityUpdate]:
    """What a body with nothing to compare does with what it has on it: eat first, else put on carried gear."""
    if meal is not None:
        return _eat(state, entity, meal)
    wear = gear_at_hand(state, entity)
    if wear is None:
        return None
    if (aside := _out_of_the_door(state, entity)) is not None:
        return aside
    return _leave(entity, note_reflex(state, entity, ReflexId.EQUIP_CARRIED, (), wear), state.tick)


def _holds_act_task(entity: "EntityState") -> bool:
    """A running action (gathering, a shift), or a request for one: carry on leaves it as it is."""
    return entity.action is not None or (entity.task.work_kind == "ENTITY_ACT" and entity.task.payload.get("action") in ACTION_REQUESTS)


def _carried_on(entity: "EntityState", update: EntityUpdate, under_danger: bool, tick: int) -> EntityUpdate:
    """A carry-on step as it may be taken: never an attack or a skill, and no meal under danger (those are the comparison's). A meal it does take
    is held as eating here."""
    payload = (update.task.payload_set if update.task is not None else None) or {}
    action = payload.get("action")
    if action in ("ATTACK", "SKILL") or (under_danger and action == "EAT"):
        return _leave(entity, EntityUpdate(entity_id=entity.id, strategic=update.strategic), tick)
    if action != "EAT":
        return _leave(entity, update, tick)
    kind, key = (SubjectKind.CORPSE, "corpse_id") if "corpse_id" in payload else (SubjectKind.PLACE, "target_id")
    subject = IntentSubject(kind, (payload[key],)) if key in payload else None
    return _leave(entity, update, tick, HeldAction.EAT_HERE, subject)


def _meal_under_way(entity: "EntityState", record: "ActionRecord") -> Proposal:
    """The running meal as a thing to do: it asks for exactly its record, so it gets the head start, and it bids at least the floor, whatever the hunger left."""
    kind = {TargetSort.CORPSE: SubjectKind.CORPSE, TargetSort.BUILDING: SubjectKind.PLACE}.get(record.target.sort)
    subject = IntentSubject(SubjectKind.ITEM, (record.what,)) if kind is None else IntentSubject(kind, (record.target.number,))
    proposal = eat_here_proposal(entity, subject)
    return replace(proposal, bid=max(proposal.bid, decision_settings().floor), request=request_of(record))


def _ready_proposals(entity: "EntityState", reading: DangerReading, at_hand: Optional[Meal], arrived: Optional[Meal]) -> Tuple[List[Proposal], Optional[Meal]]:
    """The caller's proposals (eat here, carry on) and the meal the eat-here one stands for. Food at hand comes first. Carry on is not offered
    beside a bid for the meal the hunger project has arrived at: eating is that project's next step."""
    others: List[Proposal] = []
    if entity.action is not None and eating(entity):  # the meal under way is the only meal on offer, and going on with it leaves the task alone
        return [_meal_under_way(entity, entity.action)], None
    meal = at_hand or arrived
    if meal is not None:
        others.append(eat_here_proposal(entity, meal[0]))
    arrived_bids = arrived is not None and eat_here_proposal(entity, arrived[0]).bid >= decision_settings().floor
    carry = None if arrived_bids else carry_on_proposal(entity, reading)
    if carry is not None:
        others.append(carry)
    return others, meal


def _idle(state: "AuthoritativeState", entity: "EntityState", stands: bool) -> EntityUpdate:
    """The decision to idle: a body on a door tile steps aside unless it ``stands`` (a guard on its post, a body that weighs a danger); any other stays where it is."""
    aside = None if stands else step_aside_update(state, entity, _is_decided_task(entity.task))
    if aside is None:
        return _leave(entity, EntityUpdate(entity_id=entity.id), state.tick)
    return _leave(entity, note_reflex(state, entity, ReflexId.STEP_ASIDE, (ReflexInput("tile_found", aside.navigation is not None, None, None),), aside), state.tick)


class TacticalDecisionSystem:
    """
    Authoritative logic for bounded local tactical decisions.
    Logic ID: 123
    Responsible for target selection, engagement commitment, and anti-stalemate.
    VERIFIED v2: TacticalDecisionSystem

    SYSTEM BOUNDARIES:
    - Tactical Decision strictly consumes the selected strategic state
      (`entity.strategic.current_project_id` and the active project/objective).
    - It does not mutate or make parallel strategic decisions, maintaining the
      Strategic Pass as the single source of truth for planning.
    """

    @staticmethod
    @notes_flight_end
    def evaluate_entity_intent(
        state: AuthoritativeState,
        entity: EntityState,
        neighbors: Optional[List[EntityState]] = None,
        region_trauma: Optional[float] = None
    ) -> EntityUpdate:
        """
        Determines the next tactical intent for an entity.
        Bounded to local visibility and immediate combat state.
        Optimized v2.5: Accepts pre-calculated neighbours from cognition domain; ``region_trauma`` is not read here (the danger reading takes its own).
        A choice that ends a held flight well notes it in the same update (``notes_flight_end``).
        """

        # 0. Global Legality Guard
        # Optimized v2.5: verify_action_legality now uses DomainView cache
        legal, reason = LegalityServiceV2.verify_action_legality(entity, "TACTICAL_EVAL", state)
        if not legal:
            return EntityUpdate(entity_id=entity.id)

        if must_collapse(entity.biological.sleep_debt):  # decision 41: a subject past the collapse line falls asleep where it stands
            return _leave(entity, note_reflex(state, entity, ReflexId.COLLAPSE, (ReflexInput("sleep_debt", entity.biological.sleep_debt, COLLAPSE_LINE, ">="),), collapse_update(entity)), state.tick)

        if neighbors is None:
             from src.engine.perceived_neighbours import perceived_neighbours
             neighbors = perceived_neighbours(entity, state, 10.0)

        # 1. One danger reading per turn: every weighing of danger below, and the decision itself, reads this one.
        reading = read_danger(entity, state)
        under_danger = reading.total > 0
        leash = leash_return_update(entity, state.tick)  # Section 8: Mob Leashing (GAP-T08)
        if leash is not None and not under_danger and not eating(entity):  # at no danger the leash stays ahead of a meal not begun and of a chosen fight
            return _leave(entity, note_reflex(state, entity, ReflexId.LEASH_RETURN, (), leash), state.tick)
        due = comparison_due(entity, reading)
        compare = due or entity.action is not None  # a woken busy body weighs going on against the rest, danger or not
        at_hand = meal_to_begin(state, entity, food_at_hand(state, entity))
        if not compare and (done := _act_at_hand(state, entity, at_hand)) is not None:
            return done

        _src_identity_source = source_identity(entity)[1]
        group = state.groups.get(entity.identity.group_id) if entity.identity.group_id is not None else None
        ally_attackers = reported_ally_attackers(entity, state)
        def target_score(h: EntityState) -> Tuple[int, int, int, float, float, float, int]:
            dist = abs(h.navigation.position[0] - entity.navigation.position[0]) + abs(h.navigation.position[1] - entity.navigation.position[1])

            # Domain 7 Hardening: Trust-based focus fire bias
            group_bias = 1.0
            if group and group.shared_target_id == h.id:
                trust = regard_share_in(entity, group.leader_id)
                
                # Trust mapping:
                # If trust is < 0.2, bias is 1.0 (neutral, ignoring leader).
                # If trust is high, bias is lower (higher priority).
                if trust >= 0.2:
                    group_bias = 1.0 - trust
                    
                    # VANGUARDS are more likely to focus on the group target.
                    if entity.combat.tactical_role == "VANGUARD":
                        group_bias *= 0.5
                
            # CONFLICT-04: a fighter stands its ground, so an adjacent hostile outranks a farther one.
            not_adjacent = 0 if LegalityServiceV2.is_adjacent(entity.navigation.position, h.navigation.position) else 1
            # TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET: a hostile that hit this entity within the window, or swings at it, outranks the group's shared target (D-13)
            not_attacking_me = 0 if attacking_me(h, entity, state.tick) else 1
            # after self-defence: the known attacker of an ally the entity holds a danger report on
            return (not_adjacent, not_attacking_me, int(h.id not in ally_attackers), group_bias, h.combat.hp / max(1, h.combat.max_hp), dist, h.id)

        # 2. The comparison: flight or keeping away, the strike, eating here and carrying on, chosen once.
        target, strike_bid = None, 0.0
        if compare:
            others, meal = _ready_proposals(entity, reading, at_hand, meal_to_begin(state, entity, arrived_meal(state, entity, TacticalDecisionSystem._resolve_target_position)))
            decision = decide(entity, state, reading, others, target_score)
            note_comparison(lambda: comparison_row(entity.id, state.tick, decision))
            winner = decision.choice.winner
            action = None if winner is None else winner.proposal.action
            if action is HeldAction.EAT_HERE and meal is not None:
                return _eat(state, entity, meal)
            if winner is not None and action is HeldAction.EAT_HERE and eating(entity):
                return _leave(entity, EntityUpdate(entity_id=entity.id), state.tick, action, winner.proposal.subject)
            if winner is not None and (action is HeldAction.FLEE or action is HeldAction.KEEP_AWAY):
                fled = [t.body for t in decision.reading.threats if t.standing is not ThreatStanding.IN_VIEW]
                flees = action is HeldAction.FLEE
                move_reason, reflex = ("FLEE_THREAT", ReflexId.FLEE_THREAT) if flees else ("KEEP_DISTANCE", ReflexId.KEEP_DISTANCE)
                suspension = _suspension_for(entity, None, fled, state.tick) if flees else None
                move = with_haste(flight_from(state, entity, fled, move_reason, suspension), winner.proposal.bid if flees else 0.0)  # a won flight is worth its bid; keeping away walks
                return _leave(entity, note_reflex(state, entity, reflex, (ReflexInput("danger", decision.reading.total, None, None),), move), state.tick, action, winner.proposal.subject)
            if winner is not None and action is HeldAction.STRIKE:
                target, strike_bid = decision.target, winner.proposal.bid
            elif _holds_act_task(entity) and (winner is not None or may_carry_on(entity, reading)):
                return _leave(entity, EntityUpdate(entity_id=entity.id), state.tick)  # carrying on is going on with the act in hand
            elif winner is None and not may_carry_on(entity, reading):
                return _leave(entity, EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(target_clear=True)), state.tick)

        # 3. Carry on: the leash, rest in place, the objective step, then the group's own steps.
        if target is None:
            weighed = [t.body.id for t in reading.threats] if due else None
            if leash is not None:
                return _leave(entity, note_reflex(state, entity, ReflexId.LEASH_RETURN, (), leash), state.tick)
            hostiles = classify_neighbours(entity, neighbors, source_identity(entity), state).hostiles
            if (rest := rest_in_place_update(state, entity, hostiles)) is not None:
                return _leave(entity, note_reflex(state, entity, ReflexId.REST_IN_PLACE, (ReflexInput("sleep_debt", entity.biological.sleep_debt, SLEEP_DEBT.wake_line, ">="),), rest), state.tick)
            if (objective_update := pursue_objective(state, entity, neighbors, TacticalDecisionSystem._resolve_target_position, hostiles)) is not None:
                if weighed is not None:
                    objective_update = MovementCandidateSelector.as_decided_walk(entity, objective_update, weighed)
                return _carried_on(entity, note_reflex(state, entity, ReflexId.OBJECTIVE_STEP, (), objective_update), under_danger, state.tick)

            # 4.1 Role-Based Obligation (Phase 7)
            on_post = False  # a guard standing where it guards from is not idle
            if group:
                leader = state.entities.get(group.leader_id)
                if leader and leader.combat.alive:
                    role = group.roles.get(entity.id)
                    # If leader is interacting with something, hirelings should guard/support
                    if gathering(leader) or (leader.task.work_kind == "ENTITY_ACT" and leader.task.payload.get("action") == "INTERACT"):
                        if role in ("VANGUARD", "PROTECTOR"):
                            # Guard position near leader
                            guard_pos = PositioningService.find_guard_position(entity, leader, None, state)
                            purpose = purpose_of(entity, None, MovementMode.GUARD)
                            on_post = guard_pos == entity.navigation.position
                            if guard_pos != entity.navigation.position and propose_target(entity, guard_pos, state.tick, purpose) is not None:
                                return _leave(entity, note_reflex(state, entity, ReflexId.CONTRACT_OBLIGATION_GUARD, (ReflexInput("leader_id", leader.id, None, None), ReflexInput("role", role, None, None)), EntityUpdate(
                                    entity_id=entity.id,
                                    navigation=NavigationUpdate(target_set=guard_pos, movement_mode_set=MovementMode.GUARD, target_purpose_set=purpose, target_gated_set=True),
                                    task=TaskUpdate(
                                        work_kind_set="ENTITY_MOVE",
                                        payload_set={"target_position": guard_pos, "reason": "CONTRACT_OBLIGATION_GUARD", "target_id": leader.id}
                                    )
                                )), state.tick)

            # 4.2 Cohesion Check: If too far from group anchor, prioritize regrouping
            if group:
                dx = entity.navigation.position[0] - group.anchor[0]
                dy = entity.navigation.position[1] - group.anchor[1]
                dist_sq = dx*dx + dy*dy
                purpose = purpose_of(entity, None, MovementMode.REGROUP)
                if dist_sq > group.cohesion_radius**2 and not harms_more_than_here(state, entity, PositioningService.closing_up_point(entity, group.anchor, group.cohesion_radius)) and propose_target(entity, group.anchor, state.tick, purpose) is not None:
                    return _leave(entity, note_reflex(state, entity, ReflexId.REGROUP, (ReflexInput("dist_sq_to_anchor", dist_sq, group.cohesion_radius**2, ">"),), EntityUpdate(
                        entity_id=entity.id,
                        navigation=NavigationUpdate(target_set=group.anchor, movement_mode_set=MovementMode.REGROUP, target_purpose_set=purpose, target_gated_set=True),
                        task=TaskUpdate(
                            work_kind_set="ENTITY_MOVE",
                            payload_set={"target_position": group.anchor, "reason": "REGROUP", "arrival_radius": group.cohesion_radius}
                        )
                    )), state.tick)

            return _idle(state, entity, on_post or due)

        # 4. The strike's way of being carried out. Nothing below picks another body or another action.
        in_play = [t.body for t in reading.threats if t.standing is not ThreatStanding.IN_VIEW and t.body.id != target.id]
        hostiles = [target, *in_play]
        strat_up = _suspension_for(entity, target.id, hostiles, state.tick)
        strike = partial(_leave, entity, tick=state.tick, action=HeldAction.STRIKE, subject=IntentSubject(SubjectKind.BODY, (target.id,)))

        # 5. Decision: Attack vs Positioning (Kiting/Closing)
        dist_to_target = abs(target.navigation.position[0] - entity.navigation.position[0]) + abs(target.navigation.position[1] - entity.navigation.position[1])
        
        # 4. Anti-Stalemate (GAP-T05)
        # Logic ID: COMB-270 (Target stickiness prevents unrealistic full retarget every tick)
        # Logic ID: COMB-271 (Target stickiness can break when target invalid/dead/out of range)
        # Logic ID: COMB-274 (Anti-stalemate handles chase loops)
        # Logic ID: COMB-275 (Anti-stalemate handles kite loops)
        # Logic ID: COMB-276 (Anti-stalemate handles repeated step-back loops)
        recent_positions = list(entity.task.payload.get("recent_positions", []))
        curr_pos = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
        # 2.361: decisions since the chase last got nearer than ever; going back and forth (A-B-A-B) counts more
        approach = approach_now(state, entity, target, came_back=curr_pos in recent_positions)
        recent_positions = ([curr_pos] + recent_positions)[:4]

        # CONFLICT-04: a pair trading blows is not a stalemate; the breaker is for chases and kites.
        fighting_adjacent = LegalityServiceV2.is_adjacent(entity.navigation.position, target.navigation.position)

        no_gain_limit = pursuit_settings().stalemate_no_gain_limit
        if approach.no_gain > no_gain_limit and not fighting_adjacent:
             # Logic ID: COMB-277 (Anti-stalemate does not force illegal movement)
             purpose = purpose_of(entity, None, MovementMode.WANDER)
             wander_dest = _open_or_none(entity, wander_destination(state, entity), state.tick, purpose)
             wander_to = _destination_or_hold(entity, wander_dest)
             stored_for, gated = _purpose_and_gated(entity, wander_dest, purpose, MovementMode.WANDER)
             return strike(note_reflex(state, entity, ReflexId.STALEMATE_BREAK, (ReflexInput("no_gain", approach.no_gain, no_gain_limit, ">"),), stalemate_break_update(entity, strat_up, wander_to, stored_for, gated)))

        # 2.270: an approach that does not close is weighed: press on (below) or let the quarry come
        if (wait := await_quarry_update(state, entity, target, strat_up)) is not None:
            return strike(wait)

        # Tactical Role Logic
        role = entity.combat.tactical_role
        style = entity.combat.action_style

        # 5.1 Cover Seeking and Low HP Retreat (Task 4.2/4.3)
        # Ranged threats trigger cover seeking for Skirmishers or wounded entities
        # Logic ID: COMB-268 (Low HP affects tactical choice)
        hp_percent = entity.combat.hp / max(1, entity.combat.max_hp)
        wound_distress = _wound_distress(entity.combat.wounds)
        scar_distress = _scar_distress(entity.combat.scars)
        scar_hp_bump = min(
            SCAR_DISTRESS_HP_THRESHOLD_BUMP_CAP,
            scar_distress * SCAR_DISTRESS_HP_THRESHOLD_BUMP_PER_POINT,
        )
        if (
            role == "SKIRMISHER"
            or hp_percent < (0.4 + scar_hp_bump)
            or wound_distress >= WOUND_DISTRESS_COVER_THRESHOLD
        ):
             # Logic ID: COMB-269 (Threat level affects tactical choice)
             ranged_threats = [h for h in hostiles if h.combat.range > 2]
             if ranged_threats:
                 cover_pos = PositioningService.find_nearest_cover(entity, ranged_threats[0], state, allows=lambda tile: not harms_more_than_here(state, entity, tile))
                 purpose = purpose_of(entity, None, MovementMode.REPOSITION)
                 if cover_pos and cover_pos != entity.navigation.position and propose_target(entity, cover_pos, state.tick, purpose) is not None:
                     return strike(note_reflex(state, entity, ReflexId.SEEK_COVER, (ReflexInput("hp_percent", hp_percent, 0.4 + scar_hp_bump, "<"), ReflexInput("wound_distress", wound_distress, WOUND_DISTRESS_COVER_THRESHOLD, ">=")), EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=cover_pos, movement_mode_set=MovementMode.REPOSITION, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": cover_pos, "reason": "SEEK_COVER", "target_id": ranged_threats[0].id}
                         )
                     )))

        # 5.2 Bracketing Logic (Task 4.3)
        if role == "VANGUARD" and group:
             # Find ally in same group also targeting this target
             ally_ids = [eid for eid in group.member_ids if eid != entity.id]
             allies = [state.entities[eid] for eid in ally_ids if eid in state.entities]
             targeting_ally = next((a for a in allies if foe_of(a) == target.id), None)
             
             if targeting_ally:
                 bracket_pos = PositioningService.get_bracketing_position(entity, targeting_ally, target)
                 is_walkable, _ = LegalityServiceV2.verify_occupancy(bracket_pos, state, ignore_entity_id=entity.id)
                 purpose = purpose_of(entity, None, MovementMode.REPOSITION)
                 if is_walkable and bracket_pos != entity.navigation.position and not harms_more_than_here(state, entity, bracket_pos) and propose_target(entity, bracket_pos, state.tick, purpose) is not None:
                     return strike(note_reflex(state, entity, ReflexId.BRACKETING, (ReflexInput("targeting_ally_id", targeting_ally.id, None, None),), remember_approach(EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=bracket_pos, movement_mode_set=MovementMode.REPOSITION, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": bracket_pos, "reason": "BRACKETING", "target_id": target.id}
                         )
                     ), approach)))

        # 5.3 Guarding Logic (Task 4.1 / 6.5)
        # PROTECTOR role prioritizes wounded allies over direct combat
        if group and role == "PROTECTOR":
             ally_ids = [eid for eid in group.member_ids if eid != entity.id]
             allies = [state.entities[eid] for eid in ally_ids if eid in state.entities]
             
             # Priority 1: Guard Leader if they are interacting, low HP, or wound/scar-distressed
             leader = state.entities.get(group.leader_id)
             wounded_ally = None
             if leader and leader.id != entity.id:
                  hp_ratio = leader.combat.hp / max(1, leader.combat.max_hp)
                  leader_distress = _combined_wound_scar_distress(leader.combat.wounds, leader.combat.scars)
                  if (
                      leader.action is not None  # the leader stands and works
                      or hp_ratio < 0.8
                      or leader_distress >= PROTECTOR_GUARD_DISTRESS_THRESHOLD
                  ):
                       wounded_ally = leader

             # Priority 2: Guard any other wounded or wound/scar-distressed ally
             if not wounded_ally:
                  wounded_ally = next(
                      (
                          a for a in allies
                          if a.combat.hp / max(1, a.combat.max_hp) < 0.7
                          or _combined_wound_scar_distress(a.combat.wounds, a.combat.scars) >= PROTECTOR_GUARD_DISTRESS_THRESHOLD
                      ),
                      None,
                  )
             
             if wounded_ally:
                  guard_pos = PositioningService.find_guard_position(entity, wounded_ally, target, state)
                  purpose = purpose_of(entity, None, MovementMode.GUARD)
                  if guard_pos != entity.navigation.position and propose_target(entity, guard_pos, state.tick, purpose) is not None:
                      return strike(note_reflex(state, entity, ReflexId.GUARDING_ALLY, (ReflexInput("ally_id", wounded_ally.id, None, None),), EntityUpdate(
                          entity_id=entity.id,
                          navigation=NavigationUpdate(target_set=guard_pos, movement_mode_set=MovementMode.GUARD, target_purpose_set=purpose, target_gated_set=True),
                          task=TaskUpdate(
                              work_kind_set="ENTITY_MOVE",
                              payload_set={"target_position": guard_pos, "reason": "GUARDING_ALLY", "target_id": wounded_ally.id}
                          )
                      )))

        # 5.4 Intercept Logic (Task 4.1)
        if dist_to_target > 3 and target.navigation.target:
             intercept_pos = PositioningService.find_intercept_position(entity, target, state)
             purpose = purpose_of(entity, None, MovementMode.INTERCEPT)
             if intercept_pos != target.navigation.position and not harms_more_than_here(state, entity, intercept_pos) and propose_target(entity, intercept_pos, state.tick, purpose) is not None:
                 return strike(note_reflex(state, entity, ReflexId.INTERCEPTING, (ReflexInput("dist_to_target", dist_to_target, 3, ">"),), hasten_chase(entity, target, state.tick, strike_bid, remember_approach(EntityUpdate(
                     entity_id=entity.id,
                     navigation=NavigationUpdate(target_set=intercept_pos, movement_mode_set=MovementMode.INTERCEPT, target_purpose_set=purpose, target_gated_set=True),
                     task=TaskUpdate(
                         work_kind_set="ENTITY_MOVE",
                         payload_set={"target_position": intercept_pos, "reason": "INTERCEPTING", "target_id": target.id}
                     )
                 ), approach))))

        if role == "VANGUARD" and dist_to_target <= 5:
             chokepoints = PositioningService.identify_chokepoints(entity, state)
             curr_pos = (float(int(entity.navigation.position[0])), float(int(entity.navigation.position[1])))
             if curr_pos in chokepoints:
                  # Already at chokepoint: HOLD if target is still relatively close
                  if dist_to_target > entity.combat.range:
                       return strike(note_reflex(state, entity, ReflexId.HOLD_CHOKEPOINT, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, ">"),), EntityUpdate(
                           entity_id=entity.id,
                           navigation=NavigationUpdate(movement_mode_set=MovementMode.HOLD, target_clear=True),
                           task=TaskUpdate(
                               work_kind_set="ENTITY_ACT",
                               payload_set={"action": "HOLD", "reason": "HOLD_CHOKEPOINT", "target_id": target.id}
                           )
                       )))

        if role == "SKIRMISHER" and dist_to_target < entity.combat.range:
            # Kiting: Move away from target
            dx = entity.navigation.position[0] - target.navigation.position[0]
            dy = entity.navigation.position[1] - target.navigation.position[1]
            
            # ActionStyle Impact: Aggressive skirmishers kite less, Evasive kite MORE
            kite_dist = 2 if style == ActionStyle.AGGRESSIVE else 6 if style == ActionStyle.EVASIVE else 4
            
            # Role-Based Kiting Enhancement (Task 6.5)
            if role == "SKIRMISHER":
                kite_dist += 2
            
            # Domain 7 Hardening: Kite towards group anchor if possible
            base_kite_pos = (entity.navigation.position[0] + (dx * kite_dist), entity.navigation.position[1] + (dy * kite_dist))
            if group:
                # Weighted average: 70% away from target, 30% towards group anchor
                anchor_dx = group.anchor[0] - entity.navigation.position[0]
                anchor_dy = group.anchor[1] - entity.navigation.position[1]
                kite_pos = (
                    base_kite_pos[0] * 0.7 + (entity.navigation.position[0] + anchor_dx) * 0.3,
                    base_kite_pos[1] * 0.7 + (entity.navigation.position[1] + anchor_dy) * 0.3
                )
            else:
                kite_pos = base_kite_pos
            
            # Verify kite position is walkable (Phase E5.2)
            kite_legal, _ = LegalityServiceV2.verify_occupancy(kite_pos, state, ignore_entity_id=entity.id)
            kite_purpose = purpose_of(entity, None, MovementMode.RETREAT)
            if not kite_legal:
                 # If kiting destination is blocked, fallback to pursuit (F2 v2.2a class C: a suppressed pursuit tile means the branch does not fire)
                 purpose = purpose_of(entity, None, MovementMode.PURSUE)
                 if propose_target(entity, target.navigation.position, state.tick, purpose) is not None:
                     return strike(note_reflex(state, entity, ReflexId.PURSUIT_BLOCKED_KITE, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<"), ReflexInput("kite_tile_walkable", False, None, None)), EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=target.navigation.position, movement_mode_set=MovementMode.PURSUE, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": target.navigation.position, "reason": "PURSUIT_BLOCKED_KITE", "target_id": target.id}
                         )
                     )))
            elif propose_target(entity, kite_pos, state.tick, kite_purpose) is not None:  # class C: a suppressed kite tile means the branch does not fire
                return strike(note_reflex(state, entity, ReflexId.KITING, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<"), ReflexInput("kite_dist", kite_dist, None, None)), EntityUpdate(
                    entity_id=entity.id,
                    navigation=NavigationUpdate(target_set=kite_pos, movement_mode_set=MovementMode.RETREAT, target_purpose_set=kite_purpose, target_gated_set=True),
                    task=TaskUpdate(
                        work_kind_set="ENTITY_MOVE",
                        payload_set={"target_position": kite_pos, "reason": "KITING", "target_id": target.id}
                    )
                )))

        # (Removed, TCK-20260809-TACTICAL-DEAD-ACTIONSTYLE-SUBBRANCHES: this block previously
        # computed an ActionStyle-biased `attack_range` local variable -- AGGRESSIVE +1,
        # EVASIVE a bare `pass` stub with no real reposition logic -- but legality is decided
        # by the real, un-biased reach of the blow, and nothing read this variable. Confirmed dead code,
        # not a design decision. Re-implementing it "for real" would require feeding an
        # ActionStyle-biased range into that legality computation -- the exact
        # combat-legality decision point this same session's earlier tickets
        # (TCK-20260809-COMBAT-ATTACK-LEGALITY-ALWAYS-FALSE-INVESTIGATION,
        # TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-DECOUPLE) spent significant real,
        # corpus-verified effort hardening (0% -> 28.5%/36.6% real legal rate). Removed rather
        # than risk regressing that freshly-verified path for a speculative game-feel effect with
        # no confirmed requirement.

        # 5.5 The blow, chosen before every blow (engine/blow_choice.py), then the one legality question for it (Logic ID: COMB-254)
        # Logic ID: COMB-264 (Skill range affects tactical choice)
        # Logic ID: COMB-265 (Skill cost affects tactical choice)
        # Logic ID: COMB-266 (Readiness/cooldown affects tactical choice)
        # Logic ID: COMB-267 (Exhaustion affects tactical choice)
        blow = choose_blow(state, entity, target)
        if blow is not None and LegalityServiceV2.verify_attack_legality(entity, target, state, reach=blow.reach)[0]:
            # Final Action Emission
            if blow.skill is not None:
                chosen_skill_id = blow.skill.id
                return strike(note_reflex(state, entity, ReflexId.SKILL_ENGAGE, (ReflexInput("skill_id", chosen_skill_id, None, None), ReflexInput("dist_to_target", dist_to_target, None, None)), EntityUpdate(
                    entity_id=entity.id,
                    strategic=strat_up,
                    navigation=NavigationUpdate(target_clear=True),
                    task=TaskUpdate(
                        work_kind_set="ENTITY_ACT",
                        payload_set={
                            "action": "SKILL",
                            "skill_id": chosen_skill_id,
                            "target_id": target.id,
                            "recent_positions": recent_positions,
                            "target_identity_source": _src_identity_source,
                        }
                    )
                )))

            # Default: Basic Attack
            return strike(note_reflex(state, entity, ReflexId.ATTACK_ENGAGE, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<="),), EntityUpdate(
                entity_id=entity.id,
                strategic=strat_up,
                navigation=NavigationUpdate(target_clear=True),
                task=TaskUpdate(
                    work_kind_set="ENTITY_ACT",
                    payload_set={
                        "action": "ATTACK",
                        "target_id": target.id,
                        "recent_positions": recent_positions,
                        "target_identity_source": _src_identity_source,
                    }
                )
            )))
        else:
            # CONFLICT-04: between blows the fighter holds (a queued swing), it does not step.
            held = held_swing_update(
                state, entity, target, strat_up,
                {"recent_positions": recent_positions,
                 "target_identity_source": _src_identity_source, **(blow.order() if blow else {})})
            if held is not None:
                return strike(note_reflex(state, entity, ReflexId.HOLD_BETWEEN_BLOWS, (ReflexInput("readiness", entity.combat.readiness, full_readiness(), "<"),), held))
            # Pursuit
            target_pos = target.navigation.position
            
            # Domain 7 Hardening: Vanguard charge limit
            if role == "VANGUARD" and group:
                dx = target.navigation.position[0] - group.anchor[0]
                dy = target.navigation.position[1] - group.anchor[1]
                dist_from_anchor = (dx*dx + dy*dy)**0.5
                if dist_from_anchor > group.cohesion_radius * 1.5:
                    # Too far from group: only move to the edge of the cohesion zone
                    scale = (group.cohesion_radius * 1.5) / dist_from_anchor
                    target_pos = (group.anchor[0] + dx * scale, group.anchor[1] + dy * scale)

            purpose = purpose_of(entity, None, MovementMode.PURSUE)
            if propose_target(entity, target_pos, state.tick, purpose) is None:  # F2 v2.2a class C: the pursuit tile is suppressed and no branch follows, so the subject stands (idle, as a held swing does)
                return strike(note_reflex(state, entity, ReflexId.PURSUIT, (ReflexInput("pursuit_tile_suppressed", True, None, None),), EntityUpdate(entity_id=entity.id, strategic=strat_up)))
            return strike(note_reflex(state, entity, ReflexId.PURSUIT, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, ">"),), hasten_chase(entity, target, state.tick, strike_bid, remember_approach(EntityUpdate(
                entity_id=entity.id,
                strategic=strat_up,
                navigation=NavigationUpdate(target_set=target_pos, movement_mode_set=MovementMode.PURSUE, target_purpose_set=purpose, target_gated_set=True),
                task=TaskUpdate(
                    work_kind_set="ENTITY_MOVE",
                    payload_set={
                        "target_position": target_pos,
                        "target_id": target.id,
                        "recent_positions": recent_positions,
                        "target_identity_source": _src_identity_source,
                    }
                )
            ), approach))))

    @staticmethod
    def _resolve_target_position(
        state: AuthoritativeState, obj: "ObjectiveState"
    ) -> Tuple[Optional[Tuple[float, float]], Optional[int], Optional[int]]:
        """
        Resolve an objective's `target` (an int-castable resource-node/building id,
        or a stringified coordinate tuple) into a concrete world position.

        Caller must guard `obj.target` truthy before calling — `int(None)` raises
        TypeError, which is deliberately left uncaught here to keep this a byte-
        identical extraction of the pre-existing REACH_LOCATION inline logic.

        `obj.target_position` fallback (TCK-20260807-TOWN-RETURN-TARGET-RESOLUTION-BUG):
        some scorers (`TownScorer`, `RecoverScorer`, `ResolveBlockerScorer`) set `target_id` to a
        non-int-castable, non-coordinate string (e.g. `"town_center"`, `"rest_here"`) that this function can
        never parse into a position, even though the objective's own `target_position` field
        already carries the real, correct position (set from the same `GoalScore.target_pos` at
        objective-creation time — see `evaluate_strategic_intent()`'s `ObjectiveState(...)`
        construction). When the int/tuple parse above yields no position, fall back to it. This
        is additive only: for the currently-working int-castable paths (`HarvestScorer`/
        `EatScorer`/`SleepScorer`/`GuildNeedScorer`), the parse above always succeeds first, so
        `node_id`/`building_id` (needed for the INTERACT/EAT/REST arrival-dispatch branches) are
        still populated exactly as before — this fallback only activates when they'd otherwise
        stay `None` anyway. Mirrors `StrategicIntelligenceSystem._resolve_active_objective()`'s
        own "detour" case, which already prefers `target_position` this same way.
        """
        # Typed entity target: the position is the live entity's, never a node/building looked up by an
        # int-cast of the entity id (which could collide with a node or building id) and never the
        # `target_position` snapshot frozen at goal-win time. A dead or missing entity has no position;
        # the strategic pass ends the objective (StrategicIntelligenceSystem entity-target termination).
        if getattr(obj, "target_entity_id", None) is not None:
            target_entity = state.entities.get(obj.target_entity_id)
            if target_entity is None or not target_entity.combat.alive:
                return None, None, None
            return target_entity.navigation.position, None, None

        target_pos = None
        node_id = None
        building_id = None
        try:
            candidate_id = int(obj.target)
            node = state.resource_nodes.get(candidate_id)
            if node:
                target_pos = node.position
                node_id = candidate_id
            else:
                # Not a resource node — check buildings (e.g. HUNGER→tavern, FATIGUE→inn)
                building = state.buildings.get(candidate_id)
                if building:
                    target_pos = building.position
                    building_id = candidate_id
        except ValueError:
            # Not an int, try coordinate tuple
            # Safe coordinate parse: "(x, y)" -> (float, float)
            try:
                import ast
                target_pos = ast.literal_eval(obj.target)
            except (ValueError, SyntaxError):
                target_pos = None
        if target_pos is None and getattr(obj, "target_position", None) is not None:
            target_pos = obj.target_position
        return target_pos, node_id, building_id
