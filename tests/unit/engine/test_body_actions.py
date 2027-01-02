"""The one place where a gathering stops, ends and starts (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): one tick of `BodyActionPhase` on a body and a node."""
from dataclasses import replace

import pytest

from src.content.actions import action_row
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.busy import (
    ENDED_ACTION_KEY,
    STOP_ACTION_KEY,
    ask_stop,
    gathering,
    swinging,
)
from src.core.state import (
    AuthoritativeState,
    InventoryComponent,
    ItemStack,
    ResourceNodeState,
)
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases import body_actions
from src.engine.pipeline_phases.body_actions import BodyActionPhase

NODE, BODY, TICK = 101, 1, 5
_REQUEST = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": NODE})


def _state(*, working=True, until=TICK + 5, charges=3, tick=TICK, **body):
    node = ResourceNodeState(id=NODE, kind="wood_node", position=(0.0, 1.0), yields_item="wood", remaining_charges=charges, max_charges=3, required_ticks=10)
    one = V2EntityBuilder(BODY).kind("human").location(0.0, 0.0).combat(hp=100, max_hp=100, readiness=40.0).lifecycle(active=True).build()
    if working:
        one = replace(one, action=ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, NODE), since_tick=1, until_tick=until))
    one = replace(one, **body)
    return AuthoritativeState(tick=tick, seed=1, entities={BODY: one}, resource_nodes={NODE: node})


def _run(state, **entity_update):
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, **entity_update)} if entity_update else {})
    return BodyActionPhase.run(state, update)


@pytest.mark.parametrize("first_since,second_since,winner", [(3, 1, 2), (1, 1, 1)], ids=["the_earlier_starter", "same_start_the_lower_id"])
def test_of_two_that_end_on_one_thing_the_earlier_starter_gets_it(first_since, second_since, winner):
    state = _state(working=False, charges=1)
    bodies = {}
    for e_id, since in ((1, first_since), (2, second_since)):
        record = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, NODE), since_tick=since, until_tick=TICK)
        bodies[e_id] = replace(state.entities[BODY], id=e_id, action=record)
    out = BodyActionPhase.run(replace(state, entities=bodies), StateUpdate()).entity_updates
    loser = 3 - winner
    assert [t.source_id for t in out[winner].resource_transfers] == [NODE]
    assert not out[loser].resource_transfers and out[loser].action.clear_reason is ActionClearReason.TARGET_GONE


def _turn(state, **entity_update):
    return _run(state, **entity_update).entity_updates.get(BODY)


def _reason(state, **entity_update):
    change = _turn(state, **entity_update).action
    assert change.clear and change.set_record is None
    return change.clear_reason


def test_a_running_action_is_left_alone_until_its_last_tick():
    turn = _turn(_state())

    assert turn.action is None and turn.task is None and not turn.resource_transfers
    assert turn.stamina_update.current_delta == -0.2, "the tick's price is all that is staged"


def test_a_request_starts_the_record_and_empties_the_task():
    turn = _turn(_state(working=False), task=_REQUEST)

    record = turn.action.set_record
    assert (record.action, record.target.number, record.since_tick) == ("harvest_heavy", NODE, TICK)
    assert record.until_tick == TICK + 9, "ten ticks at strength 5 and below, the start tick included"
    assert turn.task.payload_set == {} and turn.readiness_delta == 0.0


def test_the_last_tick_gives_the_goods_and_clears():
    turn = _turn(_state(until=TICK))

    assert turn.action.clear_reason is ActionClearReason.FINISHED
    assert [(t.source_kind, t.source_id, t.items_add[0].item_id) for t in turn.resource_transfers] == [("NODE", NODE, "wood")]


def test_a_hit_by_the_rows_numbers_stops_it_and_a_smaller_one_does_not():
    assert _reason(_state(), combat=CombatUpdate(damage_taken=10)) is ActionClearReason.HIT
    assert _turn(_state(until=TICK), combat=CombatUpdate(damage_taken=1)).action.clear_reason is ActionClearReason.FINISHED
    assert _turn(_state(), combat=CombatUpdate(damage_taken=5)).action is None, "5 of 100 is not above the row's 5 %"


def test_a_hit_in_the_last_tick_still_stops_it_and_nothing_is_gained():
    turn = _turn(_state(until=TICK), combat=CombatUpdate(damage_taken=50))

    assert turn.action.clear_reason is ActionClearReason.HIT and not turn.resource_transfers


def test_a_dead_body_stops():
    assert _reason(_state(), combat=CombatUpdate(alive_set=False, hp_delta=-100)) is ActionClearReason.DIED


def test_a_body_brought_down_by_tiredness_stops():
    state = _state()
    tired = replace(state.entities[BODY].biological, sleep_debt=10_000.0)

    assert _reason(_state(biological=tired)) is ActionClearReason.COLLAPSED


def test_a_step_that_leaves_the_node_stops_it():
    assert _reason(_state(), new_position=(0.0, 5.0), moved_this_tick=True) is ActionClearReason.OUT_OF_REACH


def test_another_choice_stops_it_and_keeps_its_own_task():
    walk = TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": (5.0, 5.0)})

    turn = _turn(_state(), task=walk)

    assert turn.action.clear_reason is ActionClearReason.CHOSE_OTHER and turn.task == walk


def test_asking_for_the_same_node_again_changes_nothing_but_the_task():
    turn = _turn(_state(), task=_REQUEST)

    assert turn.action is None and turn.task.payload_set == {}


