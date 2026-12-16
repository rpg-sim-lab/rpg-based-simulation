# Compliance IDs: COMBAT-019, SOC-009
# Compliance IDs: COMB-013, COMB-014, COMB-015, COMB-016, COMB-209, COMB-210, COMB-215, COMB-254, COMB-255, COMB-263, COMB-264, COMB-265, COMB-267, COMB-268, COMB-269, COMB-270, COMB-271, COMB-274, COMB-275, COMB-276, COMB-277, STRAT-188
# Compliance IDs: COMB-014, COMB-015, COMB-016
from __future__ import annotations
from typing import TYPE_CHECKING, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

from src.core.updates import EntityUpdate, StrategicUpdate, TaskUpdate, NavigationUpdate
from src.engine.legality import LegalityServiceV2
from src.engine.positioning import PositioningService
from src.core.strategic import GoalKind, ProjectStatus, suspend_record
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose, purpose_of, ungated_purpose
from src.core.enums import ActionStyle, ReasonCode, EntityRole, Faction
from src.core.skills import SKILL_REGISTRY, SkillDefinition
from src.engine.rpg_depth import WoundService
from src.cognition.common_knowledge import combat_capability_against
from src.engine.tactical_destinations import retreat_destination, wander_destination
from src.strategy.destination_suppression import propose_target  # F2 v2.2 D2: the one proposal point of a place target
from src.engine.tactical_threat import CAUTIOUS_SAFETY_PRESSURE, attacked_me_recently, hostile_acts_on, need_yields, perceived_threats, present_threats, safety_retreat_warranted
from src.engine.need_pull import HUNGER_LINE, SLEEP_LINE, entity_hunger_is_pressing, entity_need_is_pressing
from src.engine.tactical_rest import in_place_survival_update
from src.engine.sleep_debt import COLLAPSE_LINE, collapse_update, must_collapse
from src.engine.tactical_approach import await_quarry_update, remember_approach
from src.engine.tactical_hold import held_swing_update, leash_return_update, notice_unengaged_hostile, stalemate_break_update
from src.core.calendar import is_night
from src.engine.appraisal import Relation, perceives
from src.engine.hostility import relation, source_identity
from src.engine.tactical_objective import pursue_objective
from src.engine.tactical_avoid import avoid_what_can_eat_me, classify_neighbours
from src.engine.tactical_flight_guard import FlightSite, flight_weighs_free_swing
from src.core.reflex_id import ReflexGate, ReflexId, ReflexInput
from src.engine.tactical_reflex import note_reflex, reflex_gate_of_reason

if TYPE_CHECKING:
    from src.core.state import EntityState, AuthoritativeState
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


def _held_target_in_view(state: "AuthoritativeState", entity: "EntityState", target_id: int) -> bool:
    """True when the held-task target exists and the entity still perceives it (the goal-hysteresis shortcut keeps it). A chase ends at the edge of what the pursuer
    knows, so a target it can no longer perceive is let go: ``perceives`` is the one eligibility rule (alive, neither body lodged, then the gate), the same as the decision's."""
    target = state.entities.get(target_id)
    return bool(target and perceives(entity, target, night=is_night(state.world_time), tick=state.tick))


def _panic_holds(entity: "EntityState", threats: List["EntityState"], tick: int) -> bool:
    """True when a panic retreat (and its freeze) stands: there are perceived threats, and no need outranks them. Past its consequence line (hunger 95, sleep debt 98)
    a need already takes health, so it is itself a present threat (SURV-07, row 83) and the panic yields to it unless a perceived hostile is ACTING on the subject, by
    an act and not a state (memo row 88). Below the line a panic flight stands as before."""
    if not threats:
        return False
    past_line = entity.biological.hunger >= HUNGER_LINE or entity.biological.sleep_debt >= SLEEP_LINE
    return not past_line or any(hostile_acts_on(h, entity, tick) for h in threats)


def _has_tactical_hostiles(entity: "EntityState", neighbors: List["EntityState"], night: bool = False, tick: Optional[int] = None) -> bool:
    """True when the tactical pass would count a perceived neighbour as a hostile (the list the engagement branch acts on), not merely a threat the subject's appraisal fears."""
    return bool(classify_neighbours(entity, neighbors, source_identity(entity), night, tick).hostiles)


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


def _serves_a_need(entity: "EntityState") -> bool:
    """True when the subject's current project is a hunger or fatigue project: the project whose objective is the way to meet the need."""
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    return project is not None and project.status == ProjectStatus.ACTIVE and project.kind in (GoalKind.HUNGER, GoalKind.FATIGUE)


def _need_way_is_not_a_hunt(entity: "EntityState") -> bool:
    """True when the subject has an active need project whose current objective does not name a living target (an inn, a shop, work, a forage node, a carcass,
    a bed): that walk is its way and a prey in sight does not take it off. A hunger project that names a living target IS the hunt and is not this."""
    if not _serves_a_need(entity):
        return False
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id or "")
    if project is None:
        return False
    objective = next((o for o in project.objectives if o.id == strat.current_objective_id), None)
    return objective is None or objective.target_entity_id is None


