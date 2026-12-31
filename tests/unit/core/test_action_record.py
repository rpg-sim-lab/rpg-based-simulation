"""The record of what a body is doing (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): its update, saving, hashing and the one question whether a body is busy."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.repository import CatalogRepository
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    ActionUpdate,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.busy import Busy, action_length, busy, last_working_tick
from src.core.state import AuthoritativeState, TaskComponent
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.action_apply import idle_unknown_actions
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import check_schema, dump_with_schema, load_payload
from src.engine.compactor import StateUpdateCompactor
from src.engine.pipeline_phases.trust import TrustBoundaryPhase, strip_act_proposal

RECORD = ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, 7), since_tick=100, until_tick=114)


def _body(**changes):
    body = V2EntityBuilder(1).build()
    return replace(body, **changes) if changes else body


def _state(body):
    return AuthoritativeState(tick=100, seed=1, entities={body.id: body})


def test_a_clear_and_a_set_in_one_tick_leave_the_set_in_either_order() -> None:
    stored = replace(RECORD, action="loot")
    clear = EntityUpdate(entity_id=1, action=ActionUpdate(clear=True, clear_reason=ActionClearReason.HIT))
    start = EntityUpdate(entity_id=1, action=ActionUpdate(set_record=RECORD))
    for merged in (clear.merge(start), start.merge(clear)):
        assert merged.action.clear and merged.action.clear_reason is ActionClearReason.HIT
        assert ApplyPath._apply_entity_update(_body(action=stored), merged).action == RECORD


def test_the_apply_step_sets_and_clears_and_the_compactor_keeps_both() -> None:
    for upd, before, after in ((ActionUpdate(set_record=RECORD), None, RECORD), (ActionUpdate(clear=True), RECORD, None)):
        body = _body(action=before)
        state = _state(body)
        update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, action=upd)})
        kept = StateUpdateCompactor.compact(state, update).entity_updates[1]
        assert ApplyPath._apply_entity_update(body, kept).action == after


def test_a_record_survives_another_update_and_the_readonly_view() -> None:
    body = _body(action=RECORD)
    assert ApplyPath._apply_entity_update(body, EntityUpdate(entity_id=1, readiness_delta=1.0)).action == RECORD
    assert body.to_readonly().action == RECORD


def test_a_worker_cannot_write_the_record() -> None:
    proposed = EntityUpdate(entity_id=1, action=ActionUpdate(set_record=RECORD))
    assert strip_act_proposal(proposed).action is None
    stripped = TrustBoundaryPhase.strip(StateUpdate(entity_updates={1: proposed}))
    assert stripped.entity_updates[1].action is None


@pytest.mark.parametrize("record", [None, RECORD])
def test_a_save_round_trip_keeps_the_record_or_its_absence(record) -> None:
    payload, schema = dump_with_schema(_state(_body(action=record)))
    check_schema(schema)
    restored = fill_missing_fields(load_payload(payload, schema))
    assert restored.entities[1].action == record


def test_a_save_from_before_the_record_loads_idle() -> None:
    body = _body()
    object.__delattr__(body, "action")
    state = fill_missing_fields(_state(body))
    assert state.entities[1].action is None


def test_an_action_the_data_no_longer_has_loads_idle(caplog) -> None:
    repo = CatalogRepository("data/content")
    repo.load_all()
    for name, expected in (("harvest_light", "harvest_light"), ("weave_clouds", None)):
        state = _state(_body(action=replace(RECORD, action=name)))
        idle_unknown_actions(state, repo)
        assert (state.entities[1].action and state.entities[1].action.action) == expected
    assert "weave_clouds" in caplog.text


def test_the_record_is_hashed_only_while_set() -> None:
    idle, working = _body().to_canonical_dict(), _body(action=RECORD).to_canonical_dict()
    assert "action" not in idle
    assert working.pop("action") == RECORD.to_canonical_dict()
    assert working == idle


def test_who_is_busy_and_until_when() -> None:
    def task(action):
        return TaskComponent(work_kind="ENTITY_ACT", payload={"action": action})

    assert busy(_body()) is None
    assert busy(_body(action=RECORD)) == Busy(until_tick=114)
    for held in ("SLEEP", "REST", "REST_AWAKE"):
        assert busy(_body(task=task(held))) == Busy(until_tick=None)
    assert busy(_body(task=task("EAT"))) is None


def test_the_length_is_a_whole_number_of_at_least_one_tick() -> None:
    assert action_length(20, counted_from=5) == 20
    assert action_length(15, 8, per_point=0.01, most=0.25, counted_from=5) == 15  # 14.55
    assert action_length(10, 10, per_point=0.01, most=0.25, counted_from=5) == 10  # 9.5 rounds up
    assert action_length(1, 99, per_point=1.0, most=1.0, counted_from=5) == 1
    assert last_working_tick(100, 15) == 114
