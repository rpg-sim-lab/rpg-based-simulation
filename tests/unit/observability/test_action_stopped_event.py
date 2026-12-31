"""``action_stopped`` (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): told when a running action is stopped, with action, reason and part done, and never at its normal end."""
from dataclasses import replace
from types import SimpleNamespace

from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    ActionUpdate,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.observability.extraction.resources import action_stopped_events


def _events(reason: ActionClearReason):
    one = V2EntityBuilder(1).kind("human").lifecycle(active=True).build()
    record = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, 101), since_tick=3, until_tick=12)
    prior = AuthoritativeState(tick=7, seed=1, entities={1: replace(one, action=record)})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, action=ActionUpdate(clear=True, clear_reason=reason))})
    return action_stopped_events(SimpleNamespace(prior_state=prior, update=update, tick=8))


def test_a_stop_is_told_with_its_action_reason_and_part_done():
    (event,) = _events(ActionClearReason.HIT)

    assert (event.event_type, event.entity_id) == ("action_stopped", 1)
    assert event.payload == {"action": "harvest_heavy", "reason": ActionClearReason.HIT.value, "ticks_done": 4, "ticks_total": 10}


def test_a_normal_end_is_not_told():
    assert _events(ActionClearReason.FINISHED) == []