def _hunt_project_names_prey(entity: "EntityState", prey: List["EntityState"]) -> bool:
    """True when the subject's current need project (HUNGER or FATIGUE) names a living target that is in `prey`: the hunt itself, which a threat in sight does not suspend.
    A COMBAT_ENGAGE project is not a need project and keeps today's behaviour; a project naming X with prey Y also in view stays current for X."""
    if not _serves_a_need(entity):
        return False
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id or "")
    if project is None:
        return False
    objective = next((o for o in project.objectives if o.id == strat.current_objective_id), None)
    return objective is not None and objective.target_entity_id is not None and any(h.id == objective.target_entity_id for h in prey)


def _prey_in_sight(entity: "EntityState", hostiles: List["EntityState"], night: bool = False, tick: Optional[int] = None) -> List["EntityState"]:
    """The hostiles the subject regards as prey (`Relation.PREDATION`, the test `opening_steps._hunt_step` uses): the fight a pressing HUNGER does not stop."""
    return [h for h in hostiles if relation(entity, h, night=night, tick=tick) is Relation.PREDATION]


def _need_path_first(entity: "EntityState", hostiles: List["EntityState"], tick: int, night: bool = False) -> Tuple[bool, List["EntityState"]]:
    """SURV-07 LAW P: whether the need path runs ahead of everything that reacts to a hostile in sight, and the prey that makes the hunt the need's way.

    A need past its escalation onset gives way only to a hostile ACTING on the subject (`need_yields`). The hunt exemption (designer's ruling on LAW P): with HUNGER pressing and
    prey in sight, the fight with the prey is the need's way, unless the subject has an active need project whose objective names no living target (that walk stays on the
    need path). Exempt: the need path does not run first and the target is taken from the prey only. The one place this is computed: the panic freeze and the main order read it."""
    need_first = bool(hostiles) and entity_need_is_pressing(entity) and not need_yields(entity, hostiles, tick)
    hunt_prey = _prey_in_sight(entity, hostiles, night, tick) if need_first and entity_hunger_is_pressing(entity) and not _need_way_is_not_a_hunt(entity) else []
    return need_first and not hunt_prey, hunt_prey


def _panic_yields_to_need(entity: "EntityState", neighbors: List["EntityState"], tick: int, night: bool = False) -> bool:
    """A panic with no destination does not freeze against a pressing need while nothing acts on the subject and no prey is in sight (rpg-designer, scope 2(c)): the same
    `need_first` the main order computes, over the same tactical hostiles, so the yielded tick takes the need path and never falls through to engagement."""
    return _need_path_first(entity, classify_neighbours(entity, neighbors, source_identity(entity), night, tick).hostiles, tick, night)[0]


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


