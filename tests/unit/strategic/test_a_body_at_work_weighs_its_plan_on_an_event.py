"""A body with a running action does not weigh its plan at its usual turn, only on an event (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING); the same body idle does.

The intent evaluation is staged: it always answers with a new plan that names a place far off, so what is tested is whether the pass asks it."""
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.busy import STOP_ACTION_KEY
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState
from src.core.strategic import (
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import StateUpdate, StrategicUpdate
from src.engine.cadence import SystemCadence
from src.systems.strategic import StrategicIntelligenceSystem

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("unit")]

TICK = 501
EVERY_TICK_IS_A_TURN = SystemCadence(strategic_intelligence=1, concern_evaluation=1000)
RECORD = ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), since_tick=400, until_tick=600)


def _new_plan(state, entity, **kwargs):
    objective = ObjectiveState(id="o2", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=(40.0, 40.0))
    project = ProjectState(id="p2", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o2")
    return StrategicUpdate(projects_add_or_update=[project], current_project_id_set="p2", current_objective_id_set="o2")


def _pass(monkeypatch, *, record, reported=False):
    monkeypatch.setattr(StrategicIntelligenceSystem, "evaluate_strategic_intent_with_expiry", staticmethod(_new_plan))
    body = replace(V2EntityBuilder(1).kind("human").location(10.0, 10.0).lifecycle(active=True).build(), action=record)
    if reported:
        report = DangerReport(kind=DangerKind.ATTACK, affected_id=9, place=(1.0, 0.0), first_tick=TICK - 1, last_tick=TICK - 1, sense=DangerSense.HEARD, source_id=None)
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: body})
    result = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(), cadence=EVERY_TICK_IS_A_TURN)
    return result.entity_updates.get(1)


def _plan(upd):
    return None if upd is None or upd.strategic is None else upd.strategic.current_project_id_set


def _stop_asked(upd):
    return bool(upd is not None and upd.task is not None and (upd.task.payload_set or {}).get(STOP_ACTION_KEY))


def test_idle_it_takes_a_new_plan_at_its_turn(monkeypatch):
    assert _plan(_pass(monkeypatch, record=None)) == "p2"


def test_at_work_its_plan_stays_at_its_turn(monkeypatch):
    upd = _pass(monkeypatch, record=RECORD)

    assert _plan(upd) is None
    assert not _stop_asked(upd)


def test_at_work_a_danger_report_is_weighed_and_a_stop_is_asked(monkeypatch):
    upd = _pass(monkeypatch, record=RECORD, reported=True)

    assert _plan(upd) == "p2"
    assert _stop_asked(upd)
