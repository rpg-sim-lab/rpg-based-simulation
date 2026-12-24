"""The held intent on the task: canonical form, update merge and apply, older saves and the API view. Nothing in src writes it yet."""
import ast
import dataclasses
import pickle
from pathlib import Path

import pytest

from src.api.presenters.state_presenter import StatePresenter
from src.core.approach_memory import canonical_task
from src.core.builder import V2EntityBuilder
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.core.update_models.body import TaskUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine import danger_reports
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields

FLEE_WOLVES = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (9, 7)), 40)
EAT = HeldIntent(HeldAction.EAT_HERE, IntentSubject(SubjectKind.ITEM, ("bread_2",)), 41)


def _state(held=None):
    body = V2EntityBuilder(1).kind("guard").location(1.0, 1.0).build()
    body = dataclasses.replace(body, task=dataclasses.replace(body.task, held_intent=held))
    return AuthoritativeState(tick=100, seed=42, entities={1: body}, regions={"town": RegionState(id="town", name="Town", bounds=(0, 0, 20, 20))})


def _apply(state, task):
    after = ApplyPath.apply_generation(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, task=task)}), 101, 101)
    return after.entities[1].task


def test_each_subject_kind_keeps_its_id_type_and_sorts_its_ids():
    assert FLEE_WOLVES.subject.ids == (7, 9)
    for kind in (SubjectKind.BODY, SubjectKind.PLACE, SubjectKind.CORPSE):
        assert IntentSubject(kind, (3,)).to_canonical_dict() == {"kind": kind.value, "ids": [3]}
        with pytest.raises(ValueError):
            IntentSubject(kind, ("3",))
    assert IntentSubject(SubjectKind.ITEM, ("a",)).ids == ("a",)
    with pytest.raises(ValueError):
        IntentSubject(SubjectKind.ITEM, (3,))


def test_a_task_with_none_hashes_as_before_the_field_existed():
    assert canonical_task(TaskComponent()) == {"work_kind": "ENTITY_ACT", "payload": {}}
    assert canonical_task(TaskComponent(held_intent=FLEE_WOLVES))["held_intent"] == {
        "action": "FLEE", "subject": {"kind": "BODY", "ids": [7, 9]}, "since_tick": 40}


@pytest.mark.parametrize("held", [None, FLEE_WOLVES, EAT])
def test_a_checkpoint_round_trip_keeps_it(held):
    state = _state(held)
    back = pickle.loads(pickle.dumps(state))
    fill_missing_fields(back)
    assert back.entities[1].task.held_intent == held
    assert CanonicalStateHasher.to_canonical_data(back) == CanonicalStateHasher.to_canonical_data(state)


def test_an_older_save_without_the_field_loads_with_none(monkeypatch):
    monkeypatch.setattr(TaskComponent, "__getstate__",
                        lambda self: [getattr(self, f.name) for f in dataclasses.fields(self) if f.name != "held_intent"], raising=False)
    blob = pickle.dumps(_state())
    monkeypatch.undo()
    old = pickle.loads(blob)
    fill_missing_fields(old)
    assert old.entities[1].task.held_intent is None
    assert any(r.field == "held_intent" and r.record == "TaskComponent" and r.ruling for r in FIELD_RULES)


def test_of_a_set_and_a_clear_the_later_wins_and_an_unrelated_update_changes_neither():
    set_, clear = TaskUpdate(held_intent_set=FLEE_WOLVES), TaskUpdate(held_intent_clear=True)
    assert set_.merge(clear) == clear
    assert clear.merge(set_) == set_
    assert set_.merge(TaskUpdate(work_kind_set="ENTITY_MOVE")).held_intent_set == FLEE_WOLVES
    assert clear.merge(TaskUpdate(payload_set={})).held_intent_clear
    assert not set_.is_noop() and not clear.is_noop()


def test_apply_sets_keeps_and_clears():
    assert _apply(_state(), TaskUpdate(held_intent_set=FLEE_WOLVES)).held_intent == FLEE_WOLVES
    assert _apply(_state(FLEE_WOLVES), TaskUpdate(payload_set={"action": "EAT"})).held_intent == FLEE_WOLVES
    assert _apply(_state(FLEE_WOLVES), TaskUpdate(held_intent_clear=True)).held_intent is None


def test_releasing_a_held_task_carries_the_held_intent_change_over(monkeypatch):
    monkeypatch.setattr(danger_reports, "is_report_objective", lambda project, objective: True)
    monkeypatch.setattr(danger_reports, "_held_task_ignores", lambda entity, objective: True)
    for task in (TaskUpdate(held_intent_set=FLEE_WOLVES), TaskUpdate(held_intent_clear=True)):
        out = danger_reports.release_held_task(None, None, None, EntityUpdate(entity_id=1, task=task))
        assert (out.task.held_intent_set, out.task.held_intent_clear) == (task.held_intent_set, task.held_intent_clear)


def test_the_presenter_shows_a_shaped_view_only_when_one_is_held():
    assert "held_intent" not in StatePresenter.present_entity(_state().entities[1])["strategic"]
    assert StatePresenter.present_entity(_state(FLEE_WOLVES).entities[1])["strategic"]["held_intent"] == {
        "action": "FLEE", "subject": {"kind": "BODY", "ids": [7, 9]}, "since_tick": 40}


def test_only_the_decision_sets_or_clears_the_held_intent():
    """The one writer is ``with_held_intent``, which nothing calls yet. Copying the field from another TaskUpdate is not a write."""
    names = {"held_intent_set", "held_intent_clear"}
    writers = []
    for path in Path("src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.keyword) and node.arg in names and not (isinstance(node.value, ast.Attribute) and node.value.attr == node.arg):
                writers.append(path.as_posix())
    assert set(writers) == {"src/engine/decision/decide.py"}
