# Compliance IDs: COMB-028, PERF-009, PERF-017
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Iterable, Mapping, NamedTuple, Optional

from src.core.busy import STEP_OFF_DOOR
from src.core.calendar import is_night
from src.core.movement_modes import MovementMode
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.appraisal import perceives
from src.engine.hostility import is_engaged, perceived_hostile
from src.engine.legality import LegalityServiceV2
from src.engine.phase_governor import ScanPolicy
from src.engine.rpg_depth import LeashService
from src.engine.sleep_debt import must_collapse
from src.engine.tactical_hold import just_came_into_swing_reach
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate
    from src.engine.judgement_context import JudgementContext


def _within_a_tile(position: tuple, target: object) -> bool:
    """True when ``target`` is a position within one whole tile of ``position``."""
    return target is not None and manhattan_tile_distance(position, target) <= 1  # type: ignore[arg-type]


# Held moves that end within a tile of their point and hand the entity back to the brain. A creature that
# fled or kept its distance and then stood frozen in the held move would never forage again (measured: a plant-eater starved 1900 ticks after one flight).
ARRIVAL_ENDS_MOVE_REASONS = frozenset({"KEEP_DISTANCE", "FLEE_THREAT"})

# The payload reason of a walk that won the brain's comparison; the ids of the hostiles weighed there ride beside it in ``weighed_ids``.
CARRY_ON_DECIDED = "CARRY_ON_DECIDED"


class MoveMoment(NamedTuple):
    """What a held move is judged against: the tick, and the context that carries the clock, the bodies and the weather."""
    tick: int
    context: "JudgementContext"


