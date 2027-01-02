"""The ways of the errand goals that act through a way (better gear, strength): one row per (project kind, act), holding what the scorer reads before setting out and the task issued at the place
(TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR). A new way is a new row here and in its goal's settings; neither the scorers nor the step name one.
Reads only."""
from __future__ import annotations

from types import MappingProxyType
from typing import Any, Callable, Dict, Mapping, NamedTuple, Optional, Sequence, Tuple

from src.core.cognition import CLASS_BUILDING, PLACE_ID_PREFIX, KnownPlace
from src.core.strategic import ErrandAct, GoalKind
from src.engine.building_services import service_building
from src.engine.coin_reserve import coin_reserve
from src.engine.gear_offer import ShopQuery, gear_prospect, stock_pick
from src.engine.lesson import lesson_prospect, lesson_task
from src.strategy.errand import buy_transaction_id

#: The best gain this way offers and where it would be sought, or None. Its arguments are its own goal's: gear takes ``(state, body, place_kinds, serves_action, accept)`` and answers a known place,
#: a lesson takes ``(state, body, accept)`` and answers a body.
Prospect = Callable[..., Optional[Tuple[float, Any]]]
#: ``(state, body, project, objective)``: the task payload that does the way's act at its place now, or None when there is nothing to do there.
DoorTask = Callable[[Any, Any, Any, Any], Optional[Dict[str, Any]]]


class Way(NamedTuple):
    """One way of an errand goal. ``from_reach``: the task may be issued before arriving, and ``door_task`` itself says when the body is near enough (a body is not stood upon).
    ``stay_ticks``: how long the act keeps the body at its place, for the price of land; None = the goal's data row."""
    prospect: Prospect
    door_task: DoorTask
    from_reach: bool = False
    stay_ticks: Optional[int] = None


def _buy_prospect(state: Any, body: Any, kinds: Sequence[str], serves_action: Optional[str], accept: Callable[[KnownPlace], bool]) -> Optional[Tuple[float, KnownPlace]]:
    reserve = coin_reserve()
    prospect = None if reserve is None else gear_prospect(state, body, reserve, ShopQuery(kinds, serves_action, accept))
    return None if prospect is None else (prospect[0].gain, prospect[1])


def _buy_task(state: Any, body: Any, project: Any, objective: Any) -> Optional[Dict[str, Any]]:
    """The one purchase of this errand at the shop its target names, when the body stands at it and something there is worth its coin."""
    reserve = coin_reserve()
    shop = service_building(state, body, "BUY")
    if reserve is None or shop is None or objective.target != f"{PLACE_ID_PREFIX[CLASS_BUILDING]}{shop.id}":
        return None
    item_id = stock_pick(state, body, shop, reserve)
    if item_id is None:
        return None
    return {"action": "BUY", "target_id": shop.id, "item_id": item_id, "transaction_id": buy_transaction_id(body.id, project.id)}


WAYS: Mapping[Tuple[str, str], Way] = MappingProxyType({
    (GoalKind.GEAR.value, ErrandAct.BUY.value): Way(prospect=_buy_prospect, door_task=_buy_task, stay_ticks=0),  # a purchase on arrival
    (GoalKind.STRENGTH.value, ErrandAct.LESSON.value): Way(prospect=lesson_prospect, door_task=lesson_task, from_reach=True),
})


def way_of(project_kind: Any, act: Optional[str]) -> Optional[Way]:
    """The row of this project kind and act, or None (every other errand)."""
    return WAYS.get((str(getattr(project_kind, "value", project_kind)), str(act)))


def way_has_offer(state: Any, body: Any, project: Any, objective: Any) -> bool:
    """True when the errand's way has a task to issue at its place now (``strategy.errand.ErrandWorld.offer``)."""
    way = way_of(project.kind, objective.errand_act)
    return way is not None and way.door_task(state, body, project, objective) is not None
