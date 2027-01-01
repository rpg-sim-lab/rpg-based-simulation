"""Temporary trace of the engage scene, reverted in the next commit."""
from tests.mechanic_scenarios import (
    test_combat_engage_objective_kind_through_kernel as scene,
)


def _row(state, eid):
    body = state.entities[eid]
    held = body.task.held_intent
    record = body.action
    return (f"{eid}:pos={tuple(int(v) for v in body.navigation.position)} hp={body.combat.hp} bar={int(body.combat.readiness)} "
            f"held={None if held is None else (held.action.name, held.since_tick)} "
            f"swing={None if record is None else (record.since_tick, record.until_tick)} hit={body.combat.last_hit_tick} "
            f"task={body.task.payload.get('action') or body.task.payload.get('reason')}")


def test_trace_engage_scene() -> None:
    kernel = scene._kernel(scene.TIMID, open_ground=True)
    rows = []
    try:
        for _ in range(22):
            kernel.tick_once()
            rows.append(f"t{kernel._state.tick} {_row(kernel._state, 1)} | {_row(kernel._state, 2)}")
    finally:
        kernel.shutdown()
    print("\n".join(rows))
    raise AssertionError("trace")
