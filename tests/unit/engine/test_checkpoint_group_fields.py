"""TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS: restoring a checkpoint written before the group-contract binding.

A frozen slotted dataclass unpickles positionally and without running __init__/__post_init__, so an older checkpoint leaves the new slots absent
(AttributeError on first read). fill_missing_fields is the one post-unpickle step: it fills a field only when its value is a pure function of the
loaded state, otherwise it refuses with CheckpointFieldMissingError. The old shape is produced here by pickling with the new fields left out.
"""
from __future__ import annotations

import dataclasses
import json
import pickle
import struct

import pytest

from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401

pytestmark = pytest.mark.usefixtures("remove_restored_run_dirs")

from src.core.state import AuthoritativeState, BuildingState, GroupRecord, seeded_next_group_id
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import FIELD_RULES, CheckpointFieldMissingError, check_group_counter, fill_missing_fields
from src.engine.scenario_checkpoint import ScenarioCheckpointer
from src.systems.world_systems.groups import GroupSystem
from tests.unit.engine.checkpoint_helpers import old_shape_schema, write_checkpoint

NEW_GROUP_FIELDS = {"contract_holder_id", "dissolution_reason", "dissolution_contract_status"}


def _old_shape_dumps(state, monkeypatch, *, group_fields=True, counter=True):
    """Pickle `state` the way a build before the binding did: the new fields are not in the saved tuple."""
    def group_state(self):
        return [getattr(self, f.name) for f in dataclasses.fields(self) if f.name not in NEW_GROUP_FIELDS]

    def auth_state(self):
        return [getattr(self, f.name) for f in dataclasses.fields(self) if f.name not in ("next_group_id", "guilds")]  # a build before the counter also predates the guild record, appended after it

    if group_fields:
        monkeypatch.setattr(GroupRecord, "__getstate__", group_state, raising=False)
    if counter:
        monkeypatch.setattr(AuthoritativeState, "__getstate__", auth_state, raising=False)
    try:
        return pickle.dumps(state)
    finally:
        monkeypatch.undo()


_OLD_GROUP_SHAPE = {GroupRecord: NEW_GROUP_FIELDS, AuthoritativeState: {"next_group_id", "guilds"}}  # what a build before the binding and the counter recorded


def _state(groups):
    return AuthoritativeState(tick=7, seed=1, groups=groups, next_item_instance_id=77)


def _unbound(gid=10003):
    return GroupRecord(id=gid, leader_id=1, member_ids={1, 2}, anchor=(0.0, 0.0), last_updated_tick=4)


def _bound(gid=10004, **kw):
    return GroupRecord(id=gid, leader_id=1, member_ids={1, 2}, anchor=(0.0, 0.0), contract_id="r1", contract_holder_id=1, **kw)


def test_an_old_shape_checkpoint_leaves_the_new_slots_absent_and_keeps_every_other_field_aligned(monkeypatch):
    blob = _old_shape_dumps(_state({10003: _unbound()}), monkeypatch)
    old = pickle.loads(blob)
    g = old.groups[10003]
    assert not hasattr(g, "contract_holder_id") and not hasattr(old, "next_group_id")  # absent, not a neighbour's value
    assert old.next_item_instance_id == 77 and g.last_updated_tick == 4 and g.contract_id is None


def test_an_old_checkpoint_with_an_unbound_group_restores_with_holder_none_and_the_counter_seeded(monkeypatch):
    old = pickle.loads(_old_shape_dumps(_state({10003: _unbound(), 10009: _unbound(10009)}), monkeypatch))
    fill_missing_fields(old)
    g = old.groups[10003]
    assert (g.contract_holder_id, g.dissolution_reason, g.dissolution_contract_status) == (None, None, None)
    assert old.next_group_id == seeded_next_group_id(old.groups) == 10010
    assert g.to_canonical_dict() == _unbound().to_canonical_dict()


def test_an_old_checkpoint_with_a_bound_group_is_refused_naming_the_group(monkeypatch):
    old = pickle.loads(_old_shape_dumps(_state({10003: _unbound(), 10004: _bound()}), monkeypatch))
    with pytest.raises(CheckpointFieldMissingError, match=r"predates the group-contract binding: group 10004"):
        fill_missing_fields(old)


def test_a_retained_dissolved_record_with_a_contract_counts_as_bound(monkeypatch):
    old = pickle.loads(_old_shape_dumps(_state({10004: _bound(dissolution_tick=9)}), monkeypatch))
    with pytest.raises(CheckpointFieldMissingError, match="retained dissolved record"):
        fill_missing_fields(old)


