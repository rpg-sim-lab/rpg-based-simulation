# Compliance IDs: COMB-028, COMB-046, COMB-047, COMB-048
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from src.core.lodging_rules import is_lodged, outside_entity
from src.core.movement_modes import MovementMode
from src.core.strategic import ContractKind, ContractStatus
from src.core.cognition_write import read_through_cognition
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    StrategicUpdate,
    StaminaUpdate,
)
from src.engine.apply import ApplyPath
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.closing_step import quarry_of
from src.engine.movement import MovementSystem, SlidingTick
from src.engine.policy import GovernorPolicy

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate


def _merge_move_update(existing: EntityUpdate | None, u_upd: EntityUpdate, movement_codes: dict[int, tuple[Any, Any]]) -> EntityUpdate:
    """``existing.merge(u_upd)``, except that a MOVE drops the failure code this same phase wrote for the body earlier in the tick.

    A move (a new position with the clear and no code: a yield displacement, or the body's own step) is the tick's movement outcome, so an own failed step
    that was followed by a displacement ends as "moved" and not as the old failure. Only a code THIS phase wrote is dropped (``movement_codes`` holds, per body,
    that code and the code the body carried BEFORE the phase's first write): a code from an earlier phase (an action) is not a movement outcome, so it is restored
    when the phase's own code goes, and it survives a move that wrote none (a code beats the clear)."""
    uid = u_upd.entity_id
    nav = u_upd.navigation
    before = None if existing is None or existing.navigation is None else existing.navigation.failure_reason
    merged = u_upd if existing is None else existing.merge(u_upd)
    if nav is None:
        return merged
    if nav.failure_reason is not None:
        pre = movement_codes[uid][1] if uid in movement_codes else before
        movement_codes[uid] = (nav.failure_reason, pre)
    elif u_upd.new_position is not None and nav.failure_reason_clear and uid in movement_codes:
        mnav = merged.navigation
        own, pre = movement_codes.pop(uid)
        if mnav is not None and mnav.failure_reason is not None and mnav.failure_reason == own:
            merged = replace(merged, navigation=replace(mnav, failure_reason=pre))
    return merged


def _already_settled_this_tick(ent_upd: EntityUpdate | None) -> bool:
    """True when a prior phase moved the entity, or this tick's update ends its walk (``navigation.target_clear``).

    A tracked combat move that reaches its target ends in ``MovementCandidateSelector.tracked_move_completion_update``,
    which clears the navigation target. This phase reads the tick-start ``entity.navigation.target``, so without this
    check the entity still took one more step toward a target it had just reached: a pursuer that arrived orthogonally
    adjacent sidestepped off adjacency on the completion tick, took an opportunity attack, and idled to the next brain
    cadence (TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED)."""
    if ent_upd is None:
        return False
    nav = ent_upd.navigation
    return ent_upd.moved_this_tick or bool(nav and nav.target_clear and nav.target_set is None)


def _killed_this_tick(entity: EntityState, ent_upd: EntityUpdate | None) -> bool:
    """True when the update merged for this body earlier in the tick (the actions phase) leaves it dead: the body with that
    update applied, by the one apply rule (``ApplyPath._apply_entity_update``, the call ``ActionRoutingPhase`` makes for its
    working entities), is not alive or not active. The loop's own liveness test reads the tick-start snapshot, which still says
    alive, so without this a body killed this tick took its queued step, the opportunity attack of that step killed it again,
    and the killer was paid a second KILL_REWARD (TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN)."""
    # Short-circuit: an update with no combat and no lifecycle part cannot change liveness, so the tick-start snapshot's answer stands and
    # the apply below (run per movement candidate per tick) is skipped for almost every mover.
    after = _applied_this_tick(entity, ent_upd)
    return after is not entity and (not after.combat.alive or not after.lifecycle.active)


