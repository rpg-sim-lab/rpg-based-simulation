"""Takes the price of the way off every goal's score (Bible ch04), before the score modifiers: the price and its goal then shrink together, and a goal has one price
before it is chosen and while it runs. The price is the land (`engine.land_cost`) and the known danger (`engine.danger_cost`). Which goals are priced, and their default
stay, is data (`engine.land_cost.goal_land_rows`). Reads only."""
from __future__ import annotations

from dataclasses import replace
from typing import List, Optional, Tuple

from src.ai.goals.base import GoalScore
from src.content.danger_settings import danger_settings
from src.content.recover_settings import recover_settings
from src.core.action_record import names_target
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.need_lines import SLEEP_LINE, STARVING_LINE
from src.core.state import AuthoritativeState, EntityState
from src.engine.danger_cost import (
    PricedDanger,
    danger_on_way,
    dangers_to_a_goal,
    priced_dangers,
)
from src.engine.decision.danger_reading import DangerReading
from src.engine.land_cost import goal_land_rows, land_cost

_CRITICAL_LINES = {"hunger": STARVING_LINE, "sleep_debt": SLEEP_LINE}  # by the need's own name on the biological component


def _ticks_still_to_come(entity: EntityState, state: AuthoritativeState, score: GoalScore) -> int | None:
    """What is left of the act the current project is doing at this goal's target, or None when the goal's act is not running."""
    running = entity.action
    if running is None:
        return None
    current = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if current is None or current.kind != score.kind or not names_target(score.target_id, running.target):
        return None
    return max(0, running.until_tick - state.tick)


def _past_critical_line(entity: EntityState, score: GoalScore) -> bool:
    """True when the goal meets a need (which goals do is data, ``critical_need_goals``) that is at or past its consequence line."""
    need = danger_settings().critical_need_goals.get(score.kind)
    return need is not None and getattr(entity.biological, need) >= _CRITICAL_LINES[need]


def _taken_off(entity: EntityState, score: GoalScore, land: float, danger: float) -> GoalScore:
    """``score`` with the price of its way taken off: ``land`` plus ``danger``, capped, never below 0 or, for a need past its critical line, below the winner floor."""
    price = min(recover_settings().health_weight, land + danger)
    if price <= 0.0:
        return score
    floor = min(score.utility, TIER5_WINNER_UTILITY_FLOOR) if _past_critical_line(entity, score) else 0.0
    left = max(floor, score.utility - price)
    taken = score.utility - left
    land_taken = min(land, taken)
    return replace(score, utility=left, escalation=min(score.escalation, left), land_price=land_taken, danger_price=taken - land_taken)


def price_land(entity: EntityState, state: AuthoritativeState, scores: List[GoalScore], reading: Optional[DangerReading] = None) -> List[GoalScore]:
    """``scores`` with each priced goal's way taken off its utility: its land plus the worst known danger, together at most the land price's whole weight. Never below 0, and
    for a need past its critical line never below the winner floor. The part a pressing need added is cut only once the rest is gone. ``reading`` is the body's danger
    reading when the caller holds it."""
    rows = goal_land_rows()
    priced: List[GoalScore] = []
    dangers: Optional[Tuple[PricedDanger, ...]] = None  # read once for the whole decision, and only when some goal has a way
    for score in scores:
        row = rows.get(score.kind)
        if row is None or not row.priced or score.utility <= 0.0:
            priced.append(score)
            continue
        stay = _ticks_still_to_come(entity, state, score)
        if stay is None:
            stay = row.stay_ticks if score.stay_ticks is None else score.stay_ticks
        where = score.target_pos or score.land_pos
        land = land_cost(entity, state, where, stay)
        danger = 0.0
        if where is not None:
            if dangers is None:
                dangers = priced_dangers(entity, state, reading)
            to_goal = dangers_to_a_goal(dangers, score.target_id, score.target_entity_id, where, score.to_a_fight)
            danger = danger_on_way(entity, state, to_goal, where)
        priced.append(_taken_off(entity, score, land, danger))
    return priced
