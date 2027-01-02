"""The one table of the acts that ask for an action record, the lists made from it, and the head start of a running act (TCK-20270102-CHANGING-GEAR-TAKES-TIME)."""
from dataclasses import replace

import pytest

from src.content.actions import action_settings, request_of
from src.content.decision_settings import decision_settings
from src.core import act_table, busy
from src.core.action_record import ActionRecord, ActionRequest, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.decision_bids import Proposal, choose
from src.core.held_intent import HeldAction
from src.core.lodging_rules import REST_AWAKE
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    ChestState,
    InventoryComponent,
    ResourceNodeState,
    TaskComponent,
)
from src.core.strategic import (
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.engine import danger_reports, tactical
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import carry_on_proposal, decide
from src.engine.domain.action_router import ACTS_NEEDING_NO_BAR
from src.engine.pipeline_phases import actions, body_actions
from src.engine.scheduler import DeterministicScheduler
from src.engine.work_shift import SHIFT_ACTION

BODY, PLACE = 1, 9


def _body(**changes):
    one = V2EntityBuilder(BODY).kind("human").location(0.0, 0.0).combat(hp=100, max_hp=100, readiness=40.0).lifecycle(active=True).build()
    return replace(one, **changes)


def test_each_list_of_act_names_is_made_from_the_table():
    assert busy.ACTION_REQUESTS == ("INTERACT", "WORK", "REPAIR", "EQUIP", "EAT")
    assert act_table.ASKS_ONLY == ("WORK", "REPAIR", "EQUIP", "EAT")
    assert busy._TAKEN_FROM == (TargetSort.NODE, TargetSort.GROUND_ITEM, TargetSort.CORPSE, TargetSort.CHEST)
    assert set(ACTS_NEEDING_NO_BAR) == {"EAT", "REST", REST_AWAKE, "SLEEP", "SELL", "WORK", "EQUIP", "BUY", "LESSON", "INTERACT", "REPAIR"}
    assert set(actions._SURVIVAL_ACTIONS) == {"EAT", "REST", REST_AWAKE, "SLEEP", "SELL", "WORK", "EQUIP", "BUY", "LESSON", "REPAIR"}
    assert [a for a in act_table.ACT_TABLE if danger_reports._releases(a)] == ["INTERACT", "WORK", "REPAIR", "EQUIP"]  # a meal is not dropped for a report


@pytest.mark.parametrize("action,ends", [("WORK", False), ("REPAIR", False), ("EQUIP", False), (REST_AWAKE, False), ("EAT", False), ("BUY", True)])
def test_a_request_for_a_record_outlives_its_success(action, ends):
    assert actions._survival_action_ends(action, True, "SUCCESS", ({}, _body())) is ends


@pytest.mark.parametrize("action", ["INTERACT", "WORK", "REPAIR", "EQUIP"])
def test_a_request_is_an_act_in_hand_and_needs_no_full_bar_to_be_scheduled(action):
    body = _body(task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": action, "target_id": PLACE}))

    work, _ = DeterministicScheduler().select_work(AuthoritativeState(tick=1, seed=1, entities={BODY: body}))

    assert tactical._holds_act_task(body)
    assert [item.owner_id for item in work] == [BODY]


def _asked(payload):
    node = ResourceNodeState(id=PLACE, kind="wood_node", position=(0.0, 1.0), yields_item="wood", remaining_charges=1, max_charges=1, required_ticks=10)
    smith = BuildingState(id=8, kind="blacksmith", position=(2, 3), functional=True, inventory=InventoryComponent(gold=0))
    chest = ChestState(id=7, position=(0.0, 1.0), items=[])
    body = _body(task=TaskComponent(work_kind="ENTITY_ACT", payload=payload))
    state = AuthoritativeState(tick=1, seed=1, entities={BODY: body}, resource_nodes={PLACE: node}, buildings={8: smith}, chests={7: chest})
    return body_actions.requested_action(state, body, None)


@pytest.mark.parametrize("payload,expected", [
    ({"action": "INTERACT", "target_id": PLACE}, ("take", TargetSort.NODE, PLACE)),
    ({"action": "INTERACT", "target_id": 7}, ("take", TargetSort.CHEST, 7)),
    ({"action": "INTERACT", "target_id": 8}, None),
    ({"action": "INTERACT"}, None),
    ({"action": "WORK", "target_id": 8}, ("work", TargetSort.BUILDING, 8)),
    ({"action": "WORK", "target_id": PLACE}, None),
    ({"action": "WORK"}, None),
    ({"action": "REPAIR", "target_id": 8}, ("mend", TargetSort.BUILDING, 8)),
    ({"action": "REPAIR"}, ("mend", TargetSort.SELF, BODY)),
    ({"action": "REPAIR", "target_id": "8"}, None),
    ({"action": "REPAIR", "target_id": 8, "outcome": "FAILURE"}, None),
    ({"action": "EAT", "target_id": 8}, ("consume", TargetSort.BUILDING, 8)),
    ({"action": "EAT", "target_id": "8"}, None),
])
def test_the_table_says_what_a_task_asks_for(payload, expected):
    wanted = None if expected is None else ActionRequest(expected[0], ActionTarget(expected[1], expected[2]))
    assert _asked(payload) == wanted


def test_a_request_to_put_something_on_names_the_item():
    assert _asked({"action": "EQUIP", "what": "iron_sword"}) == ActionRequest("wear", ActionTarget(TargetSort.SELF, BODY), "iron_sword")


def _at_work(action, sort, number):
    return _body(action=ActionRecord(action, ActionTarget(sort, number), since_tick=1, until_tick=50))


@pytest.mark.parametrize("action,sort", [(SHIFT_ACTION, TargetSort.BUILDING), ("harvest_heavy", TargetSort.NODE), ("repair", TargetSort.BUILDING)],
                         ids=["shift", "harvest", "repair"])
def test_a_running_act_of_a_body_without_a_project_keeps_its_head_start(action, sort):
    body = _at_work(action, sort, PLACE)
    state = AuthoritativeState(tick=2, seed=1, entities={BODY: body})
    reading = read_danger(body, state)

    winner = decide(body, state, reading, [carry_on_proposal(body, reading)]).choice.winner

    assert winner.proposal.action is None and winner.proposal.bid == decision_settings().floor
    assert winner.head_start == action_settings().head_start > 0


def test_going_on_with_a_putting_on_bids_the_floor_however_strong_the_project_is():
    step = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=(30.0, 30.0))
    project = ProjectState(id="p1", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, objectives=[step], active_objective_id=step.id, score=100.0)
    body = _at_work("put_on_armour", TargetSort.SELF, BODY)
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=step.id))
    state = AuthoritativeState(tick=2, seed=1, entities={BODY: body})
    reading = read_danger(body, state)

    winner = decide(body, state, reading, [carry_on_proposal(body, reading)]).choice.winner

    assert (winner.proposal.bid, winner.head_start) == (decision_settings().floor, action_settings().head_start)


def test_a_body_with_no_action_and_no_project_has_nothing_to_carry_on():
    body = _body()
    assert carry_on_proposal(body, read_danger(body, AuthoritativeState(tick=2, seed=1, entities={BODY: body}))) is None


@pytest.mark.parametrize("asks_for_it,held", [(True, [True, False]), (False, [False, True])], ids=["the_one_that_asks", "else_carry_on"])
def test_only_one_proposal_gets_the_head_start_of_a_running_act(asks_for_it, held):
    running = request_of(_at_work("harvest_heavy", TargetSort.NODE, PLACE).action)
    asked = running if asks_for_it else replace(running, what="bark")
    own = Proposal(HeldAction.EAT_HERE, None, 50.0, request=asked)
    carry = Proposal(None, None, 50.0)

    scored = choose([own, carry], None, decision_settings(), going_on=15.0, running=running).scored

    assert [s.head_start == 15.0 for s in scored] == held
    assert sorted(s.head_start for s in scored) == [0.0, 15.0]