def test_asking_for_another_what_at_the_same_node_is_another_choice():
    other = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": NODE, "what": "bark"})

    turn = _turn(_state(), task=other)

    assert turn.action.clear_reason is ActionClearReason.CHOSE_OTHER
    assert (turn.action.set_record.target.number, turn.action.set_record.what) == (NODE, "bark")


def test_two_sorts_of_action_at_one_building_are_two_requests():
    smith = ActionTarget(TargetSort.BUILDING, 7)

    assert body_actions.ActionRequest("work", smith) != body_actions.ActionRequest("mend", smith)
    assert body_actions.ActionRequest("work", smith) == body_actions.ActionRequest("work", smith)


def test_an_action_on_the_body_itself_is_neither_a_blow_nor_gathering():
    record = ActionRecord("repair", ActionTarget(TargetSort.SELF, BODY), since_tick=1, until_tick=TICK)
    one = replace(_state().entities[BODY], action=record)

    assert not swinging(one) and not gathering(one)


def test_a_spent_node_stops_it_even_in_the_last_tick():
    turn = _turn(_state(charges=0, until=TICK))

    assert turn.action.clear_reason is ActionClearReason.TARGET_GONE and not turn.resource_transfers


def test_a_full_bag_stops_it_even_in_the_last_tick():
    full = InventoryComponent(max_slots=1, items=[ItemStack("iron_sword", 1)])

    turn = _turn(_state(until=TICK, inventory=full))

    assert turn.action.clear_reason is ActionClearReason.BAG_FULL and not turn.resource_transfers


def test_a_body_stopped_by_something_else_starts_nothing_in_the_same_tick():
    turn = _turn(_state(), task=_REQUEST, combat=CombatUpdate(damage_taken=50))

    assert turn.action.set_record is None and turn.action.clear_reason is ActionClearReason.HIT


def test_a_row_priced_in_stamina_is_paid_each_tick_and_stops_an_empty_body(monkeypatch):
    priced = action_row("harvest_heavy").model_copy(update={"stamina_per_tick": 2.0})
    monkeypatch.setattr(body_actions, "action_row", lambda _name: priced)

    assert _turn(_state()).stamina_update.current_delta == -2.0
    state = _state()
    spent = replace(state.entities[BODY].stamina, current=1.0)
    assert _reason(_state(stamina=spent)) is ActionClearReason.NO_STAMINA


def _asking(**parts):
    """An idle body beside the node whose task asks to gather."""
    state = _state(working=False, **parts)
    one = state.entities[BODY]
    one = replace(one, task=replace(one.task, work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": NODE}))
    return replace(state, entities={BODY: one})


@pytest.mark.parametrize("ready,starts", [(TICK - 0.5, True), (float(TICK), True), (TICK + 0.4, False)], ids=["long_over", "over_now", "still_running"])
def test_an_action_starts_only_when_the_last_steps_time_is_over(ready, starts):
    state = _asking()
    one = state.entities[BODY]
    state = replace(state, entities={BODY: replace(one, navigation=replace(one.navigation, step_ready_tick=ready))})
    turn = _turn(state)

    assert (turn is not None and turn.action.set_record is not None) is starts, "until then the request stands"


def test_a_request_the_body_has_not_the_stamina_for_is_taken_up(monkeypatch):
    priced = action_row("harvest_heavy").model_copy(update={"stamina_per_tick": 2.0})
    monkeypatch.setattr(body_actions, "action_row", lambda _name: priced)
    spent = replace(_state().entities[BODY].stamina, current=1.0)

    turn = _turn(_asking(stamina=spent))

    assert turn.action is None and turn.task.payload_set == {}, "the body decides anew"


def test_a_new_long_term_plan_only_asks_and_the_next_action_step_clears():
    state = _state()
    asked = ask_stop(state.entities[BODY], EntityUpdate(entity_id=BODY))
    assert asked.action is None and STOP_ACTION_KEY in asked.task.payload_set

    waiting = ApplyPath.apply_generation(state, StateUpdate(entity_updates={BODY: asked}))
    turn = _turn(waiting)

    assert turn.action.clear_reason is ActionClearReason.CHOSE_OTHER
    assert turn.task.payload_set == {ENDED_ACTION_KEY: "action_ended"}, "the body decides on the next tick, not at its next usual turn"


def test_a_request_asked_to_stop_starts_nothing():
    state = _asking()
    asked = ask_stop(state.entities[BODY], EntityUpdate(entity_id=BODY))

    turn = _turn(ApplyPath.apply_generation(state, StateUpdate(entity_updates={BODY: asked})))

    assert turn.action is None and turn.task.payload_set == {ENDED_ACTION_KEY: "action_ended"}


@pytest.mark.parametrize("action,sort", [("harvest_heavy", TargetSort.NODE), ("loot", TargetSort.CORPSE), ("paid_shift", TargetSort.BUILDING)])
def test_every_kind_of_action_can_be_asked_to_stop(action, sort):
    one = replace(_state().entities[BODY], action=ActionRecord(action, ActionTarget(sort, NODE), since_tick=1, until_tick=TICK + 5))

    assert STOP_ACTION_KEY in ask_stop(one, EntityUpdate(entity_id=BODY)).task.payload_set


@pytest.mark.parametrize("working, expected", [(True, 40.0), (False, None)])
def test_the_bar_stands_still_while_the_action_lasts(working, expected):
    state = _state(working=working)
    one = state.entities[BODY]
    state = replace(state, entities={BODY: replace(one, combat=replace(one.combat, readiness_speed=10.0))})

    after = ApplyPath.apply_generation(state, StateUpdate()).entities[BODY]

    assert after.combat.readiness == (expected if expected is not None else 50.0)
