"""TCK-20261005-SILENT-NO-OP-RETURNS-IN-ACTIONROUTER-HOLD-THE-TASK-AND-ANNOTATE-FALSE-SUCCESS:
an action the router dispatched but did nothing with (a swing the held intent does not permit, an
unrecognised action) must be REPORTED as a typed failure, so ActionRoutingPhase.route() clears the
task and the brain re-decides -- instead of a bare no-op that annotates `outcome: SUCCESS`, keeps the
task and has the scheduler re-dispatch the same do-nothing action every tick (measured: ~851 ticks).

The gate reads the held intent (the combat posture no longer withholds): a STRIKE on this target and
no held intent dispatch; a stale annotation `reason` does not outlive the tick it described while a
decision-time `reason` (no `outcome` beside it) is kept.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction, ReasonCode
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.domain.action_router import ActionRouter
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from tests.helpers.swing import one_tick_swings


@pytest.fixture(autouse=True)
def _short_swings():
    """These ask who may strike, not when the blow lands."""
    with one_tick_swings():
        yield


REJECTED_POSTURES = ["watch", "avoid", "panic_flee", "retreat"]
FORBIDDING = [(HeldAction.FLEE, 2), (HeldAction.KEEP_AWAY, 2), (HeldAction.EAT_HERE, 2), (HeldAction.STRIKE, 99)]


def _attacker(held: tuple | None = None, posture: str | None = None):
    """``held`` is (action, the body id it is about)."""
    props = {}
    if posture is not None:
        props = {"last_combat_posture": posture, "last_combat_posture_target": 2}
    built = (
        V2EntityBuilder(1)
        .kind("monster")
        .location(10.0, 10.0)
        .combat(hp=100, max_hp=100, alive=True, readiness=100.0, attack_range=10)
        .lifecycle(active=True)
        .identity(faction=Faction.HERO_GUILD, properties=props)
        .build()
    )
    if held is None:
        return built
    intent = HeldIntent(held[0], IntentSubject(SubjectKind.BODY, (held[1],)), 1)
    return replace(built, task=replace(built.task, held_intent=intent))


def _target():
    return (
        V2EntityBuilder(2)
        .kind("monster")
        .location(10.0, 11.0)
        .combat(hp=100, max_hp=100, alive=True)
        .lifecycle(active=True)
        .identity(faction=Faction.MONSTER_HORDE)
        .build()
    )


def _route(attacker, payload: dict):
    state = AuthoritativeState(tick=1, seed=42, entities={1: attacker, 2: _target()})
    update = StateUpdate(entity_updates={
        1: EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload))
    })
    return ActionRoutingPhase.route(state, update)


@pytest.mark.parametrize("held", FORBIDDING, ids=lambda held: f"{held[0].value}-{held[1]}")
def test_a_stale_attack_the_held_intent_does_not_permit_clears_the_task_and_is_reported(held):
    refined = _route(_attacker(held), {"action": "ATTACK", "target_id": 2})

    assert refined.entity_updates[1].task.payload_set == {}
    assert refined.rejections_delta.get(ReasonCode.ACTION_NOT_THE_HELD_INTENT.value) == 1
    [event] = [e for e in refined.rejection_events if e.actor_id == 1]
    assert event.reason == ReasonCode.ACTION_NOT_THE_HELD_INTENT
    assert event.action_kind == "ATTACK"
    assert event.target_id == 2


def test_a_forbidden_skill_clears_the_task_too():
    """The gate covers ATTACK and SKILL; the clear is keyed to the reported reason, not to ATTACK."""
    refined = _route(_attacker((HeldAction.FLEE, 2)), {"action": "SKILL", "target_id": 2, "skill_id": "any"})

    assert refined.entity_updates[1].task.payload_set == {}
    assert refined.rejections_delta.get(ReasonCode.ACTION_NOT_THE_HELD_INTENT.value) == 1


@pytest.mark.parametrize("held", [None, (HeldAction.STRIKE, 2)], ids=["no_held_intent", "strike_on_this_target"])
def test_a_permitted_attack_dispatches(held):
    refined = _route(_attacker(held), {"action": "ATTACK", "target_id": 2})

    payload = refined.entity_updates[1].task.payload_set
    assert payload.get("target_id") == 2
    assert payload.get("outcome") == "SUCCESS"
    assert ReasonCode.ACTION_NOT_THE_HELD_INTENT.value not in refined.rejections_delta


@pytest.mark.parametrize("posture", REJECTED_POSTURES)
def test_a_recorded_posture_no_longer_withholds(posture):
    refined = _route(_attacker(posture=posture), {"action": "ATTACK", "target_id": 2})

    assert refined.entity_updates[1].task.payload_set.get("outcome") == "SUCCESS"


def test_unsupported_action_clears_the_task_and_is_reported():
    refined = _route(_attacker(), {"action": "NOT_A_REAL_ACTION", "target_id": 2})

    assert refined.entity_updates[1].task.payload_set == {}
    assert refined.rejections_delta.get(ReasonCode.UNSUPPORTED_ACTION.value) == 1


def test_router_reports_the_withheld_attack_without_spending_readiness():
    result = ActionRouter.execute_action(_attacker((HeldAction.FLEE, 2)), {"action": "ATTACK", "target_id": 2}, 1)

    upd = result[1]
    assert upd.navigation.failure_reason == ReasonCode.ACTION_NOT_THE_HELD_INTENT
    assert upd.readiness_delta == 0.0


def test_stale_annotation_reason_does_not_survive_into_a_later_success():
    """The payload carries last tick's annotation (outcome + reason); this tick's attack is legal."""
    refined = _route(
        _attacker(),
        {"action": "ATTACK", "target_id": 2, "outcome": "FAILURE", "reason": "OUT_OF_RANGE"},
    )

    payload = refined.entity_updates[1].task.payload_set
    assert payload.get("outcome") == "SUCCESS"
    assert "reason" not in payload


def test_decision_time_reason_without_an_outcome_is_kept():
    refined = _route(_attacker(), {"action": "ATTACK", "target_id": 2, "reason": "DECISION_DRIVER"})

    payload = refined.entity_updates[1].task.payload_set
    assert payload.get("outcome") == "SUCCESS"
    assert payload.get("reason") == "DECISION_DRIVER"


def test_dead_target_still_clears_through_the_existing_branch():
    dead = (
        V2EntityBuilder(2)
        .kind("monster")
        .location(10.0, 11.0)
        .combat(hp=100, max_hp=100, alive=False)
        .lifecycle(active=False)
        .identity(faction=Faction.MONSTER_HORDE)
        .build()
    )
    state = AuthoritativeState(tick=1, seed=42, entities={1: _attacker(), 2: dead})
    update = StateUpdate(entity_updates={
        1: EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": 2}))
    })

    refined = ActionRoutingPhase.route(state, update)

    assert refined.entity_updates[1].task.payload_set == {}
    assert refined.rejections_delta.get(ReasonCode.TARGET_INCAPACITATED.value) == 1
