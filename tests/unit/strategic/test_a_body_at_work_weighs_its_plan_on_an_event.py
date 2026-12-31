"""A body with a running action weighs its plan on an event and when the action ends, not at its usual turn (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING); the same body idle does.

The intent evaluation is staged: it always answers with a new plan that names a place far off, so what is tested is whether the pass asks it."""
from dataclasses import replace

import pytest

from src.content.interruption_settings import interruption_settings
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    ActionUpdate,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.busy import STOP_ACTION_KEY
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState
from src.core.strategic import (
    BlockerState,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.engine.cadence import SystemCadence
from src.engine.interruption import woken_ids
from src.engine.need_pull import need_is_pressing
from src.systems.strategic import StrategicIntelligenceSystem

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("unit")]

TICK = 501
EVERY_TICK_IS_A_TURN = SystemCadence(strategic_intelligence=1, concern_evaluation=1000)
RECORD = ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), since_tick=400, until_tick=600)


def _new_plan(state, entity, **kwargs):
    objective = ObjectiveState(id="o2", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=(40.0, 40.0))
    project = ProjectState(id="p2", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o2")
    return StrategicUpdate(projects_add_or_update=[project], current_project_id_set="p2", current_objective_id_set="o2")


def _body(number=1, record=None, hunger=0.0):
    body = V2EntityBuilder(number).kind("human").location(10.0, 10.0).lifecycle(active=True).build()
    return replace(body, action=record, biological=replace(body.biological, hunger=hunger))


def _reported(body):
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=9, place=(1.0, 0.0), first_tick=TICK - 1, last_tick=TICK - 1, sense=DangerSense.HEARD, source_id=None)
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))


def _pass(monkeypatch, body, *, update=None, tick=TICK):
    monkeypatch.setattr(StrategicIntelligenceSystem, "evaluate_strategic_intent_with_expiry", staticmethod(_new_plan))
    state = AuthoritativeState(tick=tick, seed=1, entities={body.id: body})
    result = StrategicIntelligenceSystem.fused_strategic_pass(state, update or StateUpdate(), cadence=EVERY_TICK_IS_A_TURN, woken=woken_ids(state))
    return result.entity_updates.get(body.id)


def _switch_off(monkeypatch, event):
    settings = interruption_settings()
    monkeypatch.setitem(settings.busy_wakes, event, False)


def _plan(upd):
    return None if upd is None or upd.strategic is None else upd.strategic.current_project_id_set


def _stop_asked(upd):
    return bool(upd is not None and upd.task is not None and (upd.task.payload_set or {}).get(STOP_ACTION_KEY))


def test_idle_it_takes_a_new_plan_at_its_turn(monkeypatch):
    assert _plan(_pass(monkeypatch, _body())) == "p2"


def test_at_work_its_plan_stays_at_its_turn(monkeypatch):
    upd = _pass(monkeypatch, _body(record=RECORD))

    assert _plan(upd) is None
    assert not _stop_asked(upd)


def test_at_work_a_danger_report_is_weighed_and_a_stop_is_asked(monkeypatch):
    upd = _pass(monkeypatch, _reported(_body(record=RECORD)))

    assert _plan(upd) == "p2"
    assert _stop_asked(upd)


def test_a_material_blocker_with_an_unchanged_plan_does_not_stop_a_shift(monkeypatch):
    """The blocker writes a walk target for a plan the body already holds: the walk waits, the shift goes on."""
    held = ProjectState(id="p1", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, active_objective_id="o1",
                        objectives=[ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=(10.0, 10.0))])
    body = _body(record=RECORD)
    blocker = BlockerState(id="b1", kind="material", subject="wood", target_quantity=1)
    body = replace(body, strategic=replace(body.strategic, projects={"p1": held}, current_project_id="p1", blockers={"b1": blocker}))
    monkeypatch.setattr("src.systems.strategic_systems.intelligence.material_destination", lambda *args: (40.0, 40.0))

    upd = _pass(monkeypatch, body)

    assert upd.navigation.target_set == (40.0, 40.0), "the walk target is written"
    assert not _stop_asked(upd)


def test_at_work_a_danger_report_is_not_weighed_with_the_cry_switched_off(monkeypatch):
    _switch_off(monkeypatch, "cry")

    assert _plan(_pass(monkeypatch, _reported(_body(record=RECORD)))) is None


def _ten_ticks_from(tick):
    return ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, 10), since_tick=tick - 9, until_tick=tick)


def _first_pressing_hunger():
    return next(float(h) for h in range(101) if need_is_pressing(float(h), 0.0))


@pytest.mark.parametrize("number", [1, 2, 7])
def test_ten_tick_work_weighs_at_each_end_a_hunger_it_missed(monkeypatch, number):
    """300 ticks of work repeated: the body is pressed from the start (or from a free tick), so no wake comes, and it still weighs at every end."""
    ends = []
    for tick in range(TICK, TICK + 300):
        record = _ten_ticks_from(TICK + 9 + ((tick - TICK) // 10) * 10)
        body = _body(number, record, hunger=_first_pressing_hunger() + 10.0)
        ending = record.until_tick == tick
        update = StateUpdate(entity_updates={number: EntityUpdate(number, action=ActionUpdate(clear=True, clear_reason=ActionClearReason.FINISHED))}) if ending else StateUpdate()
        if _plan(_pass(monkeypatch, body, update=update, tick=tick)) == "p2":
            ends.append(tick)

    assert ends == list(range(TICK + 9, TICK + 300, 10))


@pytest.mark.parametrize("switched_off", [False, True])
def test_a_need_that_comes_to_press_is_weighed_only_while_its_switch_is_on(monkeypatch, switched_off):
    if switched_off:
        _switch_off(monkeypatch, "need")
    body = _body(record=ActionRecord("paid_shift", RECORD.target, since_tick=TICK - 5, until_tick=600), hunger=_first_pressing_hunger())

    assert _plan(_pass(monkeypatch, body)) == (None if switched_off else "p2")


def test_an_enemy_in_sight_far_off_leaves_the_shift_going(monkeypatch):
    worker = _body(record=RECORD)
    enemy = V2EntityBuilder(2).kind("orc").location(16.0, 10.0).lifecycle(active=True).build()
    monkeypatch.setattr(StrategicIntelligenceSystem, "evaluate_strategic_intent_with_expiry", staticmethod(_new_plan))
    monkeypatch.setattr("src.systems.strategic_systems.intelligence.sights_a_fight", lambda *args, **kwargs: True)
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: worker, 2: enemy})

    upd = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(), cadence=EVERY_TICK_IS_A_TURN, woken=woken_ids(state)).entity_updates.get(1)

    assert _plan(upd) is None
    assert not _stop_asked(upd)
