"""A bed, a meal and a sale land with their action, on whatever tick the decision was made (``building_services.py``); the cadence-gated town
phase attaches none, so a service is never delivered twice; a hunger project that visited a shop ends once nothing is left to sell."""
import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.state import EquipSlot, ItemStack
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.core.strategic import GoalKind
from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.domain.action_router import ActionRouter
from src.engine.town_resolution import TownResolutionSystem
from src.engine.building_arrival import building_arrival_update
from tests.unit.world.test_sell_is_a_chosen_act import _world


@pytest.mark.parametrize("tick", [1, 3, 7, 11, 13, 17])
def test_the_sale_lands_on_any_tick_not_only_on_the_town_cadence(tick):
    from dataclasses import replace
    state, ent, shop = _world([ItemStack("wood", 4)])
    state = replace(state, tick=tick)
    out = ActionRouter.execute_action(ent, {"action": "SELL", "target_id": 10}, tick, None, state)[1]
    assert [t.source_kind for t in out.resource_transfers] == ["SHOP_SELL"]


@pytest.mark.parametrize("tick", [1, 10, 20, 30])
def test_the_town_phase_attaches_no_service_so_none_is_delivered_twice(tick):
    from dataclasses import replace
    state, ent, shop = _world([ItemStack("wood", 4)])
    state = replace(state, tick=tick)
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, task=TaskUpdate(
        work_kind_set="ENTITY_ACT", payload_set={"action": "SELL", "target_id": 10}))})
    out = TownResolutionSystem.resolve(state, update).entity_updates.get(1)
    assert out is None or not out.resource_transfers


def _hunger_project(target):
    objective = ObjectiveState(id="hunger_10", kind=ObjectiveKind.REACH_LOCATION, target=str(target), target_position=(5.0, 5.0),
                               status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="proj_hunger_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE,
                        score=100.0, objectives=[objective], active_objective_id=objective.id)


def test_a_shop_visit_stays_open_while_a_sale_remains_and_ends_when_nothing_is_left_to_sell():
    from dataclasses import replace
    state, ent, shop = _world([ItemStack("wood", 4)])
    project = _hunger_project(10)
    # TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: the arrival asks the door once; ``finished_visit`` and its second question are gone
    remaining = building_arrival_update(state, ent, project, shop.id)
    assert remaining.strategic is None and remaining.task.payload_set["action"] == "SELL"  # still something to sell
    empty = replace(ent, inventory=replace(ent.inventory, items=[]))
    done = building_arrival_update(state, empty, project, shop.id).strategic
    assert done.projects_add_or_update[0].status == ProjectStatus.COMPLETED and done.current_project_id_set == ""
    assert done.projects_add_or_update[0].objectives[0].status == ObjectiveStatus.RESOLVED


def test_the_tactical_arrival_at_a_shop_sells_first_and_ends_the_visit_when_nothing_remains():
    from dataclasses import replace
    from src.engine.tactical import TacticalDecisionSystem
    state, ent, shop = _world([ItemStack("wood", 4)])
    project = _hunger_project(10)
    strategic = replace(ent.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id="hunger_10")
    holder = replace(ent, strategic=strategic)
    state = replace(state, entities={1: holder})
    sells = TacticalDecisionSystem.evaluate_entity_intent(state, holder)
    assert sells.task.payload_set["action"] == "SELL"
    empty = replace(holder, inventory=replace(holder.inventory, items=[]))
    ends = TacticalDecisionSystem.evaluate_entity_intent(replace(state, entities={1: empty}), empty)
    assert ends.strategic.current_project_id_set == "" and ends.task is None


