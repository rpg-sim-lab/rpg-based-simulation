# Compliance IDs: AUTH-022, COMBAT-008, COMBAT-009, COMBAT-011, COMBAT-014, COMBAT-015, COMBAT-021, COMBAT-024, COMBAT-025, COMBAT-044, COMBAT-056, COMBAT-057, COMBAT-058, COMBAT-059, COMBAT-067, COMBAT-068, COMBAT-069, PROG-090, PROG-091, RES-028, SOC-049, STRAT-041, STRAT-042, STRAT-055, STRAT-057, STRAT-093, WORLD-023, WORLD-024, WORLD-026, WORLD-033, WORLD-034, WORLD-069, WORLD-071, WORLD-088, WORLD-094, WORLD-095, WORLD-096, WORLD-098, WORLD-101, WORLD-119, WORLD-139, WORLD-140, WORLD-141, WORLD-142, WORLD-143, WORLD-144, WORLD-145, WORLD-146, WORLD-147, WORLD-148, WORLD-149, WORLD-150, WORLD-151, WORLD-152, WORLD-153, WORLD-154, WORLD-155, WORLD-156, WORLD-157, WORLD-158, WORLD-159, WORLD-161, WORLD-162, WORLD-163, WORLD-165, WORLD-166, WORLD-167, WORLD-168, WORLD-169, WORLD-174, WORLD-175, WORLD-176, WORLD-177, WORLD-178, WORLD-179, WORLD-180, WORLD-181, WORLD-182, WORLD-183, WORLD-184, WORLD-185, WORLD-186, WORLD-187, WORLD-188, WORLD-189, WORLD-190, WORLD-191, WORLD-192, WORLD-193, WORLD-194, WORLD-195, WORLD-196, WORLD-197, WORLD-198, WORLD-199, WORLD-200, WORLD-201, WORLD-204, WORLD-205, WORLD-206, WORLD-221, WORLD-230, WORLD-231, WORLD-232, WORLD-233, WORLD-234, WORLD-235, WORLD-236, WORLD-237, WORLD-238, WORLD-239, WORLD-240, WORLD-241, WORLD-242, WORLD-243, WORLD-244, WORLD-245, WORLD-246, WORLD-249
# Compliance IDs: COMB-009, COMB-010, COMB-011, COMB-012, COMB-188, COMB-189, COMB-190, COMB-199, COMB-201, COMB-202, COMB-203, COMB-204, COMB-205, COMB-206, COMB-207, COMB-208, COMB-211, COMB-212, COMB-213, COMB-214, COMB-219, COMB-220, COMB-221, COMB-222, COMB-223, COMB-224, COMB-225, COMB-226, COMB-231, COMB-232, COMB-233, COMB-234, COMB-235, COMB-236, COMB-238, COMB-239, COMB-240, COMB-241, COMB-242, COMB-243, COMB-272, COMB-273
# src/engine/movement.py
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Dict, FrozenSet, List, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.wayround_settings import WayroundSettings, wayround_settings
from src.core.arrival import has_arrived
from src.core.enums import ReasonCode
from src.core.giveup_records import GiveUpRecord
from src.core.movement_modes import MovementMode
from src.core.navigation_experience import (
    NavCause,
    NeedService,
    RingEvidence,
    ring_evidence_of,
)
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    StaminaUpdate,
)
from src.engine.building_services import SERVICE_KINDS
from src.engine.closing_step import (
    REROUTE_WAIT_COUNT,
    Quarry,
    came_into_reach,
    waits_for_claim,
)
from src.engine.combat import CombatResolutionSystem
from src.engine.felt_swing import felt_lethal_attacker
from src.engine.legality import LegalityServiceV2
from src.engine.movement_cache import MovementPlan, MovementPlanKey
from src.engine.mover_checks import verify_mover
from src.engine.route_search import route_next_step
from src.engine.rpg_depth import TerrainCostService
from src.engine.service_reach import service_tile
from src.engine.walking_clock import step_start, step_ticks
from src.systems.world_systems.navigation import NavigationSystem
from src.world.environment import EnvironmentService

if TYPE_CHECKING:
    from src.core.state import EntityState, NavigationComponent

# A step rejected for one of these reasons failed because the destination tile is static terrain or a building footprint,
# not because another entity stands there (that is OCCUPANCY_VIOLATION).
_UNENTERABLE_TILE_REASONS = (ReasonCode.PATH_NOT_FOUND, ReasonCode.BUILDING_OBSTRUCTION)


def need_services_at(state_or_context: Any, anchor: Tuple[int, int]) -> FrozenSet[NeedService]:
    """The needs the building in reach of ``anchor`` serves (an inn: EAT and REST; a home: REST), or the empty set: a pure read through main's building-kind table, taken at the give-up and carried on its record. It reads
    the building map the serial state and a worker's read-only packet both carry, so the two paths agree."""
    return frozenset(NeedService(action) for action in ("EAT", "REST") if service_tile(state_or_context, (int(anchor[0]), int(anchor[1])), SERVICE_KINDS[action]) is not None)


@dataclass(frozen=True, slots=True)
class StepQuery:
    """What the sidestep and way-round search asks about: the ``step`` that was rejected (or the looped step), the ``target_pos`` it was walking to, the ``move_speed_mult`` the legality check uses, and, for a move that
    closes on a body, that body's ``quarry_id`` (else None, and None when it stands on the step). Read only."""
    step: Tuple[float, float]
    target_pos: Tuple[float, float]
    move_speed_mult: float
    quarry_id: Optional[int] = None