def _applied_this_tick(entity: EntityState, ent_upd: EntityUpdate | None) -> EntityState:
    """The body with the update merged for it earlier in the tick applied (by the one apply rule, ``ApplyPath._apply_entity_update``), or ``entity``
    itself when that update has no combat and no lifecycle part and so cannot change its health or liveness (the short-circuit that keeps the apply off
    almost every mover). Its ``combat.hp`` is the health the body has left after the hits already resolved this tick: the opportunity attack of the
    body's own step is judged against it (TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-...)."""
    if ent_upd is None or (ent_upd.combat is None and ent_upd.lifecycle is None):
        return entity
    return ApplyPath._apply_entity_update(entity, ent_upd)


def _count_rejection(new_rejections_delta: dict[str, int], u_upd: EntityUpdate) -> None:
    """Record a movement step's navigation failure reason in the phase's rejection counts."""
    if u_upd.navigation and u_upd.navigation.failure_reason:
        reason_key = u_upd.navigation.failure_reason.value if hasattr(u_upd.navigation.failure_reason, "value") else str(u_upd.navigation.failure_reason)
        new_rejections_delta[reason_key] = new_rejections_delta.get(reason_key, 0) + 1


def _left_dead(entity: EntityState, applied: EntityState) -> bool:
    """True when `applied` (the body with its merged update applied; `entity` itself when nothing was merged) is dead or inactive."""
    return applied is not entity and (not applied.combat.alive or not applied.lifecycle.active)


def _dead_this_tick_seed(state: Any, refined_entity_updates: dict[int, EntityUpdate]) -> set[int]:
    """The bodies this tick's merged updates already leave dead. An opportunity attack never comes from one of them. The movement loop adds to the set as
    steps resolve (LIVE), so a mover killed by its own step earlier in the pass does not strike a later mover that was adjacent to it."""
    return {u_id for u_id, u_upd in refined_entity_updates.items() if (u_body := state.entities.get(u_id)) is not None and _killed_this_tick(u_body, u_upd)}


def _note_step_deaths(dead_this_tick: set[int], u_id: int, u_upd: EntityUpdate) -> None:
    """A step whose own group resolved on the applied hp ended the body (`alive_set` False is its answer, `resolve_multi_attack`) strikes nobody later in this pass; no apply is needed."""
    if u_upd.combat is not None and u_upd.combat.alive_set is False:
        dead_this_tick.add(u_id)


