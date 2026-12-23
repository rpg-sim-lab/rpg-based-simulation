"""`IdentityUpdate.occupation_set`: the typed path that changes a body's occupation during a run (item 8 stage 8a)."""
from __future__ import annotations

import pickle

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.core.work import WorkClass
from src.core.worker_protocol import WorkerResult
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import check_schema, dump_with_schema
from src.engine.replay_sink import ReplaySink

BEFORE, AFTER = "citizen", "miner"


def _state() -> AuthoritativeState:
    return AuthoritativeState(tick=0, seed=1, entities={1: V2EntityBuilder(1).kind("human").identity(occupation=BEFORE).build()})


def _apply(identity: IdentityUpdate) -> AuthoritativeState:
    return ApplyPath.apply_generation(_state(), StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=identity)}))


def test_an_occupation_alone_is_not_a_noop():
    assert IdentityUpdate(occupation_set=None).is_noop() is True
    assert IdentityUpdate(occupation_set=AFTER).is_noop() is False


@pytest.mark.parametrize("later, expected", [
    (IdentityUpdate(occupation_set=AFTER), AFTER),
    (IdentityUpdate(role_set=4), BEFORE),
    (IdentityUpdate(), BEFORE),
], ids=["later_write_wins", "a_write_of_another_field_keeps_it", "a_noop_keeps_it"])
def test_merge_of_the_occupation(later, expected):
    assert IdentityUpdate(occupation_set=BEFORE).merge(later).occupation_set == expected


def test_the_entity_update_merge_carries_the_occupation():
    merged = EntityUpdate(entity_id=1, identity=IdentityUpdate(role_set=4)).merge(EntityUpdate(entity_id=1, identity=IdentityUpdate(occupation_set=AFTER)))
    assert (merged.identity.role_set, merged.identity.occupation_set) == (4, AFTER)


def test_the_apply_path_writes_the_occupation_and_only_it():
    before, after = _state().entities[1].identity, _apply(IdentityUpdate(occupation_set=AFTER)).entities[1].identity
    assert after.occupation == AFTER
    assert (after.role, after.faction, after.class_id) == (before.role, before.faction, before.class_id)


def test_another_identity_write_keeps_the_stored_occupation():
    assert _apply(IdentityUpdate(role_set=4)).entities[1].identity.occupation == BEFORE


def test_the_replay_form_names_the_occupation(tmp_path):
    form = ReplaySink(tmp_path)._clean_for_json(EntityUpdate(entity_id=1, identity=IdentityUpdate(occupation_set=AFTER)))
    assert form["identity"]["occupation_set"] == AFTER


def test_a_worker_result_round_trips_the_occupation():
    """A process pool sends a `WorkerResult` as a pickle, so that is the worker's wire form."""
    result = WorkerResult(source_packet_id="p", work_id="w", entity_id=1, work_class=WorkClass.CRITICAL,
                          update=EntityUpdate(entity_id=1, identity=IdentityUpdate(occupation_set=AFTER)))
    assert pickle.loads(pickle.dumps(result)).update.identity.occupation_set == AFTER


def test_a_checkpoint_round_trips_a_changed_occupation():
    state = _apply(IdentityUpdate(occupation_set=AFTER))
    payload, schema = dump_with_schema(state)
    check_schema(schema)
    restored = fill_missing_fields(pickle.loads(payload))
    assert restored.entities[1].identity.occupation == AFTER
    assert CanonicalStateHasher.get_hash(restored) == CanonicalStateHasher.get_hash(state)


def test_the_proof_digest_sees_a_changed_occupation():
    assert CanonicalStateHasher.get_hash(_apply(IdentityUpdate(occupation_set=AFTER))) != CanonicalStateHasher.get_hash(_apply(IdentityUpdate(occupation_set=BEFORE)))
