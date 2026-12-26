"""The helper's entry for an agreed task: its pure reads, its staged changes through the apply path, and its persistence."""
from __future__ import annotations

import dataclasses
import pickle
from dataclasses import replace
from typing import Any, List, Sequence

import pytest

from src.core.agreed_task import (
    agreed_target_id,
    current_agreed_task,
    is_agreed_task_objective,
    merged_agreed_tasks,
    take_on_task,
)
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    AgreedTask,
    ContractKind,
    ContractState,
    ContractStatus,
    ContractTask,
    ObjectiveKind,
    ObjectiveState,
    StrategicComponent,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.replay.fingerprint import StateFingerprinter

TASK = ContractTask(ObjectiveKind.REACH_LOCATION.value, "node_1", (8.0, 5.0))
PLACELESS = ContractTask(ObjectiveKind.REACH_LOCATION.value, "node_1")


def _entry(agreement_id: str, accepted_tick: int, until_tick: int = 100) -> AgreedTask:
    return AgreedTask(agreement_id, 2, TASK, accepted_tick, until_tick)


def _body(*entries: AgreedTask, contracts: Sequence[ContractState] = ()) -> EntityState:
    body = V2EntityBuilder(1).kind("HERO").location(5.0, 5.0).build()
    strategic = replace(body.strategic, agreed_tasks={e.agreement_id: e for e in entries},
                        contracts={c.id: c for c in contracts})
    return replace(body, strategic=strategic)


def _state(body: EntityState) -> AuthoritativeState:
    return AuthoritativeState(tick=7, seed=1, entities={body.id: body})


def _contract(task: ContractTask) -> ContractState:
    return ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=1, target_id=2, status=ContractStatus.ACTIVE,
                         task=task)


def _apply(state: AuthoritativeState, update: StrategicUpdate) -> AuthoritativeState:
    return ApplyPath.apply_generation(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=update)}))


def test_the_oldest_entry_is_current_and_the_id_breaks_a_tie() -> None:
    """Oldest by accepted tick, then by agreement id."""
    body = _body(_entry("a_late", 9), _entry("c_old", 3), _entry("b_old", 3))
    current = current_agreed_task(body, 10)
    assert current is not None and current.agreement_id == "b_old"


def test_an_entry_is_not_returned_from_its_until_tick() -> None:
    """A due entry is passed over for a younger live one."""
    body = _body(_entry("old_due", 1, until_tick=20), _entry("young", 5, until_tick=40))
    before, after = current_agreed_task(body, 19), current_agreed_task(body, 20)
    assert before is not None and before.agreement_id == "old_due"
    assert after is not None and after.agreement_id == "young"
    assert current_agreed_task(body, 40) is None


def test_merge_removes_before_it_adds_and_keeps_the_map_when_nothing_is_staged() -> None:
    """An id both removed and added stays with the added value."""
    current = {"a": _entry("a", 1), "b": _entry("b", 2)}
    assert merged_agreed_tasks(current, {}, ()) is current
    renewed = _entry("a", 8)
    assert merged_agreed_tasks(current, {"a": renewed}, ("a", "b")) == {"a": renewed}


def test_only_a_walk_to_a_place_with_the_agreed_target_is_an_agreed_task_objective() -> None:
    """The target id round trips; a named body or another target does not count."""
    step = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=agreed_target_id("c1"),
                          target_position=(8.0, 5.0))
    assert step.target == "agreed:c1"
    assert is_agreed_task_objective(step)
    assert not is_agreed_task_objective(replace(step, target_entity_id=2))
    assert not is_agreed_task_objective(replace(step, target="node_1"))
    assert not is_agreed_task_objective(replace(step, target=None))