def pick_highest_power_skill(available_skills: List[SkillDefinition]) -> SkillDefinition:
    """Choice Bias (COMB-264/265): the highest-power skill; deterministic tie-break: power, then skill id.

    ``learned_skills`` is a set, so without the id key an equal-power tie would follow PYTHONHASHSEED.
    """
    return min(available_skills, key=lambda skill: (-skill.power, skill.id))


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
    def evaluate_entity_intent(
        state: AuthoritativeState,
        entity: EntityState,
        neighbors: Optional[List[EntityState]] = None,
        region_trauma: Optional[float] = None
    ) -> EntityUpdate:
        """
        Determines the next tactical intent for an entity.
        Bounded to local visibility and immediate combat state.
        Optimized v2.5: Accepts pre-calculated context from cognition domain.
        """

        # 0. Global Legality Guard
        # Optimized v2.5: verify_action_legality now uses DomainView cache
        legal, reason = LegalityServiceV2.verify_action_legality(entity, "TACTICAL_EVAL", state)
        if not legal:
            return EntityUpdate(entity_id=entity.id)

        from src.engine.cognition import FLEE_PANIC_THRESHOLD, AppraisalSystem

        if must_collapse(entity.biological.sleep_debt):  # decision 41: a subject past the collapse line falls asleep where it stands
            return note_reflex(state, entity, ReflexId.COLLAPSE, (ReflexInput("sleep_debt", entity.biological.sleep_debt, COLLAPSE_LINE, ">="),), collapse_update(entity))

        # 1. Goal Hysteresis (Pillar 3.2)
        current_project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
        if current_project and state.tick < current_project.lock_until_tick:
            # Maintain current task if target is still valid
            current_target_id = entity.task.payload.get("target_id")
            if current_target_id:
                if _held_target_in_view(state, entity, current_target_id):
                    if (wait := await_quarry_update(state, entity, state.entities[current_target_id], None)) is not None:
                        return wait
                    stale_ticks = entity.task.payload.get("stale_ticks", 0)
                    return note_reflex(state, entity, ReflexId.GOAL_HYSTERESIS_HOLD, (ReflexInput("lock_until_tick", current_project.lock_until_tick, state.tick, ">"),), EntityUpdate(
                        entity_id=entity.id,
                        task=TaskUpdate(
                            work_kind_set=entity.task.work_kind,
                            payload_set={**entity.task.payload, "stale_ticks": stale_ticks + 1}
                        )
                    ))

        # 2. Context retrieval
        if neighbors is None:
             from src.engine.perceived_neighbours import perceived_neighbours
             neighbors = perceived_neighbours(entity, state, 10.0)
        
        if region_trauma is None:
             from src.engine.domain_logic import SimulationDomainLogic
             region_trauma = SimulationDomainLogic.get_region_trauma(state, entity.navigation.position)

        # 3. Emotional Appraisal (Pillar 1.1)
        emotion = AppraisalSystem.evaluate_emotional_state(
            entity, 
            neighbors, 
            region_trauma=region_trauma,
            social_context=entity.social
        )
        
        threats = present_threats(entity, perceived_threats(entity, neighbors), state.tick)  # a flight needs a PRESENT threat (AGENCY-07 terms), the test the retreat goal begins and ends on (divergence 2.156)
        purpose = purpose_of(entity, None, MovementMode.RETREAT)
        panic_destination = retreat_destination(state, entity, threats, purpose) if (emotion.is_fleeing and threats) else None
        # A flight with no destination is not flight (designer ruling, V3): a panic that resolves to the subject's own tile is not taken, and the tick
        # falls through the existing order (in-place survival, then the arrival at a building). A real tactical hostile keeps the old freeze, so the
        # fall-through never turns a held panic into a fight the subject would not otherwise start.
        if emotion.is_fleeing and _panic_holds(entity, threats, state.tick) and (panic_destination is not None or (_has_tactical_hostiles(entity, neighbors, is_night(state.world_time), state.tick) and not _panic_yields_to_need(entity, neighbors, state.tick, is_night(state.world_time)))):  # no threat in sight, no flight: low HP, dread and grudge feed the panic but never flee alone (divergence 2.114)
             # PANIC: Move away from the perceived threats, inside the current region
             # (MOV-01 / LOC-01); hold position when no valid destination exists (MOV-03).
             retreat_to = _destination_or_hold(entity, panic_destination)
             stored_for, gated = _purpose_and_gated(entity, panic_destination, purpose, MovementMode.RETREAT)
             return flight_weighs_free_swing(state, entity, EntityUpdate(
                 entity_id=entity.id,
                 navigation=NavigationUpdate(target_set=retreat_to, movement_mode_set=MovementMode.RETREAT, target_purpose_set=stored_for, target_gated_set=gated),
                 task=TaskUpdate(
                     work_kind_set="ENTITY_MOVE",
                     payload_set={"target_position": retreat_to, "reason": "PANIC_RETREAT"}
                 )
             ), FlightSite.PANIC_RETREAT, ReflexGate(inputs=(ReflexInput("panic_level", emotion.panic_level, FLEE_PANIC_THRESHOLD, ">"), ReflexInput("present_threats", len(threats), None, None))))

        # Section 8: Mob Leashing (GAP-T08)
        if (leash_return := leash_return_update(entity, state.tick)) is not None:
            return flight_weighs_free_swing(state, entity, leash_return, FlightSite.LEASH_RETURN, ReflexGate(inputs=(ReflexInput("engaged", entity.task.payload.get("target_id") is not None, None, None),)))

        from src.engine.behavior_consumers import get_pressure_resolver
        from src.world.motivation.pressure_resolver import MotivationPressureSet

        # Resolve entity pressures once — used for scoring and flee gating
        try:
            entity_pressures = get_pressure_resolver().resolve_pressures(entity)
        except Exception:
            entity_pressures = MotivationPressureSet.empty()

        _src_faction_id, _src_identity_source = source_identity(entity)
        hood = classify_neighbours(entity, neighbors, (_src_faction_id, _src_identity_source), is_night(state.world_time), state.tick)
        hostiles, hostile_identity_sources = hood.hostiles, hood.hostile_identity_sources

        # SURV-07 LAW P (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED): a need past its escalation onset gives way only to a hostile ACTING on the subject
        # (`need_yields`). With hostiles in sight and none acting, the need path runs first: before the presence test below, role obligation, cohesion and target
        # selection (so a follower too takes no part in the group's target). Flight keeps AGENCY-07's `present_threat_to`. The hunt exemption is inside `_need_path_first`.
        need_first, hunt_prey = _need_path_first(entity, hostiles, state.tick, is_night(state.world_time))

        # 4. Strategic Persistence (Pillar 5.1): a need project the subject is walking to is not suspended for a hostile that is not acting on it
        strat_up = None if (need_first and _serves_a_need(entity)) or (hunt_prey and _hunt_project_names_prey(entity, hunt_prey)) else _suspend_project_for_threat(entity, hostiles, state.tick)

        # Safety pressure (AGENCY-07): a cautious entity retreats from a present threat, never from a hostile merely seen
        if safety_retreat_warranted(entity, hostiles, entity_pressures.safety_pressure, state.tick):
            purpose = purpose_of(entity, None, MovementMode.RETREAT)
            retreat_dest = retreat_destination(state, entity, hostiles, purpose)
            retreat_to = _destination_or_hold(entity, retreat_dest)
            stored_for, gated = _purpose_and_gated(entity, retreat_dest, purpose, MovementMode.RETREAT)
            return flight_weighs_free_swing(state, entity, EntityUpdate(
                entity_id=entity.id,
                strategic=strat_up,
                navigation=NavigationUpdate(target_set=retreat_to, movement_mode_set=MovementMode.RETREAT, target_purpose_set=stored_for, target_gated_set=gated),
                task=TaskUpdate(
                    work_kind_set="ENTITY_MOVE",
                    payload_set={"target_position": retreat_to, "reason": "SAFETY_PRESSURE_RETREAT"}
                )
            ), FlightSite.SAFETY_PRESSURE_RETREAT, ReflexGate(inputs=(ReflexInput("safety_pressure", entity_pressures.safety_pressure, CAUTIOUS_SAFETY_PRESSURE, ">"),)))

        if (avoid_update := avoid_what_can_eat_me(state, entity, hood, strat_up)) is not None:
            return flight_weighs_free_swing(state, entity, avoid_update, FlightSite.FLEE_THREAT, reflex_gate_of_reason(avoid_update, ReflexId.FLEE_THREAT, (ReflexInput("threatening_in_view", len(hood.threatening), None, None), ReflexInput("wary_in_view", len(hood.wary), None, None))))

        rest_update = in_place_survival_update(state, entity, hostiles)
        if rest_update is not None:
            return rest_update

        if need_first:
            # LAW P: the need path (the hunger arrival, or the building arrival that serves the need) runs with hostiles in sight. A subject whose project is not
            # a need project has nothing for the need to do here; it does not engage (it waits for the brain, which a pressing need wakes) while nothing acts on it.
            if _serves_a_need(entity) and (need_update := pursue_objective(state, entity, neighbors, TacticalDecisionSystem._resolve_target_position, hostiles)) is not None:
                return note_reflex(state, entity, ReflexId.NEED_FIRST_OBJECTIVE, (ReflexInput("hostiles_in_sight", len(hostiles), None, None),), need_update)
            return note_reflex(state, entity, ReflexId.NEED_FIRST_WAIT, (ReflexInput("hostiles_in_sight", len(hostiles), None, None),), EntityUpdate(entity_id=entity.id, strategic=strat_up))

        if not hostiles:
            if (objective_update := pursue_objective(state, entity, neighbors, TacticalDecisionSystem._resolve_target_position)) is not None:
                return note_reflex(state, entity, ReflexId.OBJECTIVE_STEP, (), objective_update)


            # 4.1 Role-Based Obligation (Phase 7)
            group = state.groups.get(entity.identity.group_id) if entity.identity.group_id is not None else None
            if group and not hostiles:
                leader = state.entities.get(group.leader_id)
                if leader and leader.combat.alive:
                    role = group.roles.get(entity.id)
                    # If leader is interacting with something, hirelings should guard/support
                    if leader.task.work_kind == "ENTITY_ACT" and leader.task.payload.get("action") == "INTERACT":
                        if role in ("VANGUARD", "PROTECTOR"):
                            # Guard position near leader
                            guard_pos = PositioningService.find_guard_position(entity, leader, None, state)
                            purpose = purpose_of(entity, None, MovementMode.GUARD)
                            if guard_pos != entity.navigation.position and propose_target(entity, guard_pos, state.tick, purpose) is not None:
                                return note_reflex(state, entity, ReflexId.CONTRACT_OBLIGATION_GUARD, (ReflexInput("leader_id", leader.id, None, None), ReflexInput("role", role, None, None)), EntityUpdate(
                                    entity_id=entity.id,
                                    navigation=NavigationUpdate(target_set=guard_pos, movement_mode_set=MovementMode.GUARD, target_purpose_set=purpose, target_gated_set=True),
                                    task=TaskUpdate(
                                        work_kind_set="ENTITY_MOVE",
                                        payload_set={"target_position": guard_pos, "reason": "CONTRACT_OBLIGATION_GUARD", "target_id": leader.id}
                                    )
                                ))

            # 4.2 Cohesion Check: If too far from group anchor, prioritize regrouping
            if group:
                dx = entity.navigation.position[0] - group.anchor[0]
                dy = entity.navigation.position[1] - group.anchor[1]
                dist_sq = dx*dx + dy*dy
                purpose = purpose_of(entity, None, MovementMode.REGROUP)
                if dist_sq > group.cohesion_radius**2 and propose_target(entity, group.anchor, state.tick, purpose) is not None:
                    return note_reflex(state, entity, ReflexId.REGROUP, (ReflexInput("dist_sq_to_anchor", dist_sq, group.cohesion_radius**2, ">"),), EntityUpdate(
                        entity_id=entity.id,
                        navigation=NavigationUpdate(target_set=group.anchor, movement_mode_set=MovementMode.REGROUP, target_purpose_set=purpose, target_gated_set=True),
                        task=TaskUpdate(
                            work_kind_set="ENTITY_MOVE",
                            payload_set={"target_position": group.anchor, "reason": "REGROUP", "arrival_radius": group.cohesion_radius}
                        )
                    ))
            
            return EntityUpdate(entity_id=entity.id)

        # 4. Target Selection with Focus Fire
        if hunt_prey:
            hostiles = hunt_prey    # non-prey, non-acting hostiles are not engaged by a hunter under a pressing hunger
        group = state.groups.get(entity.identity.group_id) if entity.identity.group_id is not None else None
        def target_score(h: EntityState) -> Tuple[int, int, float, int, float, float, float, int]:
            dist = abs(h.navigation.position[0] - entity.navigation.position[0]) + abs(h.navigation.position[1] - entity.navigation.position[1])

            # Logic ID: COMB-316 -- subjective capability estimate against the hostile's species, from the entity's own
            # common-knowledge facts (KNOW-04); ad hoc and read-only, nothing is written back to entity.self_model.
            capability_confidence = combat_capability_against(entity, h)

            # Domain 7 Hardening: Trust-based focus fire bias
            group_bias = 1.0
            if group and group.shared_target_id == h.id:
                bond = entity.social.bonds.get(group.leader_id)
                trust = (bond.sentiment + 1.0) / 2.0 if bond else entity.social.trust_history.get(group.leader_id, 0.5)
                
                # Trust mapping:
                # If trust is < 0.2, bias is 1.0 (neutral, ignoring leader).
                # If trust is high, bias is lower (higher priority).
                if trust >= 0.2:
                    group_bias = 1.0 - trust
                    
                    # VANGUARDS are more likely to focus on the group target.
                    if entity.combat.tactical_role == "VANGUARD":
                        group_bias *= 0.5
                
            # Local Hysteresis: Previous target gets a small bonus
            is_current_target = 0 if h.id == entity.task.payload.get("target_id") else 1

            # Pressure-based priority: territory and duty pressure reduce effective distance
            # (lower score = higher priority), making territorial/duty-bound entities more
            # aggressive toward threats.
            pressure_dist_mod = max(
                0.0,
                1.0
                - entity_pressures.territory_pressure * 0.4
                - entity_pressures.duty_pressure * 0.3,
            )

            # CONFLICT-04: a fighter stands its ground, so an adjacent hostile outranks a farther one.
            not_adjacent = 0 if LegalityServiceV2.is_adjacent(entity.navigation.position, h.navigation.position) else 1
            # TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET: a hostile that hit this entity within the window outranks the group's shared target (D-13)
            not_attacking_me = 0 if attacked_me_recently(h, entity, state.tick) else 1
            return (not_adjacent, not_attacking_me, group_bias, is_current_target, -capability_confidence, h.combat.hp, dist * pressure_dist_mod, h.id)

        logger.debug(f"DEBUG: entity {entity.id} evaluating targets. Group target: {group.shared_target_id if group else None}")
        for h in hostiles:
            logger.debug(f"DEBUG: target {h.id} score: {target_score(h)}")
        hostiles.sort(key=target_score)
        
        # Phase E5.2: Tactical Legality Envelope (Hardening)
        # Filter hostiles by actual attack legality (LoS, Range, Faction)
        legal_attack_targets = []
        for h in hostiles:
            # Logic ID: COMB-254 (Tactical action choice uses only legal candidate actions)
            legal, _ = LegalityServiceV2.verify_attack_legality(entity, h, state)
            if legal:
                legal_attack_targets.append(h)
        
        target = legal_attack_targets[0] if legal_attack_targets else hostiles[0]
        is_attack_legal = target in legal_attack_targets

        # 5. Decision: Attack vs Positioning (Kiting/Closing)
        dist_to_target = abs(target.navigation.position[0] - entity.navigation.position[0]) + abs(target.navigation.position[1] - entity.navigation.position[1])
        
        # 4. Anti-Stalemate (GAP-T05)
        # Logic ID: COMB-270 (Target stickiness prevents unrealistic full retarget every tick)
        # Logic ID: COMB-271 (Target stickiness can break when target invalid/dead/out of range)
        # Logic ID: COMB-274 (Anti-stalemate handles chase loops)
        # Logic ID: COMB-275 (Anti-stalemate handles kite loops)
        # Logic ID: COMB-276 (Anti-stalemate handles repeated step-back loops)
        stale_ticks = entity.task.payload.get("stale_ticks", 0)
        recent_positions = list(entity.task.payload.get("recent_positions", []))
        
        # Detect Oscillation: A-B-A-B
        curr_pos = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
        if curr_pos in recent_positions:
             # Oscillating: Break stalemate
             stale_ticks += 5 

        recent_positions = ([curr_pos] + recent_positions)[:4]

        # CONFLICT-04: a pair trading blows is not a stalemate; the breaker is for chases and kites.
        fighting_adjacent = LegalityServiceV2.is_adjacent(entity.navigation.position, target.navigation.position)

        if stale_ticks > 10 and not fighting_adjacent:
             # Logic ID: COMB-277 (Anti-stalemate does not force illegal movement)
             purpose = purpose_of(entity, None, MovementMode.WANDER)
             wander_dest = _open_or_none(entity, wander_destination(state, entity), state.tick, purpose)
             wander_to = _destination_or_hold(entity, wander_dest)
             stored_for, gated = _purpose_and_gated(entity, wander_dest, purpose, MovementMode.WANDER)
             return note_reflex(state, entity, ReflexId.STALEMATE_BREAK, (ReflexInput("stale_ticks", stale_ticks, 10, ">"),), stalemate_break_update(entity, strat_up, wander_to, stored_for, gated))

        # Decision 32: beside a hostile it is not engaged with, the subject decides now (keep walking, step away, or fight below).
        noticed = notice_unengaged_hostile(state, entity, target, hostiles, strat_up)
        if noticed is not None:
            return flight_weighs_free_swing(state, entity, noticed, FlightSite.AVOID_HOSTILE, reflex_gate_of_reason(noticed, ReflexId.KEEP_WALKING, (ReflexInput("posture", (entity.identity.properties or {}).get("last_combat_posture"), None, None),)))

        # 2.270: an approach that does not close is weighed: press on (below) or let the quarry come
        if (wait := await_quarry_update(state, entity, target, strat_up)) is not None:
            return wait

        # Tactical Role Logic
        role = entity.combat.tactical_role
        style = entity.combat.action_style
        # TCK-20260831-HABIT-BIAS-WIRING: live re-derivation from habit-biased bravery, flag-
        # gated OFF by default (bit-identical to the frozen construction-time field above).
        # Must stay synchronized with the identical re-derivation in movement.py:resolve_move --
        # wiring only one creates a flag-ON inconsistency between the two real ActionStyle
        # consumers named by SUB-381.
        flags = getattr(state, "feature_flags", None) or {}
        if flags.get("ENABLE_HABIT_BIAS_ACTION_STYLE", "OFF") == "ON":
            from src.domains.emotion.habit_service import HabitBiasService, HABIT_PATTERN_COMBAT_ENGAGEMENT
            from src.content_semantics.personality import get_action_style_for_bravery
            effective_bravery = HabitBiasService.apply_habit_bias(
                entity.cognition.memory.habit,
                [HABIT_PATTERN_COMBAT_ENGAGEMENT],
                entity.identity.personality.bravery,
            )
            effective_bravery = max(0.0, min(1.0, effective_bravery))
            style = get_action_style_for_bravery(effective_bravery)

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
                 cover_pos = PositioningService.find_nearest_cover(entity, ranged_threats[0], state)
                 purpose = purpose_of(entity, None, MovementMode.REPOSITION)
                 if cover_pos and cover_pos != entity.navigation.position and propose_target(entity, cover_pos, state.tick, purpose) is not None:
                     return note_reflex(state, entity, ReflexId.SEEK_COVER, (ReflexInput("hp_percent", hp_percent, 0.4 + scar_hp_bump, "<"), ReflexInput("wound_distress", wound_distress, WOUND_DISTRESS_COVER_THRESHOLD, ">=")), EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=cover_pos, movement_mode_set=MovementMode.REPOSITION, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": cover_pos, "reason": "SEEK_COVER", "target_id": ranged_threats[0].id}
                         )
                     ))
             
             # Pure retreat if hp is very low and engaged. Below 15% hp the WOUNDED term of `present_threat_terms` always holds, so every perceived hostile is a present
             # threat here and the flight stands as before; the pressing-need rows never reach this line (`need_first` returned above, law P). With nowhere to go the
             # retreat is not taken as a move: no PANIC_RETREAT task, and the tick does not become a fight either.
             if hp_percent < 0.15:
                  purpose = purpose_of(entity, None, MovementMode.RETREAT)
                  retreat_pos = retreat_destination(state, entity, hostiles, purpose)
                  if retreat_pos is None:
                      # Nowhere to go: hold on the subject's own tile in RETREAT mode with no task (so no PANIC_RETREAT). An idle update would leave a stored target in place for the
                      # movement phase to walk; RETREAT mode on a pinned tile is inert (routing skips position == target). Not HOLD mode: it changes swap eligibility at movement.py.
                      return note_reflex(state, entity, ReflexId.LOW_HP_RETREAT, (ReflexInput("hp_percent", hp_percent, 0.15, "<"), ReflexInput("route_away", False, None, None)), EntityUpdate(entity_id=entity.id, strategic=strat_up,
                                          navigation=NavigationUpdate(target_set=entity.navigation.position, movement_mode_set=MovementMode.RETREAT,
                                                                      target_purpose_set=ungated_purpose(entity, MovementMode.RETREAT), target_gated_set=False)))
                  return flight_weighs_free_swing(state, entity, EntityUpdate(
                      entity_id=entity.id,
                      navigation=NavigationUpdate(target_set=retreat_pos, movement_mode_set=MovementMode.RETREAT, target_purpose_set=purpose, target_gated_set=True),
                      task=TaskUpdate(
                          work_kind_set="ENTITY_MOVE",
                          payload_set={"target_position": retreat_pos, "reason": "PANIC_RETREAT"}
                      )
                  ), FlightSite.LOW_HP_RETREAT, ReflexGate(inputs=(ReflexInput("hp_percent", hp_percent, 0.15, "<"), ReflexInput("route_away", True, None, None))))

        # 5.2 Bracketing Logic (Task 4.3)
        if role == "VANGUARD" and group:
             # Find ally in same group also targeting this target
             ally_ids = [eid for eid in group.member_ids if eid != entity.id]
             allies = [state.entities[eid] for eid in ally_ids if eid in state.entities]
             targeting_ally = next((a for a in allies if a.task.payload.get("target_id") == target.id), None)
             
             if targeting_ally:
                 bracket_pos = PositioningService.get_bracketing_position(entity, targeting_ally, target)
                 is_walkable, _ = LegalityServiceV2.verify_occupancy(bracket_pos, state, ignore_entity_id=entity.id)
                 purpose = purpose_of(entity, None, MovementMode.REPOSITION)
                 if is_walkable and bracket_pos != entity.navigation.position and propose_target(entity, bracket_pos, state.tick, purpose) is not None:
                     return note_reflex(state, entity, ReflexId.BRACKETING, (ReflexInput("targeting_ally_id", targeting_ally.id, None, None),), remember_approach(entity, target, EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=bracket_pos, movement_mode_set=MovementMode.REPOSITION, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": bracket_pos, "reason": "BRACKETING", "target_id": target.id}
                         )
                     )))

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
                      leader.interaction.target_node_id is not None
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
                      return note_reflex(state, entity, ReflexId.GUARDING_ALLY, (ReflexInput("ally_id", wounded_ally.id, None, None),), EntityUpdate(
                          entity_id=entity.id,
                          navigation=NavigationUpdate(target_set=guard_pos, movement_mode_set=MovementMode.GUARD, target_purpose_set=purpose, target_gated_set=True),
                          task=TaskUpdate(
                              work_kind_set="ENTITY_MOVE",
                              payload_set={"target_position": guard_pos, "reason": "GUARDING_ALLY", "target_id": wounded_ally.id}
                          )
                      ))

        # 5.4 Intercept Logic (Task 4.1)
        if dist_to_target > 3 and target.navigation.target:
             intercept_pos = PositioningService.find_intercept_position(entity, target, state)
             purpose = purpose_of(entity, None, MovementMode.INTERCEPT)
             if intercept_pos != target.navigation.position and propose_target(entity, intercept_pos, state.tick, purpose) is not None:
                 return note_reflex(state, entity, ReflexId.INTERCEPTING, (ReflexInput("dist_to_target", dist_to_target, 3, ">"),), remember_approach(entity, target, EntityUpdate(
                     entity_id=entity.id,
                     navigation=NavigationUpdate(target_set=intercept_pos, movement_mode_set=MovementMode.INTERCEPT, target_purpose_set=purpose, target_gated_set=True),
                     task=TaskUpdate(
                         work_kind_set="ENTITY_MOVE",
                         payload_set={"target_position": intercept_pos, "reason": "INTERCEPTING", "target_id": target.id}
                     )
                 )))

        if role == "VANGUARD" and dist_to_target <= 5:
             chokepoints = PositioningService.identify_chokepoints(entity, state)
             curr_pos = (float(int(entity.navigation.position[0])), float(int(entity.navigation.position[1])))
             if curr_pos in chokepoints:
                  # Already at chokepoint: HOLD if target is still relatively close
                  if dist_to_target > entity.combat.range:
                       return note_reflex(state, entity, ReflexId.HOLD_CHOKEPOINT, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, ">"),), EntityUpdate(
                           entity_id=entity.id,
                           navigation=NavigationUpdate(movement_mode_set=MovementMode.HOLD, target_clear=True),
                           task=TaskUpdate(
                               work_kind_set="ENTITY_ACT",
                               payload_set={"action": "HOLD", "reason": "HOLD_CHOKEPOINT", "target_id": target.id}
                           )
                       ))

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
                     return note_reflex(state, entity, ReflexId.PURSUIT_BLOCKED_KITE, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<"), ReflexInput("kite_tile_walkable", False, None, None)), EntityUpdate(
                         entity_id=entity.id,
                         navigation=NavigationUpdate(target_set=target.navigation.position, movement_mode_set=MovementMode.PURSUE, target_purpose_set=purpose, target_gated_set=True),
                         task=TaskUpdate(
                             work_kind_set="ENTITY_MOVE",
                             payload_set={"target_position": target.navigation.position, "reason": "PURSUIT_BLOCKED_KITE", "target_id": target.id}
                         )
                     ))
            elif propose_target(entity, kite_pos, state.tick, kite_purpose) is not None:  # class C: a suppressed kite tile means the branch does not fire
                return note_reflex(state, entity, ReflexId.KITING, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<"), ReflexInput("kite_dist", kite_dist, None, None)), EntityUpdate(
                    entity_id=entity.id,
                    navigation=NavigationUpdate(target_set=kite_pos, movement_mode_set=MovementMode.RETREAT, target_purpose_set=kite_purpose, target_gated_set=True),
                    task=TaskUpdate(
                        work_kind_set="ENTITY_MOVE",
                        payload_set={"target_position": kite_pos, "reason": "KITING", "target_id": target.id}
                    )
                ))

        # (Removed, TCK-20260809-TACTICAL-DEAD-ACTIONSTYLE-SUBBRANCHES: this block previously
        # computed an ActionStyle-biased `attack_range` local variable -- AGGRESSIVE +1,
        # EVASIVE a bare `pass` stub with no real reposition logic -- but `is_attack_legal` is
        # already decided above (line ~401) using the entity's real, un-biased combat range,
        # before this block ever ran, and nothing below reads this variable. Confirmed dead code,
        # not a design decision. Re-implementing it "for real" would require feeding an
        # ActionStyle-biased range into `is_attack_legal`'s own computation -- the exact
        # combat-legality decision point this same session's earlier tickets
        # (TCK-20260809-COMBAT-ATTACK-LEGALITY-ALWAYS-FALSE-INVESTIGATION,
        # TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-DECOUPLE) spent significant real,
        # corpus-verified effort hardening (0% -> 28.5%/36.6% real legal rate). Removed rather
        # than risk regressing that freshly-verified path for a speculative game-feel effect with
        # no confirmed requirement.

        if is_attack_legal:
            # 5.5 Skill Selection (Task 8.7 Hardening)
            # Logic ID: COMB-264 (Skill range affects tactical choice)
            # Logic ID: COMB-265 (Skill cost affects tactical choice)
            chosen_skill_id = None
            if entity.identity.learned_skills:
                available_skills = []
                for skill_id in entity.identity.learned_skills:
                    skill = SKILL_REGISTRY.get(skill_id)
                    if not skill: continue
                    
                    # Readiness/Cooldown check
                    on_cooldown = entity.identity.cooldowns.get(skill_id, 0) > state.tick
                    # Logic ID: COMB-266 (Readiness/cooldown affects tactical choice)
                    
                    if not on_cooldown and dist_to_target <= skill.range:
                        # Cost check
                        if entity.stamina.current >= skill.cost:
                            available_skills.append(skill)
                
                if available_skills:
                    chosen_skill_id = pick_highest_power_skill(available_skills).id

            # Logic ID: COMB-267 (Exhaustion affects tactical choice)
            # If stamina is low and no free skills, might favor basic attack or rest
            # But resolve_attack handles stamina drain.

            # Final Action Emission
            if chosen_skill_id:
                return note_reflex(state, entity, ReflexId.SKILL_ENGAGE, (ReflexInput("skill_id", chosen_skill_id, None, None), ReflexInput("dist_to_target", dist_to_target, None, None)), EntityUpdate(
                    entity_id=entity.id,
                    strategic=strat_up,
                    navigation=NavigationUpdate(target_clear=True),
                    task=TaskUpdate(
                        work_kind_set="ENTITY_ACT",
                        payload_set={
                            "action": "SKILL",
                            "skill_id": chosen_skill_id,
                            "target_id": target.id,
                            "stale_ticks": 0,  # a swing is an outcome (tactical contract section 5)
                            "recent_positions": recent_positions,
                            "target_identity_source": hostile_identity_sources.get(target.id, _src_identity_source),
                        }
                    )
                ))

            # Default: Basic Attack
            return note_reflex(state, entity, ReflexId.ATTACK_ENGAGE, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, "<="),), EntityUpdate(
                entity_id=entity.id,
                strategic=strat_up,
                navigation=NavigationUpdate(target_clear=True),
                task=TaskUpdate(
                    work_kind_set="ENTITY_ACT",
                    payload_set={
                        "action": "ATTACK",
                        "target_id": target.id,
                        "stale_ticks": 0,
                        "recent_positions": recent_positions,
                        "target_identity_source": hostile_identity_sources.get(target.id, _src_identity_source),
                    }
                )
            ))
        else:
            # CONFLICT-04: between blows the fighter holds (a queued swing), it does not step.
            held = held_swing_update(
                state, entity, target, strat_up,
                {"stale_ticks": stale_ticks, "recent_positions": recent_positions,
                 "target_identity_source": hostile_identity_sources.get(target.id, _src_identity_source)})
            if held is not None:
                return note_reflex(state, entity, ReflexId.HOLD_BETWEEN_BLOWS, (ReflexInput("readiness", entity.combat.readiness, 100.0, "<"),), held)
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
                return note_reflex(state, entity, ReflexId.PURSUIT, (ReflexInput("pursuit_tile_suppressed", True, None, None),), EntityUpdate(entity_id=entity.id, strategic=strat_up))
            return note_reflex(state, entity, ReflexId.PURSUIT, (ReflexInput("dist_to_target", dist_to_target, entity.combat.range, ">"),), remember_approach(entity, target, EntityUpdate(
                entity_id=entity.id,
                strategic=strat_up,
                navigation=NavigationUpdate(target_set=target_pos, movement_mode_set=MovementMode.PURSUE, target_purpose_set=purpose, target_gated_set=True),
                task=TaskUpdate(
                    work_kind_set="ENTITY_MOVE",
                    payload_set={
                        "target_position": target_pos,
                        "target_id": target.id,
                        "stale_ticks": stale_ticks + 1,
                        "recent_positions": recent_positions,
                        "target_identity_source": hostile_identity_sources.get(target.id, _src_identity_source),
                    }
                )
            )))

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

    @staticmethod
    def select_best_target(
        attacker: EntityState,
        candidates: List[EntityState]
    ) -> Optional[EntityState]:
        """
        Public helper for deterministic target selection.
        Matches legacy 'TacticalEvaluator.SelectTarget'.
        """
        if not candidates:
            return None
            
        def target_score(h: EntityState) -> Tuple[int, float, int]:
            dist = abs(h.navigation.position[0] - attacker.navigation.position[0]) + abs(h.navigation.position[1] - attacker.navigation.position[1])
            return (h.combat.hp, dist, h.id)
            
        sorted_candidates = sorted(candidates, key=target_score)
        return sorted_candidates[0]
