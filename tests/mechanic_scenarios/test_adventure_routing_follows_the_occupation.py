"""A body is routed to adventuring by its occupation, whatever its kind and role number, through the real kernel (item 6 stage R3c; item 8 point 2).

World: one compiled body of ``crowded_frontier`` (seed 42), alone, by day, needs zeroed and inventory empty: a human hero and an orc raider. The classic compiler writes neither
a ``role_id`` nor a cognition profile. Treatment and control are the same body with its role number unchanged; only the occupation differs (an adventuring one against one that is
not). Setup only; nothing is forced per tick. The result is which arm the adventure scorer routes, read from the run's decision-trace writer slot: the recorder takes the slot
after the kernel has installed its own writer, and only reads.
"""
from dataclasses import replace

import pytest

from src.observability.active_decision_trace import set_active_writer
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_with_control

WORLD_ID = "crowded_frontier"
SEED = 42
TICKS = 60
FLAGS = {"no_frame_pacing": True, "no_replay": True}


class _Recorder:
    """Records which bodies the adventure scorer routed."""

    def __init__(self) -> None:
        self.entity_ids: set = set()

    def write_trace(self, entity_id: int, tick: int, scored_candidates: list) -> None:
        self.entity_ids.add(entity_id)


def _one_body(kind: str, compiled_occupation: str):
    """The first awake body of this kind and compiled occupation, alone in its world; returns the world and the body id."""
    state = compile_world(WORLD_ID, SEED)
    body_id = min(i for i, e in state.entities.items()
                  if (e.kind, e.identity.occupation) == (kind, compiled_occupation) and e.combat.alive and e.navigation.lodged_in is None)
    body = state.entities[body_id]
    assert not {"role_id", "cognition_profile_id"} & set(body.identity.properties), "setup: the classic compiler writes neither"
    body = replace(body, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0))
    return empty_inventories(replace(state, entities={body_id: body}, world_time=DAY_WORLD_TIME)), body_id


def _as(body_id: int, occupation: str):
    def stage(state):
        body = state.entities[body_id]
        return replace(state, entities={body_id: replace(body, identity=replace(body.identity, occupation=occupation))})
    return stage


@pytest.mark.parametrize("kind, compiled, adventuring, other", [("human", "hero", "hero", "guard"), ("orc", "raider", "hunter", "raider")])
def test_the_same_body_is_routed_to_adventuring_only_with_an_adventuring_occupation(kind, compiled, adventuring, other):
    body_id = _one_body(kind, compiled)[1]
    recorder = _Recorder()

    def routed_in_this_arm(state):
        assert state.entities[body_id].combat.alive, "setup: the body lived through the run"
        routed = body_id in recorder.entity_ids
        recorder.entity_ids.clear()
        return routed

    def check_setup(state, arm):
        occupation = adventuring if arm == "treatment" else other
        body = state.entities[body_id]
        assert list(state.entities) == [body_id] and body.combat.alive and body.identity.occupation == occupation, f"setup ({arm})"
        return True

    try:
        run = run_with_control(lambda: _one_body(kind, compiled)[0], ticks=TICKS, flags=FLAGS, observe=routed_in_this_arm,
                               stage_treatment=_as(body_id, adventuring), stage_control=_as(body_id, other), trace=lambda s: set_active_writer(recorder), check_setup=check_setup)
    finally:
        set_active_writer(None)
    assert (run.treatment.observed, run.control.observed) == (True, False)
