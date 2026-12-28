"""A body takes a lesson from a stronger one: who may teach it, how much one lesson gives and the one transfer it is (TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE).

The teacher stays passive: it decides nothing and spends no time. Willing means not hostile and the price paid. A level is read only for bodies the student can talk to. Reads only: the
transfer is judged and applied by the resource resolver. No kind or role is named."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple

from src.content.progression_settings import progression_settings
from src.content.settings_schema import LessonValues
from src.content.strength_settings import strength_settings
from src.core.enums import ReasonCode
from src.core.strategic import body_target_id, lesson_transaction_id
from src.core.updates import ResourceTransferIntent, RewardUpdate
from src.engine.coin_reserve import coin_reserve
from src.engine.evolution import xp_multiplier
from src.engine.news import teller_in_reach, will_answer, willing_tellers
from src.engine.tile_distance import manhattan_tile_distance
from src.progression.leveling import LevelingService


def _values() -> LessonValues:
    return strength_settings().acts.lesson


def lesson_grant(student: Any, teacher_level: int, tick: int) -> int:
    """The experience one lesson gives, before the multiplier: at most the data amount, and so that after the multiplier the student stays at least one point short of the teacher's level.
    0 for a teacher not above the student. A fight's experience in the same tick is not counted."""
    level = student.identity.evolution_level
    if teacher_level <= level:
        return 0
    settings = progression_settings()
    to_teacher = sum(LevelingService.get_xp_required(step, settings) for step in range(level, teacher_level))
    headroom = to_teacher - student.identity.evolution_points - 1
    multiplier = xp_multiplier(student, tick)
    grant = max(0, min(_values().xp, headroom))
    while grant > 0 and int(grant * multiplier) > headroom:
        grant -= 1
    return grant


def can_pay_lesson(student: Any) -> bool:
    """True when the price comes out of coin above the kept-back reserve. With no reserve set nothing is paid (``engine.coin_reserve``)."""
    reserve = coin_reserve()
    return reserve is not None and student.inventory.gold - reserve >= _values().price


def find_teacher(state: Any, student: Any, accept: Callable[[Any], bool] = lambda teacher: True) -> Optional[Any]:
    """The nearest body the student can ask that has something to teach it and passes ``accept`` (ties: the higher level, then the id), or None."""
    found = [body for body in willing_tellers(state, student) if accept(body) and lesson_grant(student, body.identity.evolution_level, state.tick) > 0]
    return min(found, key=lambda b: (manhattan_tile_distance(student.navigation.position, b.navigation.position), -b.identity.evolution_level, b.id), default=None)


def lesson_prospect(state: Any, student: Any, accept: Callable[[Any], bool]) -> Optional[Tuple[float, Any]]:
    """The way's offer before setting out: the levels the teacher stands above the student beyond the first, and the teacher; None when the student cannot pay or sees no teacher."""
    if not can_pay_lesson(student):
        return None
    teacher = find_teacher(state, student, accept)
    return None if teacher is None else (float(teacher.identity.evolution_level - student.identity.evolution_level - 1), teacher)


def plan_lesson(state: Any, student: Any, teacher_id: int) -> ResourceTransferIntent | ReasonCode:
    """The one transfer of a lesson with this teacher now, or why there is none. One a day is the resolver's exactly-once rule on the transfer's id; it is not asked here, because the walk
    step runs on a worker, whose packet does not carry the processed ids."""
    values = _values()
    teacher = teller_in_reach(state, student, teacher_id, values.talk_tiles)
    if teacher is None or not will_answer(state, teacher, student):
        return ReasonCode.SOURCE_MISSING
    grant = lesson_grant(student, teacher.identity.evolution_level, state.tick)
    if grant <= 0:
        return ReasonCode.TARGET_INVALID
    if not can_pay_lesson(student):
        return ReasonCode.INSUFFICIENT_GOLD
    transaction_id = lesson_transaction_id(student.id, state.tick)
    return ResourceTransferIntent(source_id=teacher.id, source_kind="LESSON", gold_cost=values.price, reward_upd=RewardUpdate(xp_gain=grant), transfer_kind="LESSON",
                                  transaction_id=transaction_id)


def stands_by_teacher(state: Any, student: Any, teacher_id: int) -> bool:
    """True when a student that can be asked stands within talk reach of this teacher: only then is having no lesson a refusal."""
    return teller_in_reach(state, student, teacher_id, _values().talk_tiles) is not None


def lesson_task(state: Any, body: Any, project: Any, objective: Any) -> Optional[Dict[str, Any]]:
    """The lesson's task once the student can take it from the teacher its errand names, else None."""
    teacher_id = body_target_id(objective.target)
    return None if isinstance(plan_lesson(state, body, teacher_id), ReasonCode) else {"action": "LESSON", "target_id": teacher_id}
