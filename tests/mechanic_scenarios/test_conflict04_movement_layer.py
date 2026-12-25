"""CONFLICT-04 at the movement layer (divergence 2.89): an entity beside an engaged hostile takes no step from a stored target.

Engaged means a fact the walker can observe (divergence 2.211): it targets the other, a hit landed between them within the window, or the other is coming for it. The
hostile's own task is never read. So each staged scene records a blow that landed: without it the rule is never asked to hold anything and a row proves nothing.

Selector rows: a walker with a stored navigation target, orthogonally beside a hostile that hit it, takes no stored step; with the hostile out of reach, or before any
blow, the same walker does. Invariants: in a pinned run no engaged walker steps on a tick it made no decision; in a staged run none stays blocked without a decision.
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List

import pytest

from src.config.profiles import PROD_SMALL
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.movement import MovementSystem
from src.engine.tactical import TacticalDecisionSystem
from src.platform.rng import DeterministicRNG
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world, empty_inventories
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.judgement import clock

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
W, H = 2, 1  # W the walker (the strong orc), H the hostile
W_POS, ADJ, FAR = (1.0, 1.0), (1.0, 2.0), (3.0, 3.0)
STORED = (3.0, 1.0)  # a stored target away from the hostile (so the first step leaves adjacency)

if TYPE_CHECKING:
    from src.engine.judgement_context import JudgementContext


def _stage(state: AuthoritativeState, *, h_pos, blow: bool = True, w: int = W, h: int = H) -> AuthoritativeState:
    """Walker ``w`` with a stored target and no readiness, hostile ``h`` at ``h_pos``; with ``blow``, ``h`` hit ``w`` two ticks ago (the typed hit record)."""
    entities = dict(state.entities)
    for eid, pos in ((w, W_POS), (h, h_pos)):
        e = entities[eid]
        combat = replace(e.combat, hp=5000, max_hp=5000, atk=60, readiness=0.0, readiness_speed=0.0)
        if eid == w:
            nav = replace(e.navigation, position=pos, target=STORED, movement_mode=MovementMode.PURSUE)
            task = TaskComponent(work_kind="ENTITY_ACT", payload={})
            if blow:
                combat = replace(combat, last_attacker_id=h, last_hit_tick=state.tick - 2, last_hit_damage=1, last_hit_attackers=(h,), last_hit_damages=(1,))
        else:
            nav = replace(e.navigation, position=pos, target=None)
            task = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": w})
        entities[eid] = replace(e, combat=combat, navigation=nav, task=task)
    object.__setattr__(state, "entities", entities)
    object.__setattr__(state, "feature_flags", {**(state.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": "OFF"})
    return state


def _kernel(state: AuthoritativeState) -> Kernel:
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                  flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _selector(walker: int, hostile: int, *, h_pos, blow: bool):
    """(is the walker held by an engaged adjacent hostile, where it walks this tick), asked of the movement selector on the staged state."""
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=h_pos, blow=blow, w=walker, h=hostile)
    entity = state.entities[walker]
    return (MovementCandidateSelector.engaged_adjacent_hostile(entity, state.entities, context=state),
            MovementCandidateSelector.movement_target(entity, None, state.entities, context=state))


def is_step_without_a_decision(entity, decided_this_tick, entities, when=(False, None)) -> bool:
    """True for a step the CONFLICT-04 movement rule forbids: an engaged hostile adjacent, no decision this tick, and not a decided flight.
    A decided flight steps and pays the opportunity attack (CONFLICT-04, divergence 2.89): the same predicate the rule uses. ``when`` is (is_night, tick), the clock the rule reads
    (PERC-02b, divergence 2.211: a hit the entity felt inside the window engages the pair; the default clock has no tick, so only the closing half of the engaged test reads)."""
    return (not decided_this_tick and not MovementCandidateSelector.is_decided_flight(entity)
            and MovementCandidateSelector._engaged_hostile_stops_walk(
                entity, entities, None, MovementCandidateSelector.weighed_hostiles(entity), clock(*when)))


def test_the_invariant_predicate_exempts_a_held_decided_flight_and_counts_every_other_undecided_step():
    from dataclasses import replace as _replace
    from src.core.builder import V2EntityBuilder
    from src.core.enums import EntityRole, Faction

    def fighter(eid, pos, faction):
        role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
        return (V2EntityBuilder(eid).kind("hero" if role == EntityRole.HERO else "monster").location(*pos).identity(role=role, faction=faction)
                .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())

    hostile = fighter(2, (10.0, 11.0), Faction.MONSTER_HORDE)  # engaged by an observable fact (divergence 2.211): its blow was felt inside the engagement window, not by its task
    tick = 5

    def held(reason):
        felt = fighter(1, (10.0, 10.0), Faction.HERO_GUILD)
        felt = _replace(felt, combat=_replace(felt.combat, last_attacker_id=2, last_hit_tick=tick, last_hit_damage=1, last_hit_attackers=(2,), last_hit_damages=(1,)))
        return _replace(felt, task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (40.0, 40.0), "reason": reason}))

    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    try:
        for reason in ("PANIC_RETREAT", "SAFETY_PRESSURE_RETREAT", "LEASH_RETURN", "AVOID_HOSTILE"):
            e = held(reason)
            assert is_step_without_a_decision(e, False, {1: e, 2: hostile}, (False, tick)) is False   # a decided flight steps and pays the opportunity attack
        e = held("REGROUP")
        assert is_step_without_a_decision(e, False, {1: e, 2: hostile}, (False, tick)) is True        # any other undecided step beside an engaged hostile counts
        assert is_step_without_a_decision(e, True, {1: e, 2: hostile}, (False, tick)) is False        # a decision this tick is allowed
    finally:
        reset_behavior_consumers()


@pytest.mark.parametrize("walker,hostile", [(W, H), (H, W)], ids=["orc_walks_beside_goblin", "goblin_walks_beside_orc"])
def test_a_walker_beside_a_hostile_that_hit_it_takes_no_stored_step(walker: int, hostile: int):
    held, target = _selector(walker, hostile, h_pos=ADJ, blow=True)
    assert held and target is None, "the walker took its stored step off an engaged hostile"


@pytest.mark.parametrize("walker,hostile", [(W, H), (H, W)], ids=["orc_walks_beside_goblin", "goblin_walks_beside_orc"])
def test_control_the_same_walker_out_of_reach_or_before_any_blow_walks_its_stored_target(walker: int, hostile: int):
    assert _selector(walker, hostile, h_pos=FAR, blow=True) == (False, STORED)
    assert _selector(walker, hostile, h_pos=ADJ, blow=False) == (False, STORED)  # beside it but no observable fact: not engaged, whatever the hostile's task says


def test_invariant_no_step_with_an_engaged_adjacent_hostile_on_a_tick_without_a_decision():
    """Pinned run (urban_political, seed 45, 400 ticks): count movement steps of entities with an engaged adjacent hostile that
    made no ENTITY_MOVE decision that tick. After the fix the count is 0."""
    state = compile_world("urban_political", 45)
    decided: set = set()
    violations: List[Any] = []
    orig_decide, orig_move = TacticalDecisionSystem.evaluate_entity_intent, MovementSystem.resolve_move
    kernel_ref: Dict[str, Kernel] = {}

    def decide(st, entity, *a, **kw):
        r = orig_decide(st, entity, *a, **kw)
        if r is not None and r.task is not None and r.task.work_kind_set == "ENTITY_MOVE":
            decided.add((entity.id, kernel_ref["k"].state.tick))
        return r

    def move(state_or_context, entity, target_pos, mode=MovementMode.WANDER, **kwargs):
        tick = kernel_ref["k"].state.tick
        if is_step_without_a_decision(entity, (entity.id, tick) in decided, state_or_context.entities):
            violations.append((tick, entity.id))
        return orig_move(state_or_context, entity, target_pos, mode=mode, **kwargs)

    TacticalDecisionSystem.evaluate_entity_intent = staticmethod(decide)
    MovementSystem.resolve_move = staticmethod(move)
    kernel = _kernel(state)
    kernel_ref["k"] = kernel
    try:
        for _ in range(400):
            kernel.tick_once()
    finally:
        kernel.shutdown()
        TacticalDecisionSystem.evaluate_entity_intent = staticmethod(orig_decide)
        MovementSystem.resolve_move = staticmethod(orig_move)
    assert violations == [], f"{len(violations)} step(s) without a decision beside an engaged hostile, first: {violations[:3]}"


@pytest.mark.parametrize("walker,hostile", [(W, H), (H, W)], ids=["orc_walks_beside_goblin", "goblin_walks_beside_orc"])
def test_invariant_no_entity_stays_blocked_by_the_rule_for_more_than_one_brain_cadence_plus_one(walker: int, hostile: int):
    """The bound is on decision latency, not on staying put. CONFLICT-04 makes standing your ground correct after a decision not to leave. 2.89 measured idle runs of up to
    19/18/14 ticks, against a cadence of 10, which only a decision-relative measure reads correctly.

    The rule must not freeze anyone: a blocked held move is released to the brain, an idle entity's brain decides within its cadence (``strategic_intelligence`` 10). Staged run
    (a walker that cannot answer yet, with a stored target, beside a hostile that hit it, 40 ticks, each of the two kinds as the walker): the longest run of consecutive blocked ticks in which the entity made NO decision is at most 11. A decision is a brain
    decision (the strategic pass evaluated the entity) or a tactical decision with a task update. The raw longest run is reported, not asserted, with what each decision inside a
    blocked run chose (designer ruling, 2026-10-26: a measure fix, not a re-pin)."""
    from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, w=walker, h=hostile)
    blocked: Dict[int, List[int]] = {}
    decisions: Dict[int, Dict[int, str]] = {}
    orig = MovementCandidateSelector.engaged_adjacent_hostile
    orig_tactical = TacticalDecisionSystem.evaluate_entity_intent
    orig_brain = StrategicIntelligenceSystem.evaluate_strategic_intent
    kernel_ref: Dict[str, Kernel] = {}

    def spy(entity, entities, index=None, *, context: "JudgementContext"):
        r = orig(entity, entities, index, context=context)
        if r:
            ticks = blocked.setdefault(entity.id, [])
            t = kernel_ref["k"].state.tick
            if not ticks or ticks[-1] != t:
                ticks.append(t)
        return r

    def tactical(st, entity, *a, **k):
        r = orig_tactical(st, entity, *a, **k)
        if r is not None and r.task is not None and not r.task.is_noop():
            decisions.setdefault(entity.id, {})[st.tick] = f"tactical:{r.task.work_kind_set}:{(r.task.payload_set or {}).get('action') or (r.task.payload_set or {}).get('reason')}"
        return r

    def brain(st, entity, *a, **k):
        r = orig_brain(st, entity, *a, **k)
        decisions.setdefault(entity.id, {}).setdefault(st.tick, "brain")
        return r

    MovementCandidateSelector.engaged_adjacent_hostile = staticmethod(spy)
    TacticalDecisionSystem.evaluate_entity_intent = staticmethod(tactical)
    StrategicIntelligenceSystem.evaluate_strategic_intent = staticmethod(brain)
    kernel = _kernel(state)
    kernel_ref["k"] = kernel
    try:
        for _ in range(40):
            kernel.tick_once()
    finally:
        kernel.shutdown()
        MovementCandidateSelector.engaged_adjacent_hostile = staticmethod(orig)
        TacticalDecisionSystem.evaluate_entity_intent = staticmethod(orig_tactical)
        StrategicIntelligenceSystem.evaluate_strategic_intent = staticmethod(orig_brain)
    raw_longest = longest = 0
    raw_detail: Dict[str, Any] = {}
    for eid, ticks in blocked.items():
        run = latency = 1
        for a, b in zip(ticks, ticks[1:]):
            consecutive = b == a + 1
            run = run + 1 if consecutive else 1
            latency = (1 if b in decisions.get(eid, {}) else latency + 1) if consecutive else 1
            if run > raw_longest:
                raw_longest, raw_detail = run, {"entity": eid, "ends": b, "decisions": {t: d for t, d in decisions.get(eid, {}).items() if b - run < t <= b}}
            longest = max(longest, latency)
    print(f"CONFLICT-04 invariant: longest blocked run with no decision {longest}; raw longest run {raw_longest}: {raw_detail}")
    assert walker in blocked, "the staged run never exercised the rule"
    assert longest <= 11, f"an entity stayed blocked {longest} consecutive ticks with no decision of its own (cadence 10 + 1); raw longest run {raw_longest}: {raw_detail}"