def is_evasive_flight(mode: MovementMode, style: int) -> bool:
    """A retreat by an EVASIVE (style 2) mover is a disengagement the free swing (COMB-009) cannot reach. The one predicate movement and the flight guard share."""
    return mode == MovementMode.RETREAT and style == 2


def live_action_style(entity: "EntityState", state_or_context: Any) -> int:
    """The action style the entity fights in now: the frozen construction-time field, or, with ENABLE_HABIT_BIAS_ACTION_STYLE ON, the style re-derived
    from habit-biased bravery (TCK-20260831-HABIT-BIAS-WIRING). Must stay synchronized with the identical re-derivation in tactical.py:evaluate_entity_intent
    (SUB-381). `state_or_context` is typed Any, so the flag read falls back safely to OFF if feature_flags is absent."""
    style = entity.combat.action_style
    flags = getattr(state_or_context, "feature_flags", None) or {}
    if flags.get("ENABLE_HABIT_BIAS_ACTION_STYLE", "OFF") == "ON":
        from src.content_semantics.personality import get_action_style_for_bravery
        from src.domains.emotion.habit_service import (
            HABIT_PATTERN_COMBAT_ENGAGEMENT,
            HabitBiasService,
        )
        effective_bravery = HabitBiasService.apply_habit_bias(
            entity.cognition.memory.habit,
            [HABIT_PATTERN_COMBAT_ENGAGEMENT],
            entity.identity.personality.bravery,
        )
        effective_bravery = max(0.0, min(1.0, effective_bravery))
        style = get_action_style_for_bravery(effective_bravery)
    return style


# 2.213 (COMB-356): the way-round law's two numbers live in data (data/content/movement/wayround_settings.yaml, a catalog family, so they are part of the run's identity): the step limit before the
# oscillation replan is the real one (rpg-designer 2026-11-17, N = 2) and the quiet window, the longest gap between two events of one pursuit, past which the next event opens a fresh count (200 ticks).
# They are read from the warmed catalog, never from the file at tick time, and bound per catalog: one provider call per way-round EVENT (never per entity per tick), the result cached against the catalog
# object it came from and re-read when the warmed catalog is a different one (so the cache is never hidden durable state); `WAYROUND_LIMIT` and `WAYROUND_QUIET_TICKS` remain importable names that
# resolve to the bound values.
_WAYROUND: Optional[Tuple[object, WayroundSettings]] = None


def _wayround() -> WayroundSettings:
    """The way-round settings of the CURRENT warmed catalog: the cached value while the catalog is the same object, a fresh read when it is not."""
    global _WAYROUND
    cat = warmed_catalog()
    if _WAYROUND is None or _WAYROUND[0] is not cat:
        _WAYROUND = (cat, wayround_settings(cat))
    return _WAYROUND[1]


def __getattr__(name: str) -> int:
    """Module attributes WAYROUND_LIMIT and WAYROUND_QUIET_TICKS (PEP 562): the bound values."""
    if name == "WAYROUND_LIMIT":
        return _wayround().limit
    if name == "WAYROUND_QUIET_TICKS":
        return _wayround().quiet_ticks
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def wayround_after_event(nav: "NavigationComponent", target_tile: Tuple[int, int], dist_now: int, current_tick: int) -> Tuple[int, int, Tuple[int, int]]:
    """The way-round count, best distance and anchor after one oscillation event (F1, amends 2.213).

    The count continues while it is open, the target is within one tile (Chebyshev) of the tile it opened on, and the last event is at most the quiet window (`wayround_quiet_ticks`) ago; otherwise a fresh
    count opens on this target (count 1, the distance now, this tile). A step closer than the best seen is progress: the count restarts at 1 and the anchor stays."""
    best, anchor, last_ev = nav.wayround_best_distance, nav.wayround_anchor, nav.wayround_last_tick
    if nav.wayround_count <= 0 or best is None or anchor is None or last_ev is None or current_tick - last_ev > _wayround().quiet_ticks:
        return 1, dist_now, target_tile
    kept = (int(anchor[0]), int(anchor[1]))
    if max(abs(target_tile[0] - kept[0]), abs(target_tile[1] - kept[1])) > 1:
        return 1, dist_now, target_tile
    if dist_now < best:
        return 1, dist_now, kept
    return nav.wayround_count + 1, best, kept


@dataclass(frozen=True)
class OscReplanOutcome:
    """What an oscillation replan decided (``MovementSystem._oscillation_replan``): the step to take instead (None when it gave up), the counter resets, and the way-round count to store."""
    effective_target: Optional[Tuple[float, float]]
    osc_delta: int
    wait_delta: int
    wayround_set: Optional[Tuple[int, int, Tuple[int, int], int]]
    gave_up: bool
    giveup_record: Optional[GiveUpRecord] = None  # F2: the typed record of the give-up (anchor = the tile the pursuit's count opened on, else this target's tile; the tick), None unless it gave up
    arrived: bool = False  # the count ran out while the body is ARRIVED at the walk's nav target (`has_arrived`): not a give-up, the walk simply ends (owner #715 7128509663, "arrived never fails")


def _place_occupied(target_tile: Tuple[int, int], entity: EntityState, state_or_context: Any) -> bool:
    """True when another body (never the subject) stands on the target tile or on any tile within Chebyshev 1 of it: the place's own one-ring, the radius of `near_anchor`. The existing `get_occupant`, no new occupancy rule."""
    return any(LegalityServiceV2.get_occupant((target_tile[0] + dx, target_tile[1] + dy), state_or_context, ignore_entity_id=entity.id) is not None for dx in (-1, 0, 1) for dy in (-1, 0, 1))


