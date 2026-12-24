# Compliance IDs: PERF-006, STRAT-PERF-001
import pytest
from dataclasses import replace
from src.core.state import AuthoritativeState, IntentResult, IdentityComponent, StatusEffectState
from src.core.strategic import BlockerState, BlockerKind, ProjectState, ProjectStatus, ObjectiveState, ObjectiveStatus, ContractState, ContractKind, ContractStatus
from src.core.dirty import DirtySet
from src.core.updates import StateUpdate
from src.core.builder import V2EntityBuilder
from src.systems.strategic_systems.work_queue import StrategicWorkQueue


def test_strategic_queue_prioritizes_failed_action_entity():
    # Entity 1: normal
    e1 = V2EntityBuilder(1).navigation(wait_count=0, oscillation_count=0).build()

    # Entity 2: navigation oscillation failure
    e2 = V2EntityBuilder(2).navigation(wait_count=0, oscillation_count=4).build()

    # Entity 3: intent rejection failure
    id_comp = replace(IdentityComponent(), latest_intent_results=[
        IntentResult(transaction_id="t1", accepted=False, reason="INVENTORY_FULL", source_kind="node", source_id=10)
    ])
    e3 = V2EntityBuilder(3).replace_identity(id_comp).build()

    state = AuthoritativeState(tick=10, seed=42)
    state = replace(state, entities={1: e1, 2: e2, 3: e3})
    update = StateUpdate()
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=10)
    assert queue == (2, 3, 1)  # T1 (2, 3) followed by T7 (1)


def test_strategic_queue_prioritizes_unresolved_blocker():
    e10 = V2EntityBuilder(10).build()
    
    b = BlockerState(id="b1", kind=BlockerKind.MATERIAL, subject="gold", resolved=False)
    e20 = V2EntityBuilder(20).strategic(blockers={"b1": b}).build()

    state = AuthoritativeState(tick=10, seed=42)
    state = replace(state, entities={10: e10, 20: e20})
    update = StateUpdate()
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=10)
    assert queue == (20, 10)  # T2 (20) followed by T7 (10)


def test_strategic_queue_prioritizes_biological_emergency():
    e1 = V2EntityBuilder(100).biological(hunger=10.0).build()
    e2 = V2EntityBuilder(200).biological(hunger=90.0).build()  # Starving

    state = AuthoritativeState(tick=5, seed=42)
    state = replace(state, entities={100: e1, 200: e2})
    update = StateUpdate()
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=10)
    assert queue == (200, 100)  # T4 (200) followed by T7 (100)


def test_strategic_queue_includes_dirty_strategic_entities():
    e1 = V2EntityBuilder(5).build()
    e2 = V2EntityBuilder(15).build()

    state = AuthoritativeState(tick=1, seed=42)
    state = replace(state, entities={5: e1, 15: e2})
    update = StateUpdate()
    dirty = DirtySet(strategic_entities={15})

    queue = StrategicWorkQueue.build(state, update, dirty, budget=10)
    assert queue == (15, 5)  # T6 (15) followed by T7 (5)


def test_strategic_queue_respects_budget():
    entities = {i: V2EntityBuilder(i).build() for i in range(1, 21)}
    state = AuthoritativeState(tick=1, seed=42)
    state = replace(state, entities=entities)
    update = StateUpdate()
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=5)
    assert len(queue) == 5


def test_strategic_queue_background_sweep_prevents_starvation():
    entities = {i: V2EntityBuilder(i).build() for i in range(1, 11)}
    state1 = AuthoritativeState(tick=0, seed=42)
    state1 = replace(state1, entities=entities)
    update = StateUpdate()
    dirty = DirtySet()

    q_tick0 = StrategicWorkQueue.build(state1, update, dirty, budget=3)

    state2 = replace(state1, tick=1)
    q_tick1 = StrategicWorkQueue.build(state2, update, dirty, budget=3)

    assert q_tick0 != q_tick1  # Deterministic round-robin shift ensures starvation prevention


def test_strategic_queue_force_full_scan_includes_all_strategic_entities():
    entities = {i: V2EntityBuilder(i).build() for i in range(1, 101)}
    state = AuthoritativeState(tick=1, seed=42)
    state = replace(state, entities=entities)
    update = StateUpdate(force_full_scan=True)
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=5)
    assert len(queue) == 100  # Bypasses budget/narrowing entirely


def test_strategic_queue_excludes_frozen_and_stunned_entities():
    e1 = V2EntityBuilder(1).build()  # no active status -- baseline: eligible
    e2 = V2EntityBuilder(2).build()
    e2 = replace(e2, combat=replace(e2.combat,
        status_effects=[StatusEffectState(kind="frozen", source="test_fixture", magnitude=1.0, expires_tick=-1)]))
    e3 = V2EntityBuilder(3).build()
    e3 = replace(e3, combat=replace(e3.combat,
        status_effects=[StatusEffectState(kind="stunned", source="test_fixture", magnitude=1.0, expires_tick=-1)]))

    state = AuthoritativeState(tick=1, seed=42)
    state = replace(state, entities={1: e1, 2: e2, 3: e3})
    update = StateUpdate(force_full_scan=True)
    dirty = DirtySet()

    queue = StrategicWorkQueue.build(state, update, dirty, budget=10)
    assert queue == (1,)  # no-active-status baseline entity is eligible; frozen/stunned are excluded


# TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS: tier 7 serves due bodies first, each within max(1, N - s + 1) of its own due passes (N bodies due that tick, s sweep slots).