def test_a_current_shape_round_trip_is_byte_equal_and_untouched_by_the_step():
    state = _state({10003: _unbound(), 10004: _bound()})
    blob = pickle.dumps(state)
    back = pickle.loads(blob)
    fill_missing_fields(back)
    assert pickle.dumps(back) == blob
    assert CanonicalStateHasher.to_canonical_data(back) == CanonicalStateHasher.to_canonical_data(state)
    assert back.groups[10004].contract_holder_id == 1


def test_with_only_the_counter_slot_missing_it_is_seeded_and_the_readers_work(monkeypatch):
    old = pickle.loads(_old_shape_dumps(_state({10003: _bound(), 10012: _unbound(10012)}), monkeypatch, group_fields=False))
    assert not hasattr(old, "next_group_id")
    fill_missing_fields(old)
    assert old.next_group_id == 10013
    GroupSystem.update_groups(old)  # groups.py reads state.next_group_id without error
    new = ApplyPath.apply_generation(old, GroupSystem.update_groups(old))  # apply.py reads it too
    assert new.next_group_id >= 10013


def test_every_rule_names_its_ruling_and_the_step_is_the_only_caller():
    # the group rows, the F3 (2.155) rows, retention's 2.156 row (cleared_since) and the M1 occupation row, the N10 suspended_since row (2.212), the blocker lifecycle rows failure_count, last_seen_tick and ended_tick (2.214, churn) and last_project_end_tick (2.214), and the PERC-02 last_moved_tick row (2.210, S8) and the F1 way-round rows wayround_count, wayround_best_distance, wayround_anchor and wayround_last_tick (2.213), and the F2 giveup_records row and the F2 v2.2a giveup_count row (rpg-designer 2026-11-21, D4), and the M1 pregnancy row, share the one table
    # + the K2 fix B row service_refusals (the typed service refusals on the navigation; TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER, rpg-planner ruling 2026-11-25: appended with its FieldRule)
    # + the fight XP row fight_record (CombatComponent.fight_record, None fill; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES, owner #1045 7373111350 (C))
    # + the S2b-i refusal row refused_tick (now KnownPlace.refusals, TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES; () fill, omitted from the canonical dict when empty; TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES, owner #1045 7580116693 Q2: "Yes, new field ... with a checkpoint row and tests")
    # + the S2a cell rule row swept_cells (SpatialMemory.swept_cells; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES, owner Q1 asked #1045 7506960320, answered 7509610684; pin follows the approved field, covered per the lead)
    # + the held-pursuit row approach (TaskComponent.approach, None fill, omitted from the canonical dict when None; TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, rpg-planner ruling 2026-12-15)
    # + the M1 item 4 S3 rows area_region_id (LeadState) and area_searches (SpatialMemory) (TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES; rpg-planner pin approval, #1045 7580614369)
    # + the town-defence step A row dangers (SpatialMemory.dangers, omitted from the canonical dict while empty; TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT)
    # + the M1 item 2 rows learned (KnowledgeModelComponent), species (FightOpponent) and moves (FightRecord) (TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER; plan v2, design-fit F4; rpg-planner pin approval 2026-12-22, #1045 7580614369)
    # + the scored-brain rows held_intent (TaskComponent.held_intent, None fill, omitted from the canonical dict when None) and hits_since_fleeing (FightOpponent, 0 fill, omitted at 0)
    # (TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER; rpg-planner pin approval by message, 2026-12-24).
    # + the own-land row home_fed_tick (NavigationComponent.home_fed_tick, None fill, omitted from the canonical dict while None; TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND; rpg-planner pin decision, #1045 7580614369)
    # + the own-reach row base_range (CombatComponent.base_range, fill 1, omitted from the canonical dict at 1; TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH; rpg-planner approval by message, 2026-12-26).
    # + the errand row errand_act (ObjectiveState.errand_act, None fill, omitted from the canonical dict while None; TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF; rpg-planner pin approval 2026-12-26)
    # + the errand row errand_search (ObjectiveState.errand_search, None fill, omitted from the canonical dict while None; TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN; rpg-planner pin approval 2026-12-26)
    # + the ask memory row ask_again_at (StrategicComponent, {} fill, omitted from the canonical dict while empty; TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH, design-fit FIT)
    # + the agreement's task row task (ContractState.task, None fill, omitted from the canonical dict while None; same ticket, accepted plan)
    # + the sign's holder row (PlaceSign.holder, None fill, omitted from the canonical dict while None; TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS; rpg-planner ruling 3)
    # + the helper's entry row agreed_tasks (StrategicComponent, {} fill) and the told place row place (ContractTask, None fill), each omitted from the canonical dict while
    # empty or None (TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED; rpg-planner approval, step 1 ruling 7)
    # + the told-place row told (KnownPlace.told, None fill; TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS)
    # + the running row haste (NavigationComponent.haste, 0.0 fill; TCK-20261228-RUNNING-COSTS-BREATH, rpg-planner pin approval 2026-12-30)
    # + the card row cards (SocialComponent, built from the older per-creature fields; TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS, plan step 9)
    # + the birth talent rows birth_gift (LifecycleComponent) and father_gift (PregnancyState), each in the place of a six-multiplier profile
    # (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND, plan v6).
    # + the chase count rows nearest and no_gain (ApproachMemory, filled from the remembered distance and 0; TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND).
    # + the wound rows healed_ticks (WoundState, 0) and max_hp_penalty (ScarState, 0.0) (TCK-20270102-WOUNDS-HEAL-IN-KINDS, plan step 3 and rpg-planner's design-fit ruling 5).
    # + the birth trait row traits (BirthGift, () fill; TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR, plan step 2).
    assert {r.field for r in FIELD_RULES} == {"traits", "healed_ticks","max_hp_penalty", "nearest","no_gain", "birth_gift","father_gift", "agreed_tasks", "cards", "haste", "place", "task","ask_again_at", "base_range", "dangers", "held_intent", "hits_since_fleeing", "learned", "species", "moves", "area_region_id", "area_searches", "approach", "guilds", "next_group_id", *NEW_GROUP_FIELDS, "lodged_in", "beds", "cleared_since", "occupation", "suspended_since", "failure_count", "last_seen_tick", "ended_tick", "last_project_end_tick", "last_moved_tick", "wayround_count", "wayround_best_distance", "wayround_anchor", "wayround_last_tick", "giveup_records", "target_purpose", "target_gated", "arrived_this_attempt", "navigation", "pregnancy", "service_refusals", "fight_record", "known_places", "swept_cells", "refusals", "home_fed_tick", "errand_act", "errand_search", "holder", "told", "action"}  # action: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
    assert all(r.ruling for r in FIELD_RULES)
    import pathlib
    src = pathlib.Path("src")
    users = [str(p) for p in src.rglob("*.py") if "fill_missing_fields(state)" in p.read_text() and p.name != "checkpoint_fields.py"]
    assert users == ["src/engine/scenario_checkpoint.py"]