@dataclass(frozen=True, slots=True)
class SlidingTick:
    """What the movement phase knows about the tick so far, handed to `MovementSystem.resolve_move` beside the tick-start mover: `defender` is the mover's body with
    its merged update applied (None: nothing merged for it), so an opportunity attack on it is judged on the health it has left after the hits already resolved this tick;
    `dead` is the set of bodies this tick's merged updates (and the earlier steps of this pass) already left dead: none of them strikes; `quarry` is where the body a closing move
    is after stands now (``quarry_of``). Defaults keep every other caller as it was."""
    defender: Optional[EntityState] = None
    dead: frozenset = frozenset()
    quarry: Optional[Quarry] = None


def _step_query(step: Tuple[float, float], target_pos: Tuple[float, float], move_speed_mult: float, sliding: Optional[SlidingTick]) -> StepQuery:
    """The query of a rejected or looped step, with the id of the body the move closes on when it closes on one. No id when that body stands on the step
    itself: it then counts like any hostile."""
    quarry = None if sliding is None else sliding.quarry
    quarry_id = None if quarry is None or (int(step[0]), int(step[1])) == quarry.at else quarry.body_id
    return StepQuery(step, target_pos, move_speed_mult, quarry_id)


def _resolve_opportunity_group(updates: Dict[int, EntityUpdate], entity: EntityState, engaged_hostiles: Any, state_or_context: Any, sliding: Optional[SlidingTick]) -> None:
    """The opportunity attack of a step (Milestone 8 P0): the engaged hostiles that are not already dead this tick strike the mover as one group, resolved on `sliding.defender`
    (the health left after the hits already taken), and the reward lifts onto the group's primary attacker. Writes into `updates`."""
    entities = getattr(state_or_context, 'entities', {})
    defender = sliding.defender if sliding is not None and sliding.defender is not None else entity
    attackers = []
    for eid in engaged_hostiles:
        attacker = entities.get(eid)
        # A body this tick's merged updates already left dead strikes nobody (ch02: no move, no attack; "A kill is final within the tick").
        # `engaged_hostiles` itself stays the tick-start list: the evasive flight and the felt-lethal hold read it as it is.
        if attacker and (sliding is None or attacker.id not in sliding.dead): attackers.append(attacker)

    if attackers:
        # The mover is judged on the health it has left after the hits already resolved this tick (its tick-start body with its merged
        # update applied, `defender`), so two hits that are only lethal together end it here as a DEFEAT with one reward to the group's
        # primary attacker, not as a body at hp 0 that is still alive. Everything else in this method reads the tick-start `entity`.
        combat_update = CombatResolutionSystem.resolve_multi_attack(
            attackers, defender, state_or_context, is_opportunity_attack=True, is_lethal=False
        )
        # No lifecycle update is lifted here: a terminal DEFEAT (is_lethal=False) is classified
        # and recorded by resolve_lifecycle from the persisted outcome_kind, which
        # synthesizes its own LifecycleUpdate (TCK-20261001-RETIRE-HERO-REBIRTH-...).
        updates[entity.id] = EntityUpdate(entity_id=entity.id, combat=combat_update)

        # combat_update.resource_transfers rewards whoever defeated `entity` (the
        # attackers), not `entity` itself — must be lifted onto the attacker's own
        # top-level EntityUpdate.resource_transfers, the only field
        # ResourceTransactionSystem.resolve_all() reads (src/engine/economy.py:58).
        # Left un-lifted, the reward was silently orphaned inside a nested CombatUpdate
        # that nothing ever reads back out. attacker_id follows the same "first attacker"
        # attribution convention already used for multi-attacker kills elsewhere
        # (src/observability/event_shapers.py:158).
        if combat_update.resource_transfers and combat_update.attacker_id is not None:
            reward_upd = EntityUpdate(
                entity_id=combat_update.attacker_id,
                resource_transfers=combat_update.resource_transfers,
            )
            existing_attacker_upd = updates.get(combat_update.attacker_id)
            updates[combat_update.attacker_id] = (
                existing_attacker_upd.merge(reward_upd) if existing_attacker_upd else reward_upd
            )


