"""TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE: who teaches, how much a lesson gives, the one transfer and the errand's ends.

The kept-back coin comes from the coin settings (``engine.coin_reserve``); these set its own, so the sums do not move with that value."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.live_record_route import errand_record_closed
from src.ai.goals.strength_scorer import StrengthScorer
from src.content.errand_settings import errand_settings
from src.content.strength_settings import strength_settings
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.builder import V2EntityBuilder
from src.core.calendar import TICKS_PER_DAY
from src.core.conservation import ResourceTransactionResolver
from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState
from src.core.strategic import (
    ErrandAct,
    ErrandSearch,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    lesson_transaction_id,
)
from src.engine import lesson
from src.engine.domain.action_router import ActionRouter
from src.engine.lesson import find_teacher, lesson_grant, lesson_task, plan_lesson
from src.engine.pipeline_phases.actions import _is_unrecoverable_action_failure
from src.strategy.errand import resting
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

TICK = 1000
RESERVE, COIN = 20, 100
TAUGHT = "body:2"


@pytest.fixture(autouse=True)
def _reserve(monkeypatch):
    monkeypatch.setattr(lesson, "coin_reserve", lambda: RESERVE)


def _values():
    return strength_settings().acts.lesson


def _person(i, x, *, level=1, points=0, gold=COIN, profile="disciplined_protector"):
    body = V2EntityBuilder(i).kind("human").location(x, 10.0).build()
    properties = {**body.identity.properties, "drive_profile_id": profile}
    return replace(body, identity=replace(body.identity, evolution_level=level, evolution_points=points, properties=properties),
                   inventory=replace(body.inventory, gold=gold, items=[]))


def _student(**kwargs):
    return _person(1, 10.0, **kwargs)


def _teacher(x=11.0, level=3):
    return _person(2, x, level=level)


def _state(*bodies, tick=TICK, processed=()):
    return AuthoritativeState(tick=tick, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in bodies}, processed_transaction_ids=list(processed))


def _project(created=TICK, until=TICK + 200):
    objective = ObjectiveState(id=f"strength_{TAUGHT}", kind=ObjectiveKind.REACH_LOCATION, target=TAUGHT, target_position=(11.0, 10.0), status=ObjectiveStatus.ACTIVE,
                               errand_act=ErrandAct.LESSON.value, errand_search=ErrandSearch((), (), until))
    return ProjectState(id="proj_strength_1", kind=GoalKind.STRENGTH, objectives=[objective], active_objective_id=objective.id, created_tick=created)


def _end(student, *others, project=None, tick=TICK, processed=()):
    ended = errand_record_closed(_state(student, *others, tick=tick, processed=processed), student, project or _project())
    return None if ended is None else ended.ended_by


def test_a_lesson_gives_the_data_amount_and_nothing_to_a_body_not_below():
    student = _student()

    assert lesson_grant(student, 3, TICK) == _values().xp
    assert lesson_grant(student, 1, TICK) == 0 and lesson_grant(_student(level=2), 1, TICK) == 0


def test_one_level_apart_the_grant_stops_one_point_short():
    assert lesson_grant(_student(points=90), 2, TICK) == 9
    assert lesson_grant(_student(points=99), 2, TICK) == 0


def test_a_rested_student_is_clamped_after_the_multiplier():
    body = _student(points=90)
    rested = replace(body, biological=replace(body.biological, well_rested_until=TICK))

    grant = lesson_grant(rested, 2, TICK)

    assert grant == 6 and int(grant * 1.5) <= 9 < int((grant + 1) * 1.5)


def test_the_plan_is_one_transfer_for_the_price():
    student, teacher = _student(), _teacher()

    intent = plan_lesson(_state(student, teacher), student, teacher.id)

    assert (intent.source_kind, intent.source_id, intent.gold_cost, intent.reward_upd.xp_gain) == ("LESSON", teacher.id, _values().price, _values().xp)
    assert intent.transaction_id == lesson_transaction_id(student.id, TICK)


@pytest.mark.parametrize("student, teacher, reason", [
    (_student(), _teacher(x=15.0), ReasonCode.SOURCE_MISSING),
    (_student(level=3), _teacher(), ReasonCode.TARGET_INVALID),
    (_student(gold=RESERVE + 9), _teacher(), ReasonCode.INSUFFICIENT_GOLD),
])
def test_each_gate_has_its_reason_and_ends_the_task(student, teacher, reason):
    state = _state(student, teacher)

    assert plan_lesson(state, student, teacher.id) == reason
    assert lesson_task(state, student, _project(), _project().objectives[0]) is None
    assert _is_unrecoverable_action_failure("LESSON", "FAILURE", reason.value)


def test_a_second_lesson_the_same_day_is_refused_and_the_next_day_it_is_taken():
    student, teacher = _student(), _teacher()
    taken = [lesson_transaction_id(student.id, TICK)]

    assert plan_lesson(_state(student, teacher, processed=taken), student, teacher.id) == ReasonCode.IDEMPOTENCY_VIOLATION
    assert not isinstance(plan_lesson(_state(student, teacher, tick=TICK + TICKS_PER_DAY, processed=taken), student, teacher.id), ReasonCode)


def test_the_resolver_moves_the_price_to_the_teacher_or_nothing_at_all():
    student, teacher = _student(), _teacher()
    state = _state(student, teacher)
    intent = plan_lesson(state, student, teacher.id)

    result = ResourceTransactionResolver.resolve(state, student, intent)
    short = ResourceTransactionResolver.resolve(state, student, intent, inventory_override=replace(student.inventory, gold=intent.gold_cost - 1))

    assert result.accepted and result.inventory_update.gold_delta == -intent.gold_cost
    assert (result.source_debit.entity_id, result.source_debit.inventory_update.gold_delta) == (teacher.id, intent.gold_cost)
    assert result.reward_update.xp_gain == _values().xp
    assert (short.accepted, short.reason, short.source_debit, short.reward_update) == (False, ReasonCode.INSUFFICIENT_GOLD, None, None)


def test_the_router_takes_the_lesson_in_reach():
    student, teacher = _student(), _teacher()

    update = ActionRouter.execute_action(student, {"action": "LESSON", "target_id": teacher.id}, TICK, context=_state(student, teacher))[student.id]

    assert [t.source_kind for t in update.resource_transfers] == ["LESSON"]


def test_a_body_with_no_shared_language_is_never_a_teacher():
    student = _student()
    stranger = _teacher()
    stranger = replace(stranger, identity=replace(stranger.identity, properties={**stranger.identity.properties, "cognition_profile_id": "instinctive_animal"}))

    assert find_teacher(_state(student, stranger), student) is None


def test_the_bid_is_the_pull_times_the_base_and_gain_and_nothing_at_the_ceiling():
    option = strength_settings().options[0]
    student, teacher = _student(), _teacher(x=14.0)

    bid = StrengthScorer().score(student, _state(student, teacher))

    assert bid.target_id == TAUGHT and bid.errand_act == ErrandAct.LESSON.value
    assert bid.utility == pytest.approx(min(option.bid_cap, 0.9 * (option.bid_base + option.bid_per_gain)))
    for blocked in (_student(points=99), _student(gold=RESERVE), _student(profile="cautious_forager")):
        assert StrengthScorer().score(blocked, _state(blocked, _teacher(x=14.0, level=2))).utility == 0.0


def test_a_high_drive_clears_the_winner_floor_one_level_below():
    student = _student()

    assert StrengthScorer().score(student, _state(student, _teacher(x=14.0, level=2))).utility >= TIER5_WINNER_UTILITY_FLOOR


def test_an_accepted_lesson_ends_it_arrived_also_seen_after_midnight():
    project = _project(created=TICKS_PER_DAY - 10, until=TICKS_PER_DAY + 190)
    taken = [lesson_transaction_id(1, TICKS_PER_DAY - 5)]

    assert _end(_student(), _teacher(), project=project, tick=TICKS_PER_DAY + 7, processed=taken) == ProjectEnd.ARRIVED


def test_a_gone_teacher_ends_it_and_it_is_spent_at_its_tick():
    assert _end(_student(), _teacher(x=60.0)) == ProjectEnd.PLACE_GONE
    assert _end(_student(), _teacher(x=15.0), project=_project(until=TICK)) == ProjectEnd.TIME_SPENT


def test_at_the_teacher_it_goes_on_while_a_lesson_is_offered_and_is_refused_with_none():
    assert _end(_student(), _teacher()) is None
    assert _end(_student(gold=RESERVE), _teacher()) == ProjectEnd.REFUSED


@pytest.mark.parametrize("ended_by", [ProjectEnd.REFUSED, ProjectEnd.ARRIVED])
def test_a_refused_or_taken_lesson_rests_every_lesson(ended_by):
    ended = end_record(_project(), ProjectStatus.ABANDONED, ended_by, TICK)
    body = _student()
    body = replace(body, strategic=replace(body.strategic, projects={ended.id: ended}))

    assert resting(body, GoalKind.STRENGTH, "lesson", "body:3", TICK + errand_settings().rest_ticks - 1)
