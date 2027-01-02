"""TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME: the inn meal's price and relief are values of its service row, and one visit to an inn is one meal."""
from __future__ import annotations

from dataclasses import replace

import pytest
from pydantic import ValidationError

from src.content.service_rows import inn_meal
from src.content.settings_schema import ServiceRowDefinition
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, StateUpdate
from src.engine import meals
from src.engine.economy import ResourceTransactionSystem

INN, OTHER_INN = 10, 11


def _hungry(coin=10, hunger=83.0, stands_at=INN):
    body = V2EntityBuilder(1).kind("human").location(20.0, 19.0).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).inventory(gold=coin).build()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=str(stands_at), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, biological=replace(body.biological, hunger=hunger),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _state(body):
    return AuthoritativeState(tick=5, seed=1, entities={body.id: body}, buildings={INN: BuildingState(id=INN, kind="inn", position=(20.0, 20.0))})


def _paid(body, offered_to=None):
    """What lands on ``body`` when the meal offered to it (as it stood when offered, ``offered_to``) is resolved."""
    state = _state(body)
    offer = meals.inn_meal_offer(offered_to or body, INN, 5)
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, resource_transfers=[offer])})
    return ResourceTransactionSystem.resolve_all(state, update).entity_updates[body.id]


def test_the_meal_ends_the_visit_with_coin_and_food():
    out = _paid(_hungry())

    assert out.biological.hunger_delta == -60.0 and out.inventory.gold_delta == -5
    assert [p.status for p in out.strategic.projects_add_or_update] == [ProjectStatus.COMPLETED] and out.strategic.current_project_id_set == ""


def test_coin_short_at_the_payment_leaves_the_visit_open():
    out = _paid(_hungry(coin=4), offered_to=_hungry(coin=5))

    assert out.biological is None and out.inventory is None and out.strategic is None


def test_a_meal_at_another_inn_than_the_visits_ends_no_visit():
    assert meals.inn_meal_offer(_hungry(stands_at=OTHER_INN), INN, 5).strategic_upd is None


def test_the_inn_meal_follows_its_row(monkeypatch):
    monkeypatch.setattr(meals, "inn_meal", lambda: ServiceRowDefinition(id="inn_meal", price=7, hunger_relief=30.0))

    monkeypatch.setattr("src.engine.service_admission.inn_meal", meals.inn_meal)

    offer = meals.inn_meal_offer(_hungry(), INN, 5)
    assert offer.biological_upd.hunger_delta == -30.0 and offer.gold_cost == 7
    assert (inn_meal().price, inn_meal().hunger_relief) == (5, 60.0)


@pytest.mark.parametrize("wrong", [{"price": -1}, {"price": 5.5}, {"hunger_relief": 0.0}, {"hunger_relief": 101.0}])
def test_a_wrong_row_value_is_refused(wrong):
    with pytest.raises(ValidationError):
        ServiceRowDefinition(**{"id": "inn_meal", "price": 5, "hunger_relief": 60.0, **wrong})
