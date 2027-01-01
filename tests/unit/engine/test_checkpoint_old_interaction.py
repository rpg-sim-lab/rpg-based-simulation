"""A checkpoint of saved form 7 loads, and a save in the middle of an action goes on to the same end (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

The old file is written by this build in the old shape: a stand-in ``InteractionComponent`` class and the old field list of ``EntityState``."""
import dataclasses

import pytest

from src.core import state as state_models
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState, TaskComponent
from src.engine.action_apply import idle_unknown_actions
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import (
    check_schema,
    class_key,
    dump_with_schema,
    load_payload,
)
from tests.helpers import act_proposal_scenes as S

ENTITY = class_key(EntityState)
PART_FIELDS = [("target_node_id", object), ("progress", int), ("start_tick", int), ("kind", object)]
NODE_ID = 10000


def _state(payload) -> AuthoritativeState:
    body = V2EntityBuilder(1).kind("hero").location(1.0, 1.0).build()
    body = dataclasses.replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload=payload))
    return AuthoritativeState(tick=3, seed=7, entities={1: body})


def _old_dump(monkeypatch, state, target):
    """``state`` as a build wrote it whose bodies still had the interaction part, at work on ``target``."""
    fields = [f.name for f in dataclasses.fields(EntityState)]
    fields.insert(2, "interaction")
    with monkeypatch.context() as m:
        part = dataclasses.make_dataclass("InteractionComponent", PART_FIELDS, frozen=True, slots=True)
        part.__module__ = state_models.__name__
        m.setattr(state_models, "InteractionComponent", part, raising=False)
        held = part(target, 4 if target else 0, 1 if target else 0, None)
        m.setattr(EntityState, "__getstate__", lambda self: [held if n == "interaction" else getattr(self, n) for n in fields])
        payload, schema = dump_with_schema(state)
    schema = {k: list(v) for k, v in schema.items()}
    schema[ENTITY] = fields
    return payload, schema


def _load(payload, schema):
    check_schema(schema)
    return fill_missing_fields(load_payload(payload, schema))


@pytest.mark.parametrize("payload,target", [
    ({"action": "INTERACT", "target_id": NODE_ID}, NODE_ID),
    ({"action": "WORK", "target_id": 5, "shift_start": 1}, None),
], ids=["harvest", "shift"])
def test_a_save_in_the_middle_of_old_work_loads_idle(monkeypatch, payload, target):
    body = _load(*_old_dump(monkeypatch, _state(payload), target)).entities[1]

    assert body.task.payload == {} and body.action is None
    assert "interaction" not in body.to_canonical_dict()


@pytest.mark.parametrize("payload", [{"action": "INTERACT", "target_id": NODE_ID}, {"action": "SLEEP"}], ids=["a_request_not_yet_at_work", "another_task"])
def test_control_an_old_save_keeps_a_task_that_carried_no_old_work(monkeypatch, payload):
    loaded = _load(*_old_dump(monkeypatch, _state(payload), None))

    assert loaded.entities[1].task.payload == payload
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(_state(payload))


def _working_world():
    world = S.world()
    node = world.resource_nodes[NODE_ID]
    body = next(iter(S.staged(world, {}, (float(node.position[0]), float(node.position[1]))).entities.values()))
    body = S.with_task(body, {"action": "INTERACT", "target_id": NODE_ID})
    return dataclasses.replace(world, entities={body.id: body}, ground_items={}, corpses={}), body.id


def _run(state, ticks):
    for _ in range(ticks):
        state = S.tick(state, S.ROUTES[0])._state
    return state


def test_a_save_in_the_middle_of_an_action_gives_the_same_end():
    start, body = _working_world()
    middle = _run(start, 3)
    assert middle.entities[body].action is not None
    left = middle.entities[body].action.until_tick - middle.tick + 1

    loaded = _load(*dump_with_schema(middle))
    idle_unknown_actions(loaded)
    undisturbed, resumed = _run(middle, left), _run(loaded, left)

    assert undisturbed.entities[body].action is None and undisturbed.entities[body].inventory.items
    assert resumed.entities[body].inventory == undisturbed.entities[body].inventory
    assert CanonicalStateHasher.get_hash(resumed) == CanonicalStateHasher.get_hash(undisturbed)
