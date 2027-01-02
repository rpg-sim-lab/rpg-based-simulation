"""Takes the price of land off every goal's score (Bible ch04), before the score modifiers: the price and its goal then shrink together, and a goal has one price
before it is chosen and while it runs. Which goals are priced, and their default stay, is data (`engine.land_cost.goal_land_rows`). Reads only."""
from __future__ import annotations

from dataclasses import replace
from typing import List

from src.ai.goals.base import GoalScore
from src.core.action_record import names_target
from src.core.state import AuthoritativeState, EntityState
from src.engine.land_cost import goal_land_rows, land_cost


def _ticks_still_to_come(entity: EntityState, state: AuthoritativeState, score: GoalScore) -> int | None:
    """What is left of the act the current project is doing at this goal's target, or None when the goal's act is not running."""
    running = entity.action
    if running is None:
        return None
    current = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if current is None or current.kind != score.kind or not names_target(score.target_id, running.target):
        return None
    return max(0, running.until_tick - state.tick)


def price_land(entity: EntityState, state: AuthoritativeState, scores: List[GoalScore]) -> List[GoalScore]:
    """``scores`` with each priced goal's land taken off its utility, never below 0. The part a pressing need added is cut only once the rest is gone."""
    rows = goal_land_rows()
    priced: List[GoalScore] = []
    for score in scores:
        row = rows.get(score.kind)
        if row is None or not row.priced or score.utility <= 0.0:
            priced.append(score)
            continue
        stay = _ticks_still_to_come(entity, state, score)
        if stay is None:
            stay = row.stay_ticks if score.stay_ticks is None else score.stay_ticks
        price = min(score.utility, land_cost(entity, state, score.target_pos or score.land_pos, stay))
        if price <= 0.0:
            priced.append(score)
            continue
        left = score.utility - price
        priced.append(replace(score, utility=left, escalation=min(score.escalation, left), land_price=price))
    return priced