def test_restore_refuses_a_bound_group_checkpoint_before_building_a_kernel(tmp_path, monkeypatch):
    from src.scenarios.schema import SimulationScenarioDefinition
    state = _state({10004: _bound()})
    blob = _old_shape_dumps(state, monkeypatch)
    path = write_checkpoint(tmp_path / "old.bin", blob, "s", old_shape_schema(state, _OLD_GROUP_SHAPE))
    spec = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    with pytest.raises(CheckpointFieldMissingError) as err:
        ScenarioCheckpointer.restore(path, spec)
    assert isinstance(err.value, ValueError)  # the restore route answers ValueError as a client error


def test_a_group_pickled_under_the_old_module_path_still_loads_through_the_re_export(monkeypatch):
    """GroupRecord lives in src.core.group_record; pickles name the module, so checkpoints written when it lived in src.core.state must still load."""
    import sys

    import src.core.state as state_module
    assert state_module.GroupRecord is GroupRecord
    monkeypatch.setattr(GroupRecord, "__module__", "src.core.state")
    blob = pickle.dumps(_bound())
    monkeypatch.undo()
    assert b"src.core.state" in blob and b"src.core.group_record" not in blob
    back = pickle.loads(blob)
    assert type(back) is GroupRecord and back.contract_holder_id == 1
    assert "src.core.group_record" in sys.modules