class MovementPhase:
    """
    Resolves position swap and movement routing.
    """

    @staticmethod
    def resolve_position_swaps(
        state: AuthoritativeState,
        update: StateUpdate,
    ) -> StateUpdate:
        """
        Resolve adjacent position swaps before normal movement routing.

        LAW:
            Two adjacent entities may exchange positions atomically when either:

                1. Mutual same-tick intent exists:
                    A's next step is B's current tile, and
                    B's next step is A's current tile.

                2. A valid accepted/active POSITION_SWAP contract exists:
                    One side wants the other side's tile, and the other side has
                    accepted a short-lived swap contract.
        """
        refined_entity_updates = dict(update.entity_updates)
        consumed_entities: set[int] = set()

        from src.engine.spatial_query import SpatialQueryService
        occ_map = SpatialQueryService.get_occupancy_map(state)

        next_step_cache = {}
        def get_next_step(ent):
            if ent.id not in next_step_cache:
                next_step_cache[ent.id] = MovementPhase._desired_next_step_for_swap(state, update, ent)
            return next_step_cache[ent.id]

        for a_id, a in state.entities.items():
            if a_id in consumed_entities:
                continue

            # Performance Optimization: Skip entities that are definitely not moving
            # (No target in state AND no navigation update this tick)
            ent_upd = refined_entity_updates.get(a_id)
            has_nav_upd = ent_upd and ent_upd.navigation and (ent_upd.navigation.target_set or ent_upd.navigation.path_set)
            if not a.navigation.target and not has_nav_upd:
                continue
            
            # Skip inactive/dead entities
            if not a.lifecycle.active or not a.combat.alive or is_lodged(a):  # (F3: a lodger is on no tile, so it is never a swap partner)
                continue

            a_next = get_next_step(a)
            if a_next is None:
                continue

            # Performance Optimization: The only entity 'a' could swap with is whoever currently occupies a_next
            b_id = occ_map.get((int(a_next[0]), int(a_next[1])))
            if b_id is None or b_id == a_id or b_id in consumed_entities:
                continue

            b = outside_entity(state.entities.get(b_id))  # (F3: a lodger is never a swap partner)
            if b is None:
                continue
                
            # Double check adjacency (Manhattan distance 1)
            a_pos = a.navigation.position
            b_pos = b.navigation.position
            dist = abs(a_pos[0] - b_pos[0]) + abs(a_pos[1] - b_pos[1])
            if dist != 1:
                continue

            if not MovementPhase._can_attempt_position_swap_pair(
                state,
                a,
                b,
            ):
                continue

            a_old = a.navigation.position
            b_old = b.navigation.position

            b_next = get_next_step(b)

            mutual_swap = (
                a_next == b_old
                and b_next == a_old
            )

            active_contract = None

            if not mutual_swap:
                if a_next == b_old:
                    active_contract = MovementPhase._find_valid_position_swap_contract(
                        state=state,
                        requester_id=a_id,
                        responder_id=b_id,
                    )
                elif b_next == a_old:
                    active_contract = MovementPhase._find_valid_position_swap_contract(
                        state=state,
                        requester_id=b_id,
                        responder_id=a_id,
                    )

            if not mutual_swap and active_contract is None:
                continue

            if not MovementPhase._position_swap_destinations_are_safe(
                state,
                a_old,
                b_old,
            ):
                continue

            # Apply atomic swap.
            refined_entity_updates[a_id], refined_entity_updates[b_id] = MovementPhase._swap_updates(
                state, a, b, refined_entity_updates.get(a_id, EntityUpdate(entity_id=a_id)), refined_entity_updates.get(b_id, EntityUpdate(entity_id=b_id)),
            )

            if active_contract is not None:
                MovementPhase._mark_position_swap_contract_fulfilled(
                    refined_entity_updates,
                    active_contract,
                )

            consumed_entities.add(a_id)
            consumed_entities.add(b_id)

        return replace(
            update,
            entity_updates=refined_entity_updates,
        )

    @staticmethod
    def route_movement_intent(
        state: AuthoritativeState,
        update: StateUpdate,
    ) -> StateUpdate:
        """
        Route normal navigation intent via MovementSystem.
        Optimized v3: reduced dictionary copies and avoided sorted() overhead.
        """
        # Start with entity_updates already present in the update
        refined_entity_updates = dict(update.entity_updates)
        new_rejections_delta = dict(update.rejections_delta)
        
        from src.engine.spatial_query import SpatialQueryService
        live_occ_map = dict(SpatialQueryService.get_occupancy_map(state))
        live_claims = set()
        
        # Populate live claims with already updated positions from prior phases or Pass 0
        for ent_upd in refined_entity_updates.values():
            if ent_upd.new_position is not None:
                u_ent = state.entities.get(ent_upd.entity_id)
                if u_ent:
                    old_pos = (int(u_ent.navigation.position[0]), int(u_ent.navigation.position[1]))
                    if old_pos in live_occ_map and live_occ_map[old_pos] == ent_upd.entity_id:
                        del live_occ_map[old_pos]
                new_pos = (int(ent_upd.new_position[0]), int(ent_upd.new_position[1]))
                live_claims.add(new_pos)
                live_occ_map[new_pos] = ent_upd.entity_id

        object.__setattr__(state, "_occupancy_map_cache", live_occ_map)
        object.__setattr__(state, "transient_claims", live_claims)
        
        policy = getattr(update, "current_policy_set", None) or GovernorPolicy()
        position_index = MovementCandidateSelector.position_index(state.entities)
        selected_ids = MovementCandidateSelector.select(
            state, update, state.entities.keys(), 
            budget=policy.movement_budget, 
            scan_policy=policy.scan_policy,
        )
        
        # Record candidate count for observability
        sub_costs = dict(update.sub_phase_costs) if getattr(update, "sub_phase_costs", None) is not None else {}
        metric_counters = dict(update.metric_counters) if getattr(update, "metric_counters", None) is not None else {}
        metric_counters["movement_candidates"] = len(selected_ids)
        
        dead_this_tick = _dead_this_tick_seed(state, refined_entity_updates)  # LIVE: steps add to it below
        movement_codes: dict[int, tuple[Any, Any]] = {}  # per body: the code THIS phase last wrote, and the code it carried before the phase's first write
        # Unified Pass over selected candidate IDs
        for e_id in selected_ids:
            ent_upd = refined_entity_updates.get(e_id)
            entity = state.entities.get(e_id)
            if not entity or not entity.lifecycle.active:
                continue
            applied = _applied_this_tick(entity, ent_upd)
            if _left_dead(entity, applied):
                continue  # killed earlier this tick: no move, so no second opportunity-attack kill and no second reward
            
            # Already moved by a prior phase or position swap, or its walk ends this tick?
            if _already_settled_this_tick(ent_upd):
                continue
                
            # Determine target and mode (prefer update if present). With no fresh decision this tick the stored target is a
            # snapshot of an earlier decision: it is live-refreshed for an entity-tracking move (TCK-20260809-COMBAT-PURSUIT-PER-
            # TICK-TRACE, TCK-20260810-COMBAT-PURSUIT-STALE-TARGET-SNAPSHOT-NEVER-RETARGETS) and ignored for an entity holding an
            # action task, which moves only on a tick that sets a target. MovementCandidateSelector.select uses the same rule.
            nav_target = MovementCandidateSelector.movement_target(entity, ent_upd, state.entities, position_index, context=state)

            if not nav_target or entity.navigation.position == nav_target:
                continue

            mode = ent_upd.navigation.movement_mode_set if (ent_upd and ent_upd.navigation and ent_upd.navigation.movement_mode_set is not None) else entity.navigation.movement_mode

            # TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER: `entity` above is `state.entities.get
            # (e_id)` -- the tick-START snapshot, unlike ActionRoutingPhase's own sliding-state
            # working copy (src/engine/pipeline_phases/actions.py), which materializes every prior-
            # this-tick EntityUpdate onto its working entities before dispatching action handlers.
            # MovementSystem.resolve_move() has no such materialization and no access to `update`
            # at all, so its own real FLED-learning write (apply_fled_learning() in
            # src/engine/movement.py, reading/writing `entity.cognition`) would silently discard
            # whatever an EARLIER same-tick phase (e.g. memory_update, which runs before
            # movement_routing) already staged in `cognition_bundle_set` for this entity --
            # `EntityUpdate.merge()`'s own cognition_bundle_set field is a whole-object replace,
            # not a per-subfield merge (src/core/updates.py), and `existing.merge(u_upd)` below
            # would apply that replace with the newer, cognition-stale write. Patch only the
            # `.cognition` field here (not a full ApplyPath._apply_entity_update() merge, which
            # would prematurely apply movement-specific fields this loop itself still needs to
            # compute) so resolve_move() builds its own real correction on top of the actual
            # current-tick cognition rather than the stale snapshot.
            base_cognition = read_through_cognition(entity.cognition, ent_upd)
            if base_cognition is not entity.cognition:
                entity = replace(entity, cognition=base_cognition)

            move_updates = MovementSystem.resolve_move(state, entity, nav_target, mode=mode, sliding=SlidingTick(None if applied is entity else applied, frozenset(dead_this_tick), quarry_of(entity, mode, state.entities, refined_entity_updates, dead_this_tick)))
            for u_id, u_upd in move_updates.items():
                existing = refined_entity_updates.get(u_id)
                if existing is not None and existing.new_position is not None and u_upd.new_position is not None:
                    prev_new_pos = (int(existing.new_position[0]), int(existing.new_position[1]))
                    next_new_pos = (int(u_upd.new_position[0]), int(u_upd.new_position[1]))
                    if prev_new_pos != next_new_pos:
                        if prev_new_pos in live_occ_map and live_occ_map[prev_new_pos] == u_id:
                            del live_occ_map[prev_new_pos]
                        if prev_new_pos in live_claims:
                            live_claims.discard(prev_new_pos)

                refined_entity_updates[u_id] = _merge_move_update(existing, u_upd, movement_codes)
                _note_step_deaths(dead_this_tick, u_id, u_upd)

                if u_upd.new_position is not None:
                    u_ent = state.entities.get(u_id)
                    if u_ent:
                        old_pos = (int(u_ent.navigation.position[0]), int(u_ent.navigation.position[1]))
                        if old_pos in live_occ_map and live_occ_map[old_pos] == u_id:
                            del live_occ_map[old_pos]
                    new_pos = (int(u_upd.new_position[0]), int(u_upd.new_position[1]))
                    live_occ_map[new_pos] = u_id
                    live_claims.add(new_pos)
                
                _count_rejection(new_rejections_delta, u_upd)

        try:
            object.__setattr__(state, "_occupancy_map_cache", live_occ_map)
            object.__setattr__(state, "transient_claims", live_claims)
        except AttributeError:
            pass
            
        return replace(update, entity_updates=refined_entity_updates, rejections_delta=new_rejections_delta, sub_phase_costs=sub_costs, metric_counters=metric_counters)

    # --- Helpers ---

    @staticmethod
    def _swap_updates(state: AuthoritativeState, a: EntityState, b: EntityState, a_existing: EntityUpdate, b_existing: EntityUpdate) -> tuple[EntityUpdate, EntityUpdate]:
        """Each side moves onto the other's tile and pays the step time of that tile (D75), merged onto its update so far this tick."""
        a_old, b_old = a.navigation.position, b.navigation.position
        a_swap = MovementPhase._build_position_swap_entity_update(
            entity=a, new_position=b_old, tick=state.tick,
            step_ready_tick=MovementSystem._step_ready_tick(a, True, b_old, state.tick, state),
        )
        b_swap = MovementPhase._build_position_swap_entity_update(
            entity=b, new_position=a_old, tick=state.tick,
            step_ready_tick=MovementSystem._step_ready_tick(b, True, a_old, state.tick, state),
        )
        return a_existing.merge(a_swap), b_existing.merge(b_swap)

    @staticmethod
    def _can_attempt_position_swap_pair(
        state: AuthoritativeState,
        a: EntityState,
        b: EntityState,
    ) -> bool:
        if not a.lifecycle.active or not b.lifecycle.active:
            return False
        if not a.combat.alive or not b.combat.alive:
            return False
        if a.navigation.movement_mode == MovementMode.HOLD:
            return False
        if b.navigation.movement_mode == MovementMode.HOLD:
            return False
        # Terrain cost is time (D75): an entity still taking its previous step does not swap either.
        if state.tick < a.navigation.step_ready_tick or state.tick < b.navigation.step_ready_tick:
            return False
        a_pos = a.navigation.position
        b_pos = b.navigation.position
        dist = abs(a_pos[0] - b_pos[0]) + abs(a_pos[1] - b_pos[1])
        return dist == 1

    @staticmethod
    def _desired_next_step_for_swap(
        state: AuthoritativeState,
        update: StateUpdate,
        entity: EntityState,
    ) -> tuple[float, float] | None:
        ent_upd = update.entity_updates.get(entity.id)
        if ent_upd and ent_upd.new_position is not None:
            return tuple(ent_upd.new_position)
        target_pos = None
        if ent_upd and ent_upd.navigation and ent_upd.navigation.target_set is not None:
            target_pos = ent_upd.navigation.target_set
        if target_pos is None and ent_upd and ent_upd.task and ent_upd.task.payload_set:
            payload = ent_upd.task.payload_set
            if "target_position" in payload:
                target_pos = payload["target_position"]
        if target_pos is None:
            target_pos = entity.navigation.target
        if target_pos is None:
            return None
        return MovementPhase._next_manhattan_step(
            entity.navigation.position,
            tuple(target_pos),
        )

    @staticmethod
    def _next_manhattan_step(
        current_pos: tuple[float, float],
        target_pos: tuple[float, float],
    ) -> tuple[float, float] | None:
        if current_pos == target_pos:
            return None
        dx = target_pos[0] - current_pos[0]
        dy = target_pos[1] - current_pos[1]
        if abs(dx) + abs(dy) <= 1:
            return target_pos
        if abs(dx) > abs(dy):
            return (
                current_pos[0] + (1.0 if dx > 0 else -1.0),
                current_pos[1],
            )
        return (
            current_pos[0],
            current_pos[1] + (1.0 if dy > 0 else -1.0),
        )

    @staticmethod
    def _find_valid_position_swap_contract(
        state: AuthoritativeState,
        requester_id: int,
        responder_id: int,
    ):
        requester = state.entities.get(requester_id)
        responder = state.entities.get(responder_id)
        if requester is None or responder is None:
            return None
        candidates = []
        for owner in (requester, responder):
            candidates.extend(owner.strategic.contracts.values())
        for contract in candidates:
            if contract.kind != ContractKind.POSITION_SWAP:
                continue
            if contract.status not in (ContractStatus.ACCEPTED, ContractStatus.ACTIVE):
                continue
            if contract.expiry_tick != -1 and state.tick > contract.expiry_tick:
                continue
            contract_pair = {contract.source_id, contract.target_id}
            if contract_pair != {requester_id, responder_id}:
                continue
            if not MovementPhase._position_swap_contract_terms_match(state, contract):
                continue
            return contract
        return None

    @staticmethod
    def _position_swap_contract_terms_match(state: AuthoritativeState, contract) -> bool:
        source = state.entities.get(contract.source_id)
        target = state.entities.get(contract.target_id)
        if source is None or target is None:
            return False
        expected = {
            "source_from": source.navigation.position,
            "source_to": target.navigation.position,
            "target_from": target.navigation.position,
            "target_to": source.navigation.position,
        }
        for key, expected_pos in expected.items():
            if key not in contract.terms:
                continue
            actual_pos = tuple(contract.terms[key])
            if actual_pos != expected_pos:
                return False
        return True

    @staticmethod
    def _position_swap_destinations_are_safe(
        state: AuthoritativeState,
        a_old: tuple[float, float],
        b_old: tuple[float, float],
    ) -> bool:
        return (
            not MovementCandidateSelector.is_static_position_blocked(state, a_old)
            and not MovementCandidateSelector.is_static_position_blocked(state, b_old)
        )

    @staticmethod
    def _build_position_swap_entity_update(
        entity: EntityState,
        new_position: tuple[float, float],
        step_ready_tick: float | None = None,
        tick: int | None = None,
    ) -> EntityUpdate:
        # Movement no longer costs readiness -- see the matching note in
        # MovementSystem.resolve_move (src/engine/movement.py)
        # (TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-DECOUPLE). Stamina (below) already
        # covers movement fatigue.
        return EntityUpdate(
            entity_id=entity.id,
            new_position=new_position,
            moved_this_tick=True,
            navigation=NavigationUpdate(
                moved_recently_set=True,
                last_moved_tick_set=tick,  # PERC-02: each side of a swap moved onto the other's tile this tick (a move stamps last_moved_tick)
                failure_reason_clear=True,  # a swap is a move: it carries the clear and no failure code
                wait_count_delta=-entity.navigation.wait_count,
                oscillation_count_delta=-entity.navigation.oscillation_count,
                last_position_set=entity.navigation.position,
                clear_path=True,
                step_ready_tick_set=step_ready_tick,
            ),
            stamina_update=StaminaUpdate(
                current_delta=-entity.stamina.MOVE_COST,
            ),
            property_updates={
                "movement_resolution": "POSITION_SWAP",
            },
        )

    @staticmethod
    def _mark_position_swap_contract_fulfilled(
        refined_entity_updates: dict[int, EntityUpdate],
        contract,
    ) -> None:
        fulfilled_contract = replace(
            contract,
            status=ContractStatus.FULFILLED,
        )
        for entity_id in (contract.source_id, contract.target_id):
            existing = refined_entity_updates.get(
                entity_id,
                EntityUpdate(entity_id=entity_id),
            )
            current_strategic = existing.strategic or StrategicUpdate()
            contract_update = StrategicUpdate(
                contracts_add_or_update=[fulfilled_contract],
            )
            refined_entity_updates[entity_id] = replace(
                existing,
                strategic=current_strategic.merge(contract_update),
            )