@pytest.mark.parametrize("law", ["ATOMIC", "CLAMP"])
@pytest.mark.parametrize("kind,action", [("inn", "EAT"), ("inn", "REST"), ("home", "REST")])
@pytest.mark.parametrize("gold", [50, 3, 0])
def test_every_building_service_payment_is_credited_to_the_building_that_served_it(monkeypatch, law, kind, action, gold):
    """[TAG B RESHAPE] EXCH-02: the payer's debit equals the building's credit for every TOWN_SERVICE a building serves; no coin vanishes. Per payment law (the price field follows the law,
    `service_admission.price_fields`): CLAMP charges what the subject holds (the debit equals the credit); ATOMIC serves a subject holding the full price and issues NO service transfer to one that cannot pay."""
    from dataclasses import replace

    from src.core.conservation import ResourceTransactionResolver, service_price
    from src.engine import service_admission
    from src.engine.service_prices import REST_PRICE_GOLD
    from tests.helpers.meal import meal_update
    from tests.meal_values import EAT_PRICE_GOLD
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", service_admission.PaymentLaw[law])
    price = {"EAT": EAT_PRICE_GOLD, "REST": REST_PRICE_GOLD}[action]
    state, ent, shop = _world([])
    building = replace(shop, kind=kind)
    state = replace(state, buildings={10: building})
    ent = replace(ent, inventory=replace(ent.inventory, gold=gold))
    if action == "EAT":  # a meal is an action of the ``eat`` row: its charge comes with its last tick
        update = meal_update(ent, replace(state, entities={1: ent}), target_id=10)
    else:
        update = ActionRouter.execute_action(ent, {"action": action, "target_id": 10}, state.tick, None, state)[1]
    charges = [t for t in update.resource_transfers if t.source_kind == "TOWN_SERVICE"]
    if law == "ATOMIC" and gold < price:
        assert charges == []  # [TAG A, new ATOMIC gold-0 case for class 3] a subject that cannot pay in full is issued no service at all
        return
    (charge,) = charges
    assert service_price(charge) == price
    result = ResourceTransactionResolver.resolve(state, ent, charge, reservations={})
    assert result.accepted
    paid = min(gold, price)  # CLAMP: a broke subject pays only what it holds; ATOMIC: gold >= price here, so paid == price
    if paid == 0:
        assert result.building_update is None  # nothing was paid, nothing to credit
        return
    assert charge.source_id == 10 and result.building_update.building_id == 10
    assert result.building_update.inventory.gold_delta == paid  # the building's credit is what the payer actually paid
    assert result.inventory_update.gold_delta == -paid  # the payer's debit is exactly what the building is credited (TCK-20261118: the resolver never leans on the apply clamp)


@pytest.mark.parametrize("gold", [50, 4, 0])
def test_a_repair_at_the_blacksmith_in_reach_is_credited_to_that_blacksmith(gold):
    from dataclasses import replace

    from src.core.conservation import ResourceTransactionResolver
    state, ent, shop = _world([])
    smith = replace(shop, kind="blacksmith")
    ent = replace(ent, inventory=replace(ent.inventory, gold=gold),
                  equipment=replace(ent.equipment, slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: 60.0}),
                  action=ActionRecord("repair", ActionTarget(TargetSort.BUILDING, 10), since_tick=1, until_tick=40))
    state = replace(state, tick=40, buildings={10: smith}, entities={1: ent})
    # TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR: a repair lands at the end of its action, no longer with the ask
    out = BodyActionPhase.run(state, StateUpdate())
    charges = out.entity_updates[1].resource_transfers
    if gold <= 20:  # nothing above the coin kept for meals and a bed: refused and counted, no coin moves
        assert not charges and out.rejections_delta["MEND_NO_COIN"] == 1
        return
    (charge,) = charges
    assert charge.source_id == 10  # the payee is the blacksmith in reach, not an unnamed "BLACKSMITH"
    result = ResourceTransactionResolver.resolve(state, ent, charge, reservations={})
    assert result.accepted
    assert result.building_update.inventory.gold_delta == charge.gold_cost == -result.inventory_update.gold_delta == 16


@pytest.mark.parametrize("gold", [0, 3, 50])
def test_a_hungry_subject_at_the_inn_is_dispatched_to_eat_only_if_it_can_pay(gold):  # [TAG C REMOVED LAW] was: ..._eats_whatever_it_holds_while_free_meals_stand
    """Decision 73: nothing is free, so the arrival dispatch at an inn is a meal only for a subject holding the price (5); a broke subject is not dispatched to eat (the project ends or
    the shift branch decides). History: under free meals an earlier cut dispatched a shift of work to a broke subject, which fed no one (wildlife ever-ate fell from 2.6 to 0.4 per run)."""
    from dataclasses import replace

    from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
    from src.engine.building_arrival import building_arrival_update
    state, ent, shop = _world([], gold=gold)
    inn = replace(shop, kind="inn")
    state = replace(state, buildings={10: inn})
    ent = replace(ent, biological=replace(ent.biological, hunger=70.0))
    project = _hunger_project(10)
    task = building_arrival_update(state, ent, project, 10).task
    if gold >= 5:
        assert task.payload_set["action"] == "EAT"
    else:
        assert task is None or task.payload_set.get("action") != "EAT"