def test_restore_fills_an_old_shape_checkpoint_before_the_kernel_is_built_and_reads_it(tmp_path, monkeypatch):
    """The ordering the restore step relies on: on an old-shape checkpoint the new slots are ABSENT after unpickling, `fill_missing_fields` runs inside `restore`,
    and only then is the Kernel built. The Kernel is replaced by a recorder that captures the state it is given, so this proves the order without running a tick."""
    import src.engine.kernel as kernel_module
    from src.scenarios.schema import SimulationScenarioDefinition
    seen = {}

    class RecordingKernel:
        def __init__(self, profile, state, rng, *a, **k):
            seen["next_group_id"] = state.next_group_id
            seen["holder"] = state.groups[10003].contract_holder_id
            seen["reason"] = state.groups[10003].dissolution_reason

    state = _state({10003: _unbound(), 10009: _unbound(10009)})
    blob = _old_shape_dumps(state, monkeypatch)  # first: the helper undoes the monkeypatch it made
    monkeypatch.setattr(kernel_module, "Kernel", RecordingKernel)
    assert not hasattr(pickle.loads(blob), "next_group_id")  # absent as unpickled: nothing reads it before the fill
    path = write_checkpoint(tmp_path / "old.bin", blob, "s", old_shape_schema(state, _OLD_GROUP_SHAPE))
    spec = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    ScenarioCheckpointer.restore(path, spec)
    assert seen == {"next_group_id": 10010, "holder": None, "reason": None}


def test_after_restore_the_counter_is_an_int_and_never_none(monkeypatch):
    old = pickle.loads(_old_shape_dumps(_state({10003: _unbound()}), monkeypatch))
    fill_missing_fields(old)
    check_group_counter(old)
    assert type(old.next_group_id) is int and old.next_group_id == 10004
    assert type(_state({}).next_group_id) is int and _state({}).next_group_id == 10000  # a fresh state starts at 10000, nothing seeds it


def test_a_counter_not_above_every_stored_non_squad_id_raises_at_restore_and_one_above_it_passes():
    from src.engine.checkpoint_fields import GroupCounterBehindStoreError
    groups = {10003: _unbound(), 10009: _unbound(10009)}
    behind = _state(groups)
    object.__setattr__(behind, "next_group_id", 10009)  # equal to a stored id: the next formation would reuse it
    with pytest.raises(GroupCounterBehindStoreError, match="needs >= 10010"):
        check_group_counter(behind)
    ok = _state(groups)
    object.__setattr__(ok, "next_group_id", 10010)
    check_group_counter(ok)  # passes
    assert issubclass(GroupCounterBehindStoreError, ValueError)  # the restore route answers 400


def _write_checkpoint(tmp_path, blob, spec_id, schema):
    return write_checkpoint(tmp_path / "pre_f3.bin", blob, spec_id, schema)


def _pre_f3_blob(monkeypatch):
    """A pre-F3 checkpoint: (blob, schema). The state pickles with a building whose trailing `beds` slot is not in the saved tuple (the current group fields are present), and
    the schema lists BuildingState without `beds`."""
    from tests.unit.engine.lodging_kernel import INN_ID, REACH, hero, kernel
    k = kernel([hero(1, REACH[0], action=None)], beds=1)
    try:
        def building_state(self):
            return [getattr(self, f.name) for f in dataclasses.fields(self) if f.name != "beds"]
        from src.core.state import BuildingState
        monkeypatch.setattr(BuildingState, "__getstate__", building_state, raising=False)
        try:
            return pickle.dumps(k._state), old_shape_schema(k._state, {BuildingState: {"beds"}})
        finally:
            monkeypatch.undo()
    finally:
        k.shutdown()


def test_a_pre_f3_checkpoint_of_the_same_scenario_is_still_refused_for_the_missing_beds(tmp_path, monkeypatch):
    """F3's refusal survives the restore reorder: same scenario id, spec check passes, the fill then refuses the building without `beds`."""
    from src.scenarios.schema import SimulationScenarioDefinition
    blob, schema = _pre_f3_blob(monkeypatch)
    path = _write_checkpoint(tmp_path, blob, "s", schema)
    spec = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    with pytest.raises(CheckpointFieldMissingError, match=r"'beds'"):
        ScenarioCheckpointer.restore(path, spec)


def test_a_pre_f3_checkpoint_of_a_different_scenario_raises_the_spec_id_mismatch_not_the_field_error(tmp_path, monkeypatch):
    """The spec check runs before the fill: a checkpoint of another scenario is refused for that reason even when it also lacks fields."""
    from src.scenarios.schema import SimulationScenarioDefinition
    blob, schema = _pre_f3_blob(monkeypatch)
    path = _write_checkpoint(tmp_path, blob, "other_scenario", schema)
    spec = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    with pytest.raises(ValueError, match="spec_id") as err:
        ScenarioCheckpointer.restore(path, spec)
    assert not isinstance(err.value, CheckpointFieldMissingError)