class MovementCandidateSelector:
    """
    Authoritatively selects candidate entity IDs eligible for movement routing and spatial resolution.
    Logic ID: PERF-009 (Movement Candidate Selection)
    Milestone 17 Law: Enforces candidate budget and adaptive scan policy under pressure.
    """

    # Under ScanPolicy.EXACT_DIRTY, an entity with a real, unreached navigation.target but none
    # of the 5 urgency conditions (target_changed/is_dirty/tile_blocked/interaction_req/
    # strategic_req) is admitted on this cadence rather than never at all -- see the EXACT_DIRTY
    # branch in select() (TCK-20260908-DEGRADED-POLICY-NONURGENT-MOVEMENT-STARVATION). Every
    # urgency condition is change-driven; an entity that never changes never re-qualifies, which
    # without this is permanent starvation, not degraded movement. Deliberately much sparser than
    # WANDER's own cadence (3/6, see below) -- EXACT_DIRTY exists specifically because compute is
    # already over budget, so this must guarantee eventual movement while adding only a small,
    # bounded number of extra candidates per tick, not re-admit most entities and defeat the
    # policy's own work-shedding purpose.
    EXACT_DIRTY_STARVED_CADENCE_MODULO = 20

    # The payload ``reason`` of a move the tactical pass issues to LEAVE (a panic retreat, a safety retreat, a return to the leash
    # home). Leaving is a decision, so such a held move keeps stepping beside an engaged hostile
    # (CONFLICT-04, divergence 2.89). Read from the payload the decision issued, which no later pass rewrites.
    FLIGHT_REASONS = frozenset({"PANIC_RETREAT", "SAFETY_PRESSURE_RETREAT", "LEASH_RETURN", "AVOID_HOSTILE", "FLEE_THREAT"})

    @staticmethod
    def resolve_live_tracking_target(
        entity: "EntityState",
        entities,
        fallback_target,
    ):
        """
        Given a stale fallback nav target (typically `entity.navigation.target`, a one-time
        snapshot from whichever prior tick last issued a fresh decision), return the pursued
        entity's own CURRENT position if `entity.task.payload["target_id"]` names a still-alive
        target -- otherwise return `fallback_target` unchanged.

        `entities` is a plain `{entity_id: EntityState}` mapping (accepts `AuthoritativeState.
        entities`, `WorkerPacket.all_entities`, or any equivalent) -- deliberately NOT a full
        state/packet object, since this is the only piece either caller actually needs and it
        keeps this helper usable from both the authoritative-state call sites (movement.py,
        this file's own `select`) and the bounded, read-only `WorkerPacket` context
        (worker_logic.py) without threading a wider dependency through.

        Shared by `route_movement_intent` (movement.py), `MovementCandidateSelector.select`
        (this file), and both real `ENTITY_MOVE` work-item dispatchers
        (`executor.py`'s `LocalSequentialExecutor`/`ConcurrentExecutionAdapter`,
        `worker_logic.py`'s `default_simulation_worker`) -- all four independently computed a
        "what should this entity be moving toward" target from the same
        `entity.task.payload["target_id"]` signal. Only `route_movement_intent` was originally
        fixed to live-track it (TCK-20260809-COMBAT-PURSUIT-PER-TICK-TRACE); the other three kept
        their own separate, stale-target logic, which meant (a) `select`'s own separate
        staleness check permanently excluded an "arrived at a stale snapshot" entity from
        movement candidacy before route_movement_intent's own fix ever got a chance to run for
        it, and (b) the `ENTITY_MOVE` dispatchers re-emit `NavigationUpdate(target_set=...)`
        every tick from the same frozen payload snapshot, which route_movement_intent's own
        `has_fresh_decision` check reads as "this tick has a genuine new decision" -- silently
        defeating its own live-retarget fallback, since `target_set` is always non-None even
        though its VALUE never changes (TCK-20260810-COMBAT-PURSUIT-STALE-TARGET-SNAPSHOT-NEVER-
        RETARGETS). Extracted here so all four call sites can never drift out of sync again.
        """
        tracked_id = entity.task.payload.get("target_id")
        if (tracked_id is None or MovementCandidateSelector.holds_action_task(entity)
                or MovementCandidateSelector.tracked_move_kind(entity) is None):
            # Only an entity-tracking move (pursuit, intercept, bracketing, kiting, guard) follows its target live; any other
            # task that merely names a target_id (an ATTACK or SKILL action, seeking cover) keeps the destination it was given.
            return fallback_target
        tracked_entity = entities.get(tracked_id)
        if tracked_entity is not None and tracked_entity.lifecycle.active and tracked_entity.combat.alive:
            return tracked_entity.navigation.position
        return fallback_target

    @staticmethod
    def position_index(entities: Mapping[int, "EntityState"]) -> dict[tuple[int, int], list[int]]:
        """Whole tile -> ids of the active, living entities standing on it (the tick-start positions of ``entities``)."""
        index: dict[tuple[int, int], list[int]] = {}
        for other in entities.values():
            if other.lifecycle.active and other.combat.alive and other.navigation.lodged_in is None:  # a lodger stands on no tile (F3)
                pos = other.navigation.position
                index.setdefault((int(pos[0]), int(pos[1])), []).append(other.id)
        return index

    @staticmethod
    def _adjacent_hostile(
        entity: "EntityState",
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]],
        engaged: bool,
        context: "JudgementContext",
    ) -> bool:
        """True when an orthogonally adjacent entity is a perceived, hostile-compatible entity whose engagement with ``entity`` (either names
        the other as its target) equals ``engaged``. Uses ``hostility.perceived_hostile``, the test the tactical pass builds its hostiles with,
        so the movement layer, the scheduler and the decision layer cannot disagree. ``context`` gives the perception gate's clock and the hit window."""
        if index is None:
            index = MovementCandidateSelector.position_index(entities)
        x, y = int(entity.navigation.position[0]), int(entity.navigation.position[1])
        for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            for other_id in index.get(tile, ()):
                other = entities.get(other_id)
                if other is not None and other.id != entity.id and is_engaged(entity, other, context.tick) is engaged and perceived_hostile(entity, other, state=context):
                    return True
        return False

    @staticmethod
    def engaged_adjacent_hostile(
        entity: "EntityState",
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]] = None,
        *,
        context: "JudgementContext",
    ) -> bool:
        """CONFLICT-04 at the movement layer: an engaged, perceived, hostile entity orthogonally adjacent (the predicate the hold between
        blows uses). The movement rule takes no stored-target step for such an entity. ``context`` gives the clock: the perception gate and the hit window both read it
        (PERC-02b: a hit the subject felt within the window engages the pair)."""
        return MovementCandidateSelector._adjacent_hostile(entity, entities, index, True, context)

    @staticmethod
    def _engaged_hostile_stops_walk(
        entity: "EntityState",
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]],
        past: frozenset,
        context: "JudgementContext",
    ) -> bool:
        """``engaged_adjacent_hostile``, not counting ``past``: the hostiles a decided walk was weighed against (it leaves them)."""
        if past:
            if index is None:
                index = MovementCandidateSelector.position_index(entities)
            x, y = int(entity.navigation.position[0]), int(entity.navigation.position[1])
            index = {tile: [i for i in index.get(tile, ()) if i not in past] for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))}
        return MovementCandidateSelector.engaged_adjacent_hostile(entity, entities, index, context=context)

    @staticmethod
    def weighed_hostiles(entity: "EntityState") -> frozenset:
        """The ids a held ``CARRY_ON_DECIDED`` walk may pass; empty for every other task."""
        payload = entity.task.payload
        if entity.task.work_kind != "ENTITY_MOVE" or payload.get("reason") != CARRY_ON_DECIDED:
            return frozenset()
        return frozenset(payload.get("weighed_ids", ()))

    @staticmethod
    def as_decided_walk(entity: "EntityState", step: EntityUpdate, weighed_ids: Iterable[int]) -> EntityUpdate:
        """``step`` as a held ``CARRY_ON_DECIDED`` move when it is a plain walk (a target and no work of its own), else ``step`` unchanged. Unchanged too
        for a lodger, and beside a held action the step leaves alone."""
        nav, task = step.navigation, step.task
        if nav is None or nav.target_set is None or nav.target_purpose_set is None or entity.navigation.lodged_in is not None:
            return step
        if task is not None and task.payload_set:
            return step
        held_action = entity.task.payload.get("action") if entity.task.work_kind == "ENTITY_ACT" else None
        if task is None and (held_action not in (None, "ATTACK", "SKILL", "EAT") or entity.action is not None):
            return step
        payload = {"target_position": nav.target_set, "reason": CARRY_ON_DECIDED, "weighed_ids": sorted(weighed_ids)}
        return replace(step, task=replace(task or TaskUpdate(), work_kind_set="ENTITY_MOVE", payload_set=payload))

    @staticmethod
    def unengaged_adjacent_hostile(
        entity: "EntityState",
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]] = None,
        reach: float = 1.0,
        *,
        context: "JudgementContext",
    ) -> bool:
        """Decision 32 ("notice and decide"): a perceived hostile entity within ``reach`` that is NOT engaged with ``entity``. The scheduler wakes the brain of such an entity
        ahead of its cadence. ``context`` gives the clock. ``reach`` is the entity's effective attack range under attack legality's own distance rule (2.270): the default, and any melee body, sees the four
        orthogonal tiles; a ranged body wakes at its range."""
        if reach <= 1.5:
            return MovementCandidateSelector._adjacent_hostile(entity, entities, index, False, context)
        if index is None:
            index = MovementCandidateSelector.position_index(entities)
        x, y = int(entity.navigation.position[0]), int(entity.navigation.position[1])
        span = int(reach)
        for dx in range(-span, span + 1):
            for dy in range(-(span - abs(dx)), span - abs(dx) + 1):
                for other_id in index.get((x + dx, y + dy), ()):
                    other = entities.get(other_id)
                    if other is not None and other.id != entity.id and not is_engaged(entity, other, context.tick) and perceived_hostile(entity, other, state=context):
                        return True
        return False

    @staticmethod
    def movement_target(
        entity: "EntityState",
        ent_upd: Optional[EntityUpdate],
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]] = None,
        *,
        context: "JudgementContext",
    ) -> Optional[tuple[float, float]]:
        """Where ``entity`` is walking this tick: the target this tick's update sets, else the stored navigation target, live-refreshed
        for an entity-tracking move (see ``resolve_live_tracking_target``), or None for an entity holding an action task that sets no
        target this tick (see ``holds_action_task``), or for an entity whose pending update clears the stored target and sets none
        (``navigation.target_clear``: the tick-start entity still carries the target the update is removing). Shared by the movement
        phase and ``select``.

        CONFLICT-04: leaving an engagement is a decision. An entity with an engaged, perceived, hostile entity orthogonally adjacent
        steps only on a target a decision sets this tick (a target set together with an ``ENTITY_MOVE`` task update: flight, panic
        retreat, a declared ability), or on a held ``CARRY_ON_DECIDED`` walk past the hostiles that decision weighed. A stored target (a held move, an idle walk toward an objective) or a bare per-tick reaffirm of
        a held move's target (the executor's, which carries no task update) takes no step, so it never walks out of an engagement."""
        nav = ent_upd.navigation if ent_upd else None
        if nav and nav.target_set is not None and ent_upd and ent_upd.task is not None and ent_upd.task.work_kind_set == "ENTITY_MOVE":
            return nav.target_set  # a decision this tick
        if nav and nav.target_set is None and nav.target_clear:
            return None  # this tick's update clears the stored target (a typed wait, an attack, a kill, a collapse): nothing stored is left to walk
        target: Optional[tuple[float, float]]
        if nav and nav.target_set is not None:
            target = nav.target_set
        elif MovementCandidateSelector.holds_action_task(entity):
            return None
        else:
            target = MovementCandidateSelector.resolve_live_tracking_target(entity, entities, entity.navigation.target)
        replaced = ent_upd is not None and ent_upd.task is not None and ent_upd.task.work_kind_set is not None
        past = frozenset() if replaced else MovementCandidateSelector.weighed_hostiles(entity)
        if (target is not None and not MovementCandidateSelector.is_decided_flight(entity)
                and MovementCandidateSelector._engaged_hostile_stops_walk(entity, entities, index, past, context)):
            return None
        return target

    @staticmethod
    def is_decided_flight(entity: "EntityState") -> bool:
        """True for a held move a decision issued to leave (see ``FLIGHT_REASONS``)."""
        return entity.task.work_kind == "ENTITY_MOVE" and entity.task.payload.get("reason") in MovementCandidateSelector.FLIGHT_REASONS

    @staticmethod
    def flight_leg_done(entity: "EntityState", tick: int) -> bool:
        """True once the leg of a decided flight, of a walk to keep away or of a walk off a door is over, so the brain decides again at once: on the tick after the step that arrived, or at an arrival without a step (a blocked
        last step) when the target is not the body's own tile. A cornered body, whose target is its own tile, keeps its cadence. A dead body is never woken."""
        leaves = MovementCandidateSelector.is_decided_flight(entity) or (entity.task.work_kind == "ENTITY_MOVE" and entity.task.payload.get("reason") in ("KEEP_DISTANCE", STEP_OFF_DOOR))
        return (entity.combat.alive and leaves and MovementCandidateSelector.arrived_in_area(entity) and (entity.navigation.last_moved_tick == tick - 1
                or manhattan_tile_distance(entity.navigation.position, entity.task.payload.get("target_position") or entity.navigation.position) > 0))

    @staticmethod
    def chase_arrived(entity: "EntityState", state: "AuthoritativeState") -> bool:
        """A step brought a chase into reach and sight of its living, perceived quarry: the brain decides in this tick (2.362). Starts no blow or step."""
        if entity.task.work_kind != "ENTITY_MOVE" or not entity.combat.alive or MovementCandidateSelector.tracked_move_kind(entity) not in ("pursuit", "intercept", "bracketing"):
            return False
        quarry = state.entities.get(entity.task.payload.get("target_id", -1))
        return (quarry is not None and quarry.lifecycle.active and quarry.combat.alive and just_came_into_swing_reach(state, entity, quarry)
                and perceives(entity, quarry, night=is_night(state.world_time), tick=state.tick) and LegalityServiceV2.has_line_of_sight(entity.navigation.position, quarry.navigation.position, state))

    @staticmethod
    def end_finished_move(entity: "EntityState", state: "AuthoritativeState", update: EntityUpdate) -> EntityUpdate:
        """``update``, ending a finished flight leg or an arrived chase it gave no new task: no dispatcher ran to end the move."""
        task = update.task or TaskUpdate()   # a task update that only writes the held intent issues no task
        if task.work_kind_set is not None or task.payload_set is not None or not (MovementCandidateSelector.flight_leg_done(entity, state.tick) or MovementCandidateSelector.chase_arrived(entity, state)):
            return update
        navigation = update.navigation or NavigationUpdate()
        navigation = replace(navigation, target_clear=True) if navigation.target_set is None else navigation
        return replace(update, task=replace(task, work_kind_set="ENTITY_ACT", payload_set={}), navigation=navigation)

    @staticmethod
    def arrived_in_area(entity: "EntityState") -> bool:
        """True when a held move has arrived where it was issued to go.

        A move with an arrival rule of its own keeps it: a step away (KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE, PANIC_RETREAT, SAFETY_PRESSURE_RETREAT) within a tile of its
        clamped point (a cornered flight's point is its own tile: it ends at once and the brain decides again), a LEASH_RETURN inside the home area (``LeashService.in_home_area``), a REGROUP within the cohesion radius the move was issued
        with (``arrival_radius``) of the anchor it was sent to (decision 32). A move with none of these that
        names no entity ends within a tile of its point (divergence 2.274): otherwise nothing ends it and the body stands until an unrelated wake."""
        payload = entity.task.payload
        reason = payload.get("reason")
        position, target = entity.navigation.position, payload.get("target_position")
        if reason in ARRIVAL_ENDS_MOVE_REASONS or reason in ("AVOID_HOSTILE", "PANIC_RETREAT", "SAFETY_PRESSURE_RETREAT"):
            return _within_a_tile(position, target)
        if reason == "LEASH_RETURN":
            return LeashService.in_home_area(entity)
        if reason == "REGROUP" and target is not None and payload.get("arrival_radius") is not None:
            radius = float(payload["arrival_radius"])
            return bool((position[0] - target[0]) ** 2 + (position[1] - target[1]) ** 2 <= radius ** 2)
        return payload.get("target_id") is None and _within_a_tile(position, target)

    @staticmethod
    def move_ends_here(
        entity: "EntityState",
        entities: Mapping[int, "EntityState"],
        index: Optional[dict[tuple[int, int], list[int]]] = None,
        *,
        context: "JudgementContext",
    ) -> bool:
        """True when a held ``ENTITY_MOVE`` ends this tick and hands the entity back to the brain: a tracked combat move that has done
        its job or lost its target (``tracked_move_complete``), or a move that is not a decided flight beside an engaged, perceived,
        hostile entity (CONFLICT-04 at the movement layer: ``movement_target`` takes no stored-target step there, and a held move runs
        no brain, so left in place it would stand frozen until the hostile went away: measured 65 to 109 ticks for REGROUP).
        The one condition both dispatchers (``LocalSequentialExecutor`` and ``default_simulation_worker``) ask; the update that ends
        the move is ``tracked_move_completion_update``."""
        if entity.task.work_kind != "ENTITY_MOVE":
            return False
        if MovementCandidateSelector.tracked_move_complete(entity, entities, context) or must_collapse(entity.biological.sleep_debt):
            return True  # (a subject whose sleep debt reached the collapse line stops where it stands, decision 41)
        if MovementCandidateSelector.arrived_in_area(entity):
            return True  # a move ends on arriving (divergences 2.113, 2.274)
        return (not MovementCandidateSelector.is_decided_flight(entity)
                and MovementCandidateSelector._engaged_hostile_stops_walk(
                    entity, entities, index, MovementCandidateSelector.weighed_hostiles(entity), context))

    @staticmethod
    def holds_action_task(entity: "EntityState") -> bool:
        """True when ``entity`` is holding an action task (``ENTITY_ACT`` with a payload: ATTACK, SKILL, INTERACT, HOLD, ...) or has a running action record.

        An entity under an action does not move because of a navigation target left behind by an earlier decision: it moves
        only on a tick that sets a target of its own. Without this an ATTACK holder kept walking onto its target's tile, and
        sidestepped off adjacency every time the step was refused
        (TCK-20261007-A-WALKER-BESIDE-A-PERCEIVED-HOSTILE-KEEPS-STEPPING-AND-EATS-AN-OPPORTUNITY-ATTACK-PER-STEP)."""
        return entity.action is not None or (entity.task.work_kind == "ENTITY_ACT" and bool(entity.task.payload))

    @staticmethod
    def tracked_move_complete(entity: "EntityState", entities: Mapping[int, "EntityState"], context: Any = None) -> bool:
        """True when ``entity``'s held move has lost the entity it names, or is an entity-tracking move that has done its job.

        A held move that names an entity (``payload["target_id"]``) ends when that entity is dead, inactive or gone,
        whatever its movement mode or reason: a cover move named its threat and held for hundreds of ticks after it died.
        The remaining conditions below apply to entity-tracking moves only.

        An entity-tracking move is created by the tactical pass once and re-scheduled as movement every tick
        without re-entering the decision (docs/engine/kernel.md, the Sticky-Task Law), and arriving does not end
        it (the movement phase just stops moving), so it needs a completion condition of its own. Keyed on the
        target ENTITY's current state (``payload["target_id"]``), never on the navigation destination, which is a
        snapshot:

        * the target is dead, inactive or gone, so there is nothing left to track: left in place a live mover held
          the move for 16 to 986 ticks (measured; see the investigation of
          TCK-20261005-BRACKETING-REPOSITION-MOVES-ARE-EXCLUDED-FROM-THE-PURSUIT-COMPLETION-CONDITION);
        * combat positioning only (pursuit, intercept, bracketing, not kiting, which intends to hold range): the
          live target is already within the entity's attack reach, so the entity can choose ATTACK
          (TCK-20261005-ENTITIES-ARRIVE-ADJACENT-TO-A-LIVE-TARGET-AND-STILL-NEVER-ATTACK);
        * a group guard-obligation move only: the mover no longer shares the leader's group, so the obligation that
          created the move is gone (TCK-20261006-GROUP-GUARD-OBLIGATION-MOVE-OUTLIVES-ITS-LEADER). A leader merely
          pausing between interactions does not end it: INTERACT runs have gaps of up to 11 ticks, so that would flap.

        Which moves are tracked is decided by ``tracked_move_kind``. Other moves also carry a ``target_id`` (seeking
        cover) and keep their own lifecycle while that target lives. Reach is attack legality's distance rule, weather included
        (``LegalityServiceV2.in_attack_reach``, 2.270; ``context`` supplies the region); legality still arbitrates the
        actual attack when the brain re-decides.
        """
        tracked_id = entity.task.payload.get("target_id")
        if tracked_id is None:
            return False
        target = entities.get(tracked_id)
        if target is None or not target.lifecycle.active or not target.combat.alive:
            return True
        kind = MovementCandidateSelector.tracked_move_kind(entity)
        if kind is None:
            return False
        if kind == "guard_obligation":
            return entity.identity.group_id is None or entity.identity.group_id != target.identity.group_id
        if kind in ("kiting", "guard_ally"):
            return False
        return MovementCandidateSelector._target_in_attack_reach(entity, target, context)

    @staticmethod
    def _target_in_attack_reach(entity: "EntityState", target: "EntityState", context: Any = None) -> bool:
        # Attack legality's own distance rule (2.270), so pursuit completes exactly when the range allows an attack.
        dist = LegalityServiceV2.get_manhattan_dist(entity.navigation.position, target.navigation.position)
        return LegalityServiceV2.in_attack_reach(dist, LegalityServiceV2.effective_attack_range(entity, context))

    @staticmethod
    def tracked_move_kind(entity: "EntityState") -> Optional[str]:
        """The entity-tracking kind of ``entity``'s current move, or None when it is not one.

        Keyed on (movement mode, payload reason) because the tactical pass encodes bracketing as
        ``REPOSITION`` + reason ``BRACKETING``, kiting as ``RETREAT`` + reason ``KITING``, the group guard
        obligation as ``GUARD`` + reason ``CONTRACT_OBLIGATION_GUARD`` and guarding a wounded ally as ``GUARD`` +
        reason ``GUARDING_ALLY``: the mode alone also covers cover-seeking (``REPOSITION``) and plain retreats
        (``RETREAT``), which must keep their own lifecycle."""
        mode = entity.navigation.movement_mode
        reason = entity.task.payload.get("reason")
        if mode == MovementMode.PURSUE:
            return "pursuit"
        if mode == MovementMode.INTERCEPT:
            return "intercept"
        if mode == MovementMode.REPOSITION and reason == "BRACKETING":
            return "bracketing"
        if mode == MovementMode.RETREAT and reason == "KITING":
            return "kiting"
        if mode == MovementMode.GUARD and reason == "CONTRACT_OBLIGATION_GUARD":
            return "guard_obligation"
        if mode == MovementMode.GUARD and reason == "GUARDING_ALLY":
            return "guard_ally"
        return None

    @staticmethod
    def tracked_move_completion_update(entity: "EntityState") -> EntityUpdate:
        """The update that ends a tracked combat move: back to the idle task so the brain decides next, and no
        navigation target, because movement is driven by ``navigation.target`` and would otherwise keep
        walking the entity onto its target's tile. An empty payload on ``ENTITY_ACT`` is the existing
        idle-task encoding (scheduler.py ``is_idle_act``; pipeline_phases/actions.py)."""
        return EntityUpdate(
            entity_id=entity.id,
            navigation=NavigationUpdate(target_clear=True),
            task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}),
        )

    @staticmethod
    def end_overwritten_move(entity: "EntityState", update: EntityUpdate) -> EntityUpdate:
        """``update``, with the held ``ENTITY_MOVE`` ended (idle task) when it changes the movement mode and decides no task: whoever wrote the new mode
        replaced the walk, and the held task would re-emit its old point over it and stay untracked (``tracked_move_kind`` reads the mode). Navigation
        is left as the update has it, so the new target stands. It decides nothing; the apply rule is its one caller
        (``ApplyPath._apply_entity_update_to_dict``). A same-mode write is not covered: a pursuit's own target refresh has that shape."""
        nav, task = update.navigation, update.task
        if (entity.task.work_kind != "ENTITY_MOVE" or nav is None or nav.movement_mode_set is None
                or nav.movement_mode_set == entity.navigation.movement_mode
                or (task is not None and (task.work_kind_set is not None or task.payload_set is not None))):
            return update
        idle = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={})
        return replace(update, task=idle if task is None else replace(task, work_kind_set=idle.work_kind_set, payload_set=idle.payload_set))

    @staticmethod
    def select(
        state: AuthoritativeState,
        update: StateUpdate,
        candidates: Iterable[int],
        budget: int = 1000,
        scan_policy: ScanPolicy = ScanPolicy.FULL,
    ) -> tuple[int, ...]:
        index = MovementCandidateSelector.position_index(state.entities)
        urgent_selected: set[int] = set()
        normal_selected: list[int] = []

        dirty_movement_ids: set[int] = set()
        if update and update.dirty_set:
            dirty_movement_ids = update.dirty_set.movement_entities

        for e_id in candidates:
            entity = state.entities.get(e_id)
            if entity is None or not entity.lifecycle.active or not entity.combat.alive:
                continue

            ent_upd = update.entity_updates.get(e_id) if update else None
            if ent_upd and ent_upd.moved_this_tick:
                continue

            # Check effective target and movement mode
            nav_target = MovementCandidateSelector.movement_target(entity, ent_upd, state.entities, index, context=state)
            nav_upd = ent_upd.navigation if ent_upd else None
            mode = nav_upd.movement_mode_set if (nav_upd and nav_upd.movement_mode_set is not None) else entity.navigation.movement_mode

            # If no target or already at target, skip unconditionally
            if nav_target is None or entity.navigation.position == nav_target:
                continue

            # In force_full_scan, include all movable entities that have target != position as urgent
            if update and update.force_full_scan:
                urgent_selected.add(e_id)
                continue

            # Explicit inclusion bypasses (Urgent / Dirty work):
            # 1. Target changed in update
            target_changed = (ent_upd and ent_upd.navigation and ent_upd.navigation.target_set is not None)
            
            # 2. Movement dirty in dirty_set
            is_dirty = (e_id in dirty_movement_ids)

            # 3. Current tile is blocked
            tile_blocked = MovementCandidateSelector.is_static_position_blocked(state, entity.navigation.position)

            # 4. Interaction requires movement
            interaction_req = (ent_upd and ent_upd.action is not None) or entity.action is not None

            # 5. Strategic project requires movement
            strategic_req = (ent_upd and ent_upd.strategic is not None) or (entity.strategic and entity.strategic.current_project_id is not None)

            if target_changed or is_dirty or tile_blocked or interaction_req or strategic_req:
                urgent_selected.add(e_id)
                continue

            if scan_policy == ScanPolicy.EXACT_DIRTY:
                # Under heavy degraded mode, most non-urgent moves are skipped to shed work --
                # but this entity is known (from the check above) to have a real, unreached
                # target, so admit it on a sparse, bounded cadence instead of never (see
                # EXACT_DIRTY_STARVED_CADENCE_MODULO's own docstring).
                if (state.tick + e_id) % MovementCandidateSelector.EXACT_DIRTY_STARVED_CADENCE_MODULO != 0:
                    continue
                normal_selected.append(e_id)
                continue

            if mode == MovementMode.WANDER:
                modulo = 6 if scan_policy == ScanPolicy.THROTTLED else 3
                if (state.tick + e_id) % modulo != 0:
                    continue

            normal_selected.append(e_id)

        # Enforce budget while protecting urgent candidates
        if len(urgent_selected) + len(normal_selected) <= budget:
            final_set = urgent_selected.union(normal_selected)
        else:
            rem = max(0, budget - len(urgent_selected))
            final_set = urgent_selected.union(normal_selected[:rem])

        return tuple(sorted(final_set))

    @staticmethod
    def is_static_position_blocked(state: AuthoritativeState, pos: tuple[float, float]) -> bool:
        """True when the tile holds a compiled blocker: a blocked tile or a building."""
        tile = (int(pos[0]), int(pos[1]))
        if tile in getattr(state, "blocked_tiles", set()):
            return True
        for building in getattr(state, "buildings", {}).values():
            if tuple(building.position) == tile:
                return True
        return False