class MovementSystem:
    """ Authoritative handler for grid-based movement in V2. """

    @staticmethod
    def _has_arrived_beside_unenterable_target(
        entity: EntityState,
        next_step: Tuple[float, float],
        target_pos: Tuple[float, float],
        reason_code: Optional[ReasonCode],
    ) -> bool:
        """
        TCK-20261007-WALK-TO-A-BUILDING-NEVER-ARRIVES-SO-REST-AND-EAT-ARE-NEVER-DISPATCHED: the walk's own destination tile cannot
        be entered (a building or a blocked tile), and the entity already stands orthogonally beside it (MOV-07), so the walk is
        over. Without this the sidestep ladder moved it off the adjacent tile and the planner moved it back, every tick, so it
        never stayed where the tactical pass dispatches the building's service. An obstacle anywhere else on the way is not an
        arrival: the rejected step must BE the destination tile.
        """
        if reason_code not in _UNENTERABLE_TILE_REASONS:
            return False
        target_tile = (int(target_pos[0]), int(target_pos[1]))
        if (int(next_step[0]), int(next_step[1])) != target_tile:
            return False
        x, y = entity.navigation.position
        return abs(int(x) - target_tile[0]) + abs(int(y) - target_tile[1]) == 1

    @staticmethod
    def _find_sidestep(
        entity: EntityState,
        query: StepQuery,
        state_or_context: Any,
        refusals: Optional[List[ReasonCode]] = None,
    ) -> Optional[Tuple[float, float]]:
        """The first legal orthogonal sidestep around a rejected step (3.1 of the congestion ladder), or None."""
        effective_target, target_pos, move_speed_mult = query.step, query.target_pos, query.move_speed_mult
        x, y = entity.navigation.position
        dx = effective_target[0] - x
        dy = effective_target[1] - y
        sidesteps = []
        if dx != 0:
            sidesteps = [(x, y + 1), (x, y - 1)]
        elif dy != 0:
            sidesteps = [(x + 1, y), (x - 1, y)]

        # Threat-aware sorting: Prefer tiles that don't trigger OAs. The body a closing move is after does not count: a tile beside it is where the move is going.
        sidesteps.sort(key=lambda p: (
            sum(1 for h in LegalityServiceV2.get_engaged_hostiles_at_pos(p, entity, state_or_context) if h != query.quarry_id),
            LegalityServiceV2.get_manhattan_dist(p, target_pos)
        ))
        for side_tile in sidesteps:
            s_ok, why = LegalityServiceV2.verify_movement_legality(
                entity, side_tile, state_or_context, move_speed_mult=move_speed_mult
            )
            if s_ok:
                return side_tile
            if refusals is not None:
                refusals.append(why)  # the legality refusal of this ring tile: the give-up's evidence (the #996 rework), no new world read
        return None

    @staticmethod
    def _find_reroute(entity: EntityState, target_pos: Tuple[float, float], state_or_context: Any, move_speed_mult: float) -> Optional[Tuple[float, float]]:
        """The legal orthogonal neighbour nearest the target (3.3 of the congestion ladder), or None."""
        x, y = entity.navigation.position
        ring = sorted(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)), key=lambda t: LegalityServiceV2.get_manhattan_dist(t, target_pos))
        for tile in ring:
            if LegalityServiceV2.verify_movement_legality(entity, tile, state_or_context, move_speed_mult=move_speed_mult)[0]:
                return tile
        return None

    @staticmethod
    def _find_way_round_loop(
        entity: EntityState,
        query: StepQuery,
        state_or_context: Any,
        refusals: Optional[List[ReasonCode]] = None,
    ) -> Optional[Tuple[float, float]]:
        """The legal tile that gets an A-B oscillation out of the loop, or None: the sidestep around the looped step (3.1), else the nearest legal orthogonal
        neighbour to the target (3.3), never the tile just left (``query.step``, the looped step) and never the current tile."""
        looped_step, target_pos, move_speed_mult = query.step, query.target_pos, query.move_speed_mult
        here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
        side_tile = MovementSystem._find_sidestep(entity, query, state_or_context, refusals)
        if side_tile is not None and (int(side_tile[0]), int(side_tile[1])) != (int(looped_step[0]), int(looped_step[1])):
            return side_tile
        x, y = entity.navigation.position
        ring = sorted(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)), key=lambda t: LegalityServiceV2.get_manhattan_dist(t, target_pos))
        for tile in ring:
            if (int(tile[0]), int(tile[1])) in {here, (int(looped_step[0]), int(looped_step[1]))}:
                continue
            ok, why = LegalityServiceV2.verify_movement_legality(entity, tile, state_or_context, move_speed_mult=move_speed_mult)
            if ok:
                return tile
            if refusals is not None:
                refusals.append(why)
        return None

    @staticmethod
    def _oscillation_replan(
        entity: EntityState,
        query: StepQuery,
        state_or_context: Any,
    ) -> OscReplanOutcome:
        """The oscillation replan (``oscillation_count >= 3``, the step goes back onto the tile just left): a way-round step, or the give-up when the bounded count is spent.

        The rung ladder runs before the replan gives up (TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK): a step back onto the tile just left is the A-B loop, so look for a
        legal tile that is neither it nor the current tile before dropping the target. The bounded give-up (2.213): a way-round that makes no net progress on this target counts; the count past
        the step limit (`wayround_limit`) is the real replan. The precedence at the give-up (ruling 476631fe): ARRIVED THIS ATTEMPT (within `has_arrived` of the walk's nav target now, or at any tick since the target last took its value: nothing filed, the outcome is `arrived`) > OCCUPIED (another body on the target tile or within Chebyshev 1 of it: a wait, filed with BODIES evidence) > RING_BLOCKED > OSCILLATION. Pure: it reads the entity and the state and returns the outcome."""
        target_pos = query.target_pos
        target_tile = (int(target_pos[0]), int(target_pos[1]))
        current_tick = state_or_context.tick  # the kernel's tick, explicitly: a context with none raises, it never stamps 0 (the #996 rework)
        refusals: List[ReasonCode] = []
        way_round = MovementSystem._find_way_round_loop(entity, query, state_or_context, refusals)
        osc_delta = -entity.navigation.oscillation_count
        wait_delta = -entity.navigation.wait_count
        dist_now = int(abs(target_pos[0] - entity.navigation.position[0]) + abs(target_pos[1] - entity.navigation.position[1]))
        wayround_count, wayround_best, wayround_anchor = wayround_after_event(entity.navigation, target_tile, dist_now, current_tick)
        if way_round is not None and wayround_count <= _wayround().limit:
            return OscReplanOutcome(way_round, osc_delta, wait_delta, (wayround_count, wayround_best, wayround_anchor, current_tick), False)
        if entity.navigation.arrived_this_attempt or has_arrived(entity.navigation.position, target_pos):  # arrived never fails, at the instant or at any tick of this attempt (owner #715 7128509663 and 7130852946): ``target_pos`` is the walk's own nav target (movement sees no objective), the structural adjacency of `src/core/arrival.py`; the flag is measured from the pre-step position
            return OscReplanOutcome(None, osc_delta, wait_delta, None, False, None, True)
        anchor = entity.navigation.wayround_anchor
        kept = (int(anchor[0]), int(anchor[1])) if anchor is not None else target_tile
        occupied = _place_occupied(target_tile, entity, state_or_context)  # OCCUPIED outranks the two failure causes: other bodies at the place is waiting, not failure (owner #715 7130979190, ruling 476631fe)
        ring_blocked = way_round is None and not occupied  # the one-ring check found no legal tile (else the bounded way-round count was spent: OSCILLATION, with no ring evidence)
        cause = NavCause.OCCUPIED if occupied else NavCause.RING_BLOCKED if ring_blocked else NavCause.OSCILLATION
        evidence = (RingEvidence.BODIES,) if occupied else ring_evidence_of(refusals) if ring_blocked else ()
        record = GiveUpRecord(kept, int(current_tick), cause, evidence,
                              (int(entity.navigation.position[0]), int(entity.navigation.position[1])), target_tile, entity.navigation.target_purpose, need_services_at(state_or_context, kept))
        return OscReplanOutcome(None, osc_delta, wait_delta, None, True, record)

    @staticmethod
    def _osc_outcome(entity: EntityState, osc: OscReplanOutcome, success: bool, reason_code: Optional[ReasonCode]) -> Tuple[Optional[Dict[int, EntityUpdate]], bool, bool, Optional[ReasonCode], bool, Optional[GiveUpRecord]]:
        """What `resolve_move` does with an oscillation replan's outcome: ``(early update, replan, success, reason_code, wayround_clear, giveup_record)``. ARRIVED (`osc.arrived`, "arrived never fails"): the early update ends the walk
        (`_arrived_update`) and nothing else changes. GAVE UP: the walk is a replan that did not succeed, with the typed code WAYROUND_GIVE_UP (2.213 item 6: the give-up is not a legal step, so it writes its own code, which replaces any
        older one), the way-round count ended and the record the outcome carries. Otherwise (a way-round step) ``success`` and ``reason_code`` pass through unchanged and nothing is set. The same assignments `resolve_move` made inline."""
        if osc.arrived:
            return MovementSystem._arrived_update(entity, osc), False, success, reason_code, False, None
        if osc.gave_up:
            return None, True, False, ReasonCode.WAYROUND_GIVE_UP, True, osc.giveup_record
        return None, False, success, reason_code, False, None

    @staticmethod
    def _arrived_update(entity: EntityState, osc: OscReplanOutcome) -> Dict[int, EntityUpdate]:
        """The update of a walk that ends ARRIVED when its way-round count runs out (`osc.arrived`, owner #715 7128509663, "arrived never fails"): the same shape as the beside-unenterable arrival in `resolve_move` (the walk is over:
        `target_clear`), plus the pursuit's counters ended (`wayround_clear`, the oscillation and wait counters back to 0). No give-up code, no record, no step."""
        return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(target_clear=True, wayround_clear=True, oscillation_count_delta=osc.osc_delta, wait_count_delta=osc.wait_delta))}

    @staticmethod
    def _yield_update(entity: EntityState, effective_target: Tuple[float, float], state_or_context: Any, current_tick: int) -> Optional[EntityUpdate]:
        """The displacement of the lower-priority occupant of `effective_target` to a free neighbouring tile, or None (3.2 of the congestion ladder).
        The occupant pays the step time of the tile it is moved onto (D75), and one that is still taking its previous step is not displaced."""
        occupant_id = LegalityServiceV2.get_occupant(effective_target, state_or_context, ignore_entity_id=entity.id)
        occupant = getattr(state_or_context, 'entities', {}).get(occupant_id) if occupant_id else None
        if not occupant or occupant.navigation.movement_mode == MovementMode.HOLD or current_tick < occupant.navigation.step_ready_tick:
            return None
        if LegalityServiceV2.get_entity_priority(entity, state_or_context) <= LegalityServiceV2.get_entity_priority(occupant, state_or_context):
            return None
        for dx_y, dy_y in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
            yield_tile = (int(occupant.navigation.position[0]) + dx_y, int(occupant.navigation.position[1]) + dy_y)
            if yield_tile == entity.navigation.position: continue
            y_ok, _ = LegalityServiceV2.verify_occupancy(yield_tile, state_or_context, ignore_entity_id=occupant_id)
            if y_ok:
                return EntityUpdate(
                    entity_id=occupant.id, new_position=yield_tile, moved_this_tick=True,
                    navigation=NavigationUpdate(moved_recently_set=True, last_moved_tick_set=current_tick, failure_reason_clear=True,
                                                step_ready_tick_set=MovementSystem._step_ready_tick(occupant, True, yield_tile, current_tick, state_or_context))
                )
        return None

    @staticmethod
    def _route_step(entity: EntityState, target_pos: Tuple[float, float], state_or_context: Any) -> Tuple[float, float]:
        """The next tile toward the target: the cheaper-than-greedy terrain route when there is one (D75 route step), else the greedy step. A far TOWN target
        keeps the flow-field branch of `NavigationSystem.get_next_step`."""
        px, py = entity.navigation.position
        far_town = target_pos == getattr(state_or_context, "town_center", None) and ((target_pos[0] - px) ** 2 + (target_pos[1] - py) ** 2) ** 0.5 > 50.0
        if not far_town:
            step = route_next_step(entity.id, (int(entity.navigation.position[0]), int(entity.navigation.position[1])),
                                   (int(target_pos[0]), int(target_pos[1])), state_or_context)
            if step is not None:
                return (float(step[0]), float(step[1]))
        return NavigationSystem.get_next_step(entity, target_pos, state_or_context)

    @staticmethod
    def _step_ready_tick(entity: EntityState, success: bool, effective_target: Optional[Tuple[float, float]], current_tick: int, state_or_context: Any) -> Optional[float]:
        """Terrain cost is time (D75): entering a tile of cost N holds the next step back N ticks, stretched by the body's kind, load and held states (``step_ticks``). The carried time is kept
        only while it is within the last tick, so the entity never takes more than one step per tick (a road, cost 0.5, is no faster than plain for a body that takes one tick a tile)."""
        if not success or effective_target is None or effective_target == entity.navigation.position:
            return None
        return step_start(entity, current_tick) + step_ticks(entity, TerrainCostService.get_tile_cost((int(effective_target[0]), int(effective_target[1])), state_or_context))

    @staticmethod
    def _move_speed_mult(entity: EntityState, mode: MovementMode, state_or_context: Any) -> float:
        """Weather speed factor at the entity's region, times the movement mode's factor (Logic ID: COMB-011)."""
        region = LegalityServiceV2.get_region_for_position(entity.navigation.position, state_or_context)
        move_speed_mult = 1.0
        if region:
            w_mults = EnvironmentService.get_weather_multipliers(region)
            move_speed_mult = w_mults.get("move_speed", 1.0)
        mode_mults = {
            MovementMode.PURSUE: 1.2, MovementMode.RETREAT: 1.5, MovementMode.WANDER: 0.5,
            MovementMode.REPOSITION: 1.1, MovementMode.REGROUP: 1.0, MovementMode.GUARD: 1.0,
            MovementMode.HOLD: 0.0,
        }
        return move_speed_mult * mode_mults.get(mode, 1.0)

    @staticmethod
    def _held_by_felt_lethal_swing(entity: EntityState, state_or_context: Any, engaged_hostiles: List[int], skip_oa: bool) -> Optional[Dict[int, EntityUpdate]]:
        """2.204 (CONFLICT-04): the update that holds a step which would give the free swing to a hostile the subject has felt will finish it, else None.

        Held as a blocked step is: no position, no stamina, no free swing, no fled learning, no cache entry; the stored target stays and wait_count is not touched."""
        if not engaged_hostiles or skip_oa:
            return None
        felt = felt_lethal_attacker(state_or_context, entity)
        if felt is None or felt.id not in engaged_hostiles:
            return None
        return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=ReasonCode.FELT_LETHAL_FREE_SWING, wait_count_delta=0))}

    @staticmethod
    def _store_plan(m_cache: Any, cache_key: Optional[MovementPlanKey], plan: Optional[MovementPlan]) -> None:
        """Write the step plan a taken step computed (deferred from the decision ladder until the free-swing check has passed)."""
        if plan is not None:
            m_cache.put(cache_key, plan)

    @staticmethod
    def _evasive_escape(entity: EntityState, engaged_hostiles: List[int], skip_oa: bool, flags: Dict[str, Any], current_tick: int) -> Tuple[Dict[str, Any], Any]:
        """The additive escape tag and the fled-learning write of an evasive step away from engaged hostiles (empty and None otherwise)."""
        # Real, additive tag for a genuine successful escape (real hostile(s) present, would have
        # attacked, but didn't) -- previously left zero trace on the returned EntityUpdate, making
        # this real outcome indistinguishable from an ordinary move with nothing nearby
        # (TCK-20260809-COMBAT-LIFECYCLE-OBSERVABILITY). Mirrors this file's own established
        # property_updates pattern (see "movement_resolution": "POSITION_SWAP" elsewhere in this
        # module) -- purely additive, no change to the real skip_oa/OA resolution logic itself.
        escape_tag: Dict[str, Any] = {}
        fled_cognition = None
        if engaged_hostiles and skip_oa:
            escape_tag = {
                "combat_escape": "EVASIVE_SUCCESS",
                "combat_escape_evaded_ids": list(engaged_hostiles),
            }
            # TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER (Sec 13.5a): a real, weak FLED
            # learning signal for each hostile evaded here -- gated on ENABLE_COMBAT_ENGAGEMENT,
            # same as the passive-observation and combat-learning writes elsewhere in this
            # feature, so the flag stays the single real on/off switch for the whole mechanism.
            if flags.get("ENABLE_COMBAT_ENGAGEMENT", "OFF") == "ON":
                from src.domains.combat_engagement.learning_outcome import (
                    apply_fled_learning,
                )
                fled_cognition = apply_fled_learning(entity, tuple(engaged_hostiles), current_tick)
        return escape_tag, fled_cognition

    @staticmethod
    def resolve_move(
        state_or_context: Any,
        entity: EntityState,
        target_pos: Tuple[float, float],
        mode: MovementMode = MovementMode.WANDER,
        sliding: Optional[SlidingTick] = None,
    ) -> Dict[int, EntityUpdate]:
        """Evaluate a move intent (`_resolve_move_ladder`) and note, in the same update, that the body is ARRIVED at its stored target (ruling 476631fe, owner #715 7130852946: "arrived this attempt").
        A closing body whose quarry has already moved into its reach this tick does not step at all (an arrival, not congestion: no update).
        The arrival is measured from the position the body holds BEFORE the step (never from the proposed step: occupancy can reject the move yet keep the navigation update), against the walk's own nav target
        (`has_arrived`, `src/core/arrival.py`), and only while the flag is not already set; the navigation patch stores it with the target it keeps and clears it with any other target."""
        if sliding is not None and came_into_reach(entity, sliding.quarry, state_or_context):
            return {}
        result = MovementSystem._resolve_move_ladder(state_or_context, entity, target_pos, mode, sliding=sliding)
        nav = entity.navigation
        if not entity.lifecycle.active or nav.target is None or nav.arrived_this_attempt or tuple(nav.target) != tuple(target_pos) or not has_arrived(nav.position, target_pos):
            return result
        own = result.get(entity.id) or EntityUpdate(entity_id=entity.id)
        result[entity.id] = replace(own, navigation=replace(own.navigation or NavigationUpdate(), arrived_this_attempt_set=True))
        return result

    @staticmethod
    def _resolve_move_ladder(
        state_or_context: Any,
        entity: EntityState,
        target_pos: Tuple[float, float],
        mode: MovementMode = MovementMode.WANDER,
        sliding: Optional[SlidingTick] = None,
    ) -> Dict[int, EntityUpdate]:
        """
        Evaluate a move intent and produce an authoritative update dictionary.
        Implements a prioritized recovery ladder for congestion.
        VERIFIED v2: congestion_ladder
        Logic ID: COMB-012 (Congestion is handled via ladder)
        VERIFIED v2: movement_intent_vs_result
        Logic ID: COMB-201 (Movement intentions are distinct from results)
        """
        # 1. Subject Alive?
        if not entity.lifecycle.active:
            return {entity.id: EntityUpdate(entity_id=entity.id)}

        # 2. Cache Lookup & Step Calculation
        m_cache = getattr(state_or_context, "movement_cache", None)
        current_tile = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
        target_tile = (int(target_pos[0]), int(target_pos[1]))
        current_tick = getattr(state_or_context, "tick", 0)

        # 1b. Terrain cost is time (D75): the step onto the last tile is still taking its time, so the entity stays where it is.
        if current_tick < entity.navigation.step_ready_tick:
            return {entity.id: EntityUpdate(entity_id=entity.id)}

        cache_key = None
        cached_plan = None
        if m_cache is not None:
            cache_key = MovementPlanKey(entity.id, current_tile, target_tile, m_cache.occupancy_version)
            cached_plan = m_cache.get(cache_key, current_tick)

        if cached_plan is not None:
            effective_target = cached_plan.next_step
        else:
            effective_target = MovementSystem._route_step(entity, target_pos, state_or_context)

        # 3. Environment & Mode Multipliers (Calculated early for readiness gating)
        move_speed_mult = MovementSystem._move_speed_mult(entity, mode, state_or_context)

        # 4. Decision Ladder
        # VERIFIED v2: collision_rejection
        # VERIFIED v2: movement_readiness_gating
        reason_code: Optional[ReasonCode]  # the legality verdict is a ReasonCode, but the ladder successes below (sidestep, yield, reroute) set None
        success, reason_code = LegalityServiceV2.verify_movement_legality(
            entity, effective_target, state_or_context, move_speed_mult=move_speed_mult
        )
        may_step = verify_mover(entity, move_speed_mult)[0]  # a body that may not step does not step and is not counted as blocked
        
        updates: Dict[int, EntityUpdate] = {}
        wait_delta = 0
        osc_delta = 0
        replan = False
        wayround_set: Optional[Tuple[int, int, Tuple[int, int], int]] = None
        wayround_clear = False
        giveup_record: Optional[GiveUpRecord] = None
        pending_plan = None

        if not success and MovementSystem._has_arrived_beside_unenterable_target(entity, effective_target, target_pos, reason_code):
            return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(target_clear=True))}

        # A closing body waits out a same-tick claim beside its quarry: no sidestep and no yield (the reroute rung is not reached below that wait count)
        if not success and not waits_for_claim(entity, effective_target, None if sliding is None else sliding.quarry, state_or_context):
            # 3.1 Sidestepping (Orthogonal)
            side_tile = MovementSystem._find_sidestep(entity, _step_query(effective_target, target_pos, move_speed_mult, sliding), state_or_context)
            if side_tile is not None:
                effective_target = side_tile
                success = True; reason_code = None
            
            # 3.2 Yielding
            if not success and may_step:
                yield_update = MovementSystem._yield_update(entity, effective_target, state_or_context, current_tick)
                if yield_update is not None:
                    updates[yield_update.entity_id] = yield_update
                    success = True; reason_code = None

            # 3.3 Reroute (If waiting too long)
            if not success and entity.navigation.wait_count >= REROUTE_WAIT_COUNT:
                reroute_tile = MovementSystem._find_reroute(entity, target_pos, state_or_context, move_speed_mult)
                if reroute_tile is not None:
                    effective_target = reroute_tile
                    success = True; reason_code = None

        # 4. Post-Movement Counters & Replan Logic
        if not success:
            wait_delta = int(may_step)
            if may_step and entity.navigation.wait_count >= 5: replan = True
            effective_target = None
        else:
            # Oscillation Detection
            if effective_target == entity.navigation.last_position:
                if entity.navigation.oscillation_count >= 3:
                    osc = MovementSystem._oscillation_replan(entity, _step_query(effective_target, target_pos, move_speed_mult, sliding), state_or_context)
                    effective_target, osc_delta, wait_delta, wayround_set = osc.effective_target, osc.osc_delta, osc.wait_delta, osc.wayround_set
                    early, replan, success, reason_code, wayround_clear, giveup_record = MovementSystem._osc_outcome(entity, osc, success, reason_code)
                    if early is not None:
                        return early
                else:
                    osc_delta = 1
            else:
                # Normal success: Reset counters
                wait_delta = -entity.navigation.wait_count
                osc_delta = -entity.navigation.oscillation_count

                # Cache successful move on cache miss (written after the free-swing check below, so a held step leaves the cache as a blocked step does)
                if m_cache is not None and cache_key is not None and cached_plan is None and effective_target is not None:
                    pending_plan = MovementPlan(next_step=effective_target, valid_until_tick=current_tick + 10)

        # Logic ID: COMB-010 (Anti-stalemate logic handles chase/kite loops)
        if not success and not replan:
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(
                    failure_reason=reason_code,
                    wait_count_delta=wait_delta
                )
            )}

        # 5. Opportunity Attack Check (Milestone 8 P0)
        engaged_hostiles = LegalityServiceV2.get_engaged_hostiles(entity, state_or_context) if success else []  # a free swing is for a step taken
        
        # Disengagement Logic
        skip_oa = False
        style = live_action_style(entity, state_or_context)
        flags = getattr(state_or_context, "feature_flags", None) or {}
        if is_evasive_flight(mode, style):
             skip_oa = True

        held = MovementSystem._held_by_felt_lethal_swing(entity, state_or_context, engaged_hostiles, skip_oa)
        if held is not None:
            return held

        escape_tag, fled_cognition = MovementSystem._evasive_escape(entity, engaged_hostiles, skip_oa, flags, current_tick)

        # 5. Opportunity Attack Trigger (Checklist Section 8)
        # Logic ID: COMB-009 (Disengagement, pursuit, target stickiness are explicit rules)
        # Logic ID: COMB-272 (Disengagement has explicit consequence)
        # VERIFIED v2: disengagement_consequences
        # Logic ID: COMB-273 (Opportunity consequences apply only under legal conditions)
        if engaged_hostiles and not skip_oa:
            _resolve_opportunity_group(updates, entity, engaged_hostiles, state_or_context, sliding)

        MovementSystem._store_plan(m_cache, cache_key, pending_plan)

        # 6. Final Subject Execution
        actor_up = updates.get(entity.id, EntityUpdate(entity_id=entity.id))

        # Stamina drain on movement (Checklist Part 6 Section E)
        # VERIFIED v2: stamina_drain_movement
        stamina_upd = StaminaUpdate(current_delta=-entity.stamina.MOVE_COST) if success else None

        # Navigation Update Payload
        new_region_id = None
        if success and effective_target and effective_target != entity.navigation.position:
             new_region = LegalityServiceV2.get_region_for_position(effective_target, state_or_context)
             if new_region:
                 new_region_id = new_region.id

        nav_upd = NavigationUpdate(
            step_ready_tick_set=MovementSystem._step_ready_tick(entity, success, effective_target, current_tick, state_or_context),
            step_stamina_paid=entity.stamina.MOVE_COST if success else None,
            moved_recently_set=True,
            last_moved_tick_set=current_tick if success and effective_target != entity.navigation.position else None,  # PERC-02: a move = any position change by the movement apply path: this step, a position swap, a yield displacement (not lodge entry/exit)
            failure_reason=None if success else reason_code,
            failure_reason_clear=bool(success),  # a successful step ends the last failure
            # VERIFIED v2: movement_priority_tiebreak (a claim goes to the first body routed, the one that started first, then the lowest id; a tie of priority displaces nobody, #1093 7891135926)
            wait_count_delta=wait_delta,
            # VERIFIED v2: stalemate_breaker
            oscillation_count_delta=osc_delta,
            wayround_count_set=wayround_set[0] if wayround_set else None,
            wayround_best_distance_set=wayround_set[1] if wayround_set else None,
            wayround_anchor_set=wayround_set[2] if wayround_set else None,
            wayround_last_tick_set=wayround_set[3] if wayround_set else None,
            wayround_clear=wayround_clear,
            giveup_record_add=giveup_record,
            last_position_set=entity.navigation.position if success else None,
            clear_target=replan,
            clear_path=replan,
            region_id_set=new_region_id
        )

        # Movement no longer costs readiness (TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-
        # DECOUPLE): readiness's own documented contract (docs/engine/contracts/minimal_kernel.md
        # Section 5) is a pure attack-eligibility/cooldown gate, not a movement-fatigue resource --
        # stamina (stamina_upd above, VERIFIED v2: stamina_drain_movement) already fills that role
        # with its own separate regen and exhaustion mechanic
        # (docs/combat/combat_movement_overhaul_spec.md Section 5). Movement previously
        # double-costed both resources, meaning any entity that had to travel to reach a hostile
        # arrived readiness-depleted even with passive readiness regen active, capping the real
        # corpus-wide attack-legal rate at ~1.3% even after
        # TCK-20260809-COMBAT-ATTACK-LEGALITY-ALWAYS-FALSE-INVESTIGATION's own fixes.
        updates[entity.id] = replace(
            actor_up,
            new_position=effective_target,
            moved_this_tick=success,
            navigation=nav_upd,
            stamina_update=stamina_upd,
            property_updates={**actor_up.property_updates, **escape_tag} if escape_tag else actor_up.property_updates,
            cognition_bundle_set=fled_cognition if fled_cognition is not None else actor_up.cognition_bundle_set,
        )

        
        return updates