def test_take_on_and_removal_reach_state_through_the_apply_path() -> None:
    """The staged entry is applied, then removed, by the authoritative apply."""
    taken = take_on_task("c1", 2, TASK, tick=7, until=107)
    assert not taken.is_noop()
    state = _apply(_state(_body()), StrategicUpdate().merge(taken))
    assert state.entities[1].strategic.agreed_tasks == {"c1": AgreedTask("c1", 2, TASK, 7, 107)}

    removed = StrategicUpdate(agreed_tasks_remove=("c1",))
    assert not removed.is_noop()
    assert _apply(state, removed).entities[1].strategic.agreed_tasks == {}


def test_merging_two_updates_keeps_both_adds_and_removes() -> None:
    """The update merge unions the adds and joins the removals."""
    first = take_on_task("c1", 2, TASK, tick=1, until=2)
    merged = first.merge(StrategicUpdate(agreed_tasks_remove=("c0",))).merge(take_on_task("c2", 3, TASK, tick=1, until=2))
    assert sorted(merged.agreed_tasks_add) == ["c1", "c2"]
    assert merged.agreed_tasks_remove == ("c0",)


def test_an_empty_map_and_a_task_without_a_place_leave_the_canonical_dict_and_the_fingerprint_as_before() -> None:
    """Neither new field shows while it holds nothing."""
    bare = _body(contracts=[_contract(PLACELESS)])
    strategic = bare.to_canonical_dict()["strategic"]
    assert "agreed_tasks" not in strategic
    assert strategic["contracts"]["c1"]["task"] == {"kind": PLACELESS.kind, "target": "node_1"}
    identity = StateFingerprinter._strategic_identity(bare)
    assert "agreed_tasks" not in identity
    assert f":{PLACELESS.kind}:node_1" in identity and f":{PLACELESS.kind}:node_1:" not in identity


def test_a_held_entry_and_a_told_place_change_the_canonical_hash_and_the_fingerprint() -> None:
    """Each new field is visible to both digests once it holds something."""
    base = _state(_body(contracts=[_contract(PLACELESS)]))
    placed = _state(_body(contracts=[_contract(TASK)]))
    held = _state(_body(_entry("c1", 3), contracts=[_contract(PLACELESS)]))
    for changed in (placed, held):
        assert CanonicalStateHasher.to_canonical_data(changed) != CanonicalStateHasher.to_canonical_data(base)
        assert StateFingerprinter.get_fingerprint(changed) != StateFingerprinter.get_fingerprint(base)


def test_an_entry_and_a_task_with_a_place_survive_save_and_load() -> None:
    """A pickled state comes back with both, and hashes the same."""
    state = _state(_body(_entry("c1", 3), contracts=[_contract(TASK)]))
    back = pickle.loads(pickle.dumps(state))
    fill_missing_fields(back)
    strategic = back.entities[1].strategic
    assert strategic.agreed_tasks == {"c1": _entry("c1", 3)}
    assert strategic.contracts["c1"].task == TASK
    assert CanonicalStateHasher.to_canonical_data(back) == CanonicalStateHasher.to_canonical_data(state)


def test_a_checkpoint_that_predates_both_fields_loads_with_no_entry_and_no_place(monkeypatch: pytest.MonkeyPatch) -> None:
    """The restore step fills an empty map and a None place."""
    state = _state(_body(contracts=[_contract(PLACELESS)]))
    for cls, new_field in ((StrategicComponent, "agreed_tasks"), (ContractTask, "place")):
        names = tuple(f.name for f in dataclasses.fields(cls) if f.name != new_field)

        def old_shape(self: Any, _names: Sequence[str] = names) -> List[Any]:
            return [getattr(self, name) for name in _names]

        monkeypatch.setattr(cls, "__getstate__", old_shape, raising=False)
    blob = pickle.dumps(state)
    monkeypatch.undo()
    back = pickle.loads(blob)
    strategic = back.entities[1].strategic
    assert not hasattr(strategic, "agreed_tasks") and not hasattr(strategic.contracts["c1"].task, "place")
    fill_missing_fields(back)
    assert strategic.agreed_tasks == {}
    assert strategic.contracts["c1"].task.place is None