def _crowd(ids, blocked=()):
    """A state of plain bodies; those in ``blocked`` hold an unresolved blocker, so they are urgent (tier 2)."""
    blocker = BlockerState(id="b1", kind=BlockerKind.MATERIAL, subject="gold", resolved=False)
    entities = {}
    for i in ids:
        builder = V2EntityBuilder(i)
        entities[i] = (builder.strategic(blockers={"b1": blocker}) if i in blocked else builder).build()
    return replace(AuthoritativeState(tick=0, seed=42), entities=entities)


def _queue_at(state, tick, *, budget, cadence, sweep=1):
    return StrategicWorkQueue.build(replace(state, tick=tick), StateUpdate(), DirtySet(), budget=budget, sweep_interval=sweep, due_cadence=cadence)


def _due_ticks(residue, cadence, passes):
    """The first ``passes`` ticks on which bodies with ``id % cadence == residue`` are due."""
    return [(cadence - residue) % cadence + m * cadence for m in range(passes)]


def _assert_each_served_within(served_by_pass, due_ids, bound):
    for start in range(len(served_by_pass) - bound + 1):
        window = set().union(*served_by_pass[start:start + bound])
        assert due_ids <= window, f"not served in passes {start}..{start + bound - 1}: {sorted(due_ids - window)}"


@pytest.mark.parametrize("cadence", [10, 20])
@pytest.mark.parametrize("n_due", [1, 2, 4, 5, 10])
@pytest.mark.parametrize("slots", [1, 3])
def test_every_due_body_is_served_within_the_bound_when_urgent_bodies_fill_the_budget(cadence, n_due, slots):
    due = [cadence * q + 3 for q in range(n_due)]
    urgent = [cadence * q + 4 for q in range(20)]
    not_due = [cadence * q + 5 for q in range(8)]
    state = _crowd(due + urgent + not_due, blocked=set(urgent))
    budget = 10 if slots == 1 else len(urgent) + slots
    served = [set(_queue_at(state, t, budget=budget, cadence=cadence)) for t in _due_ticks(3, cadence, 3 * n_due + 3)]
    _assert_each_served_within(served, set(due), max(1, n_due - slots + 1))


def test_a_body_that_is_urgent_on_some_passes_and_due_on_others_keeps_the_bound():
    cadence = 10
    due = [cadence * q + 3 for q in range(5)]
    urgent = [cadence * q + 4 for q in range(20)]
    quiet = _crowd(due + urgent, blocked=set(urgent))
    noisy = _crowd(due + urgent, blocked=set(urgent) | {due[0], due[2]})
    ticks = _due_ticks(3, cadence, 20)
    served = [set(_queue_at(noisy if m % 2 else quiet, t, budget=10, cadence=cadence)) for m, t in enumerate(ticks)]
    _assert_each_served_within(served, set(due), len(due))


def test_a_due_body_the_sweep_interval_skips_still_enters_the_sweep():
    cadence, sweep = 20, 3  # 3 does not divide 20: the interval alone selects body 3 on only one due pass in three
    due = [3, 23]
    state = _crowd(due)
    served = [set(_queue_at(state, t, budget=10, cadence=cadence, sweep=sweep)) for t in _due_ticks(3, cadence, 6)]
    assert all(set(due) <= queue for queue in served)


def test_due_bodies_take_the_sweep_slots_first_and_urgent_bodies_and_length_are_unchanged():
    cadence = 10
    urgent = [cadence * q + 4 for q in range(4)]
    due = [13, 23]
    not_due = [15, 25, 35]
    state = _crowd(urgent + due + not_due, blocked=set(urgent))
    queue = _queue_at(state, 7, budget=7, cadence=cadence)
    assert queue[:4] == tuple(urgent)
    assert set(queue[4:6]) == set(due)
    assert len(queue) == 7 and queue[6] in not_due


def test_the_sweep_interval_still_thins_a_crowd_of_calm_bodies():
    state = _crowd(list(range(1, 41)))
    assert len(_queue_at(state, 7, budget=50, cadence=1, sweep=5)) == 8


def test_a_due_body_stunned_on_alternate_passes_does_not_starve_the_others():
    cadence = 10
    due = [cadence * q + 3 for q in range(4)]
    urgent = [cadence * q + 4 for q in range(20)]
    calm = _crowd(due + urgent, blocked=set(urgent))
    stunned = replace(calm.entities[due[0]], combat=replace(calm.entities[due[0]].combat,
        status_effects=[StatusEffectState(kind="stunned", source="test_fixture", magnitude=1.0, expires_tick=-1)]))
    other = replace(calm, entities={**calm.entities, due[0]: stunned})
    ticks = _due_ticks(3, cadence, 16)
    served = [set(_queue_at(other if m % 2 else calm, t, budget=10, cadence=cadence)) for m, t in enumerate(ticks)]
    _assert_each_served_within(served, set(due[1:]), len(due))


def test_the_bound_holds_again_after_a_death_in_the_due_class():
    cadence = 10
    due = [cadence * q + 3 for q in range(5)]
    urgent = [cadence * q + 4 for q in range(20)]
    before = _crowd(due + urgent, blocked=set(urgent))
    after = replace(before, entities={i: e for i, e in before.entities.items() if i != due[1]})
    ticks = _due_ticks(3, cadence, 16)
    served = [set(_queue_at(before if m < 3 else after, t, budget=10, cadence=cadence)) for m, t in enumerate(ticks)]
    _assert_each_served_within(served[3:], set(due) - {due[1]}, len(due) - 1)
