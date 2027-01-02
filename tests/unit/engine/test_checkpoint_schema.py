"""The schema fingerprint of a scenario checkpoint (TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION, INFRA-215, divergence 2.160).

Every refusal is proved to happen BEFORE ``pickle.loads``: the loader is replaced by one that fails the test if called."""
import dataclasses
import io
import json
import pickle
import struct
from types import SimpleNamespace

import pytest

from src.core import cognition
from src.core.cognition import PlaceSign
from src.core.group_record import GroupRecord
from src.core.models.social import CreatureCard
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    NavigationComponent,
    SocialComponent,
    StaminaComponent,
)
from src.core.strategic import MarriageState, MarriageStatus, SourceTrustEntry
from src.engine import checkpoint_schema, scenario_checkpoint
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import FIELD_RULES, FieldRule
from src.engine.checkpoint_schema import (
    CheckpointHeaderError,
    CheckpointSchemaError,
    CheckpointSchemaMismatchError,
    CheckpointSchemaMissingError,
    check_schema,
    class_key,
    dump_with_schema,
    load_payload,
    read_header,
)
from src.engine.scenario_checkpoint import ScenarioCheckpointer
from src.scenarios.schema import SimulationScenarioDefinition
from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401
from tests.unit.engine.checkpoint_helpers import write_checkpoint
from tests.unit.engine.lodging_kernel import REACH, hero, kernel

pytestmark = pytest.mark.usefixtures("remove_restored_run_dirs")

SPEC = SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective")
NAV = class_key(NavigationComponent)


@pytest.fixture(scope="module")
def state():
    k = kernel([hero(1, REACH[0], action=None)], beds=1)
    try:
        group = GroupRecord(id=10003, leader_id=1, member_ids={1, 2}, anchor=(0.0, 0.0), contract_id="r1", contract_holder_id=1)
        yield dataclasses.replace(k._state, groups={10003: group})
    finally:
        k.shutdown()


@pytest.fixture
def no_loads(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the payload was unpickled")
    monkeypatch.setattr(scenario_checkpoint, "load_payload", boom)


def _checkpoint(tmp_path, state, edit=None, spec_id="s"):
    payload, schema = dump_with_schema(state)
    schema = {k: list(v) for k, v in schema.items()}
    if edit:
        edit(schema)
    return write_checkpoint(tmp_path / "c.bin", payload, spec_id, schema)


def _raw(tmp_path, header_bytes, declared=None, payload=b"x"):
    path = tmp_path / "raw.bin"
    path.write_bytes(struct.pack("<I", len(header_bytes) if declared is None else declared) + header_bytes + payload)
    return path


def test_headerless_checkpoint_is_refused_before_unpickling(tmp_path, state, no_loads):
    header = json.dumps({"tick": 7, "spec_id": "s", "rng_checkpoint": None}).encode()
    path = _raw(tmp_path, header, payload=pickle.dumps(state))
    with pytest.raises(CheckpointSchemaMissingError, match="no schema fingerprint") as err:
        ScenarioCheckpointer.restore(path, SPEC)
    assert isinstance(err.value, ValueError) and err.value.to_detail()["reason"] == "missing"


def test_spec_id_is_checked_before_the_fingerprint(tmp_path, state, no_loads):
    """A headerless checkpoint of another scenario gets the spec_id error (rpg-designer's order pin), and so does a mismatching fingerprint."""
    header = json.dumps({"tick": 7, "spec_id": "other", "rng_checkpoint": None}).encode()
    with pytest.raises(ValueError, match="spec_id") as err:
        ScenarioCheckpointer.restore(_raw(tmp_path, header), SPEC)
    assert not isinstance(err.value, CheckpointSchemaError)
    bad = _checkpoint(tmp_path, state, lambda s: s[NAV].reverse(), spec_id="other")
    with pytest.raises(ValueError, match="spec_id") as err:
        ScenarioCheckpointer.restore(bad, SPEC)
    assert not isinstance(err.value, CheckpointSchemaError)


def _insert(schema):  # the saved record lacks a middle field the current one has
    del schema[NAV][1]


def _reorder(schema):
    schema[NAV][0], schema[NAV][1] = schema[NAV][1], schema[NAV][0]


def _rename(schema):  # the current record has no field of the saved last name
    schema[NAV][-1] = "an_old_name"


def _removal(schema):  # the saved record has a field the current one no longer has
    schema[NAV].append("a_removed_field")


@pytest.mark.parametrize("edit, change", [(_insert, "inserted"), (_reorder, "reordered"), (_rename, "removed or renamed"), (_removal, "removed or renamed")], ids=["insert", "reorder", "rename", "removal"])
def test_an_insert_reorder_rename_or_removal_is_refused_before_unpickling(tmp_path, state, no_loads, edit, change):
    with pytest.raises(CheckpointSchemaMismatchError, match=change) as err:
        ScenarioCheckpointer.restore(_checkpoint(tmp_path, state, edit), SPEC)
    assert isinstance(err.value, ValueError)
    detail = err.value.to_detail()
    assert detail["reason"] == "mismatch" and [c["class"] for c in detail["classes"]] == [NAV]


def test_an_append_without_a_field_rule_is_refused_through_restore(tmp_path, state, no_loads):
    """The converse of FIELD_RULES: a missing trailing field no row fills is refused, never loaded with an unset slot."""
    covered = {(r.record, r.field) for r in FIELD_RULES}
    schema = dump_with_schema(state)[1]
    victim = next(k for k, v in schema.items() if (k.rsplit(".", 1)[1], v[-1]) not in covered)
    with pytest.raises(CheckpointSchemaMismatchError, match="appended without a fill rule"):
        ScenarioCheckpointer.restore(_checkpoint(tmp_path, state, lambda s: s[victim].pop()), SPEC)


def _record_classes(state):
    from src.core.strategic import BlockerState, ProjectState
    classes = {c.__qualname__: c for k in dump_with_schema(state)[1] if (c := checkpoint_schema._resolve(k))}
    classes["ProjectState"] = ProjectState  # appears in a payload only once an entity holds a project
    classes["BlockerState"] = BlockerState  # likewise, only once an entity holds a blocker (divergence 2.214)
    from src.core.cognition import KnownPlace
    classes["KnownPlace"] = KnownPlace  # likewise, only once an entity remembers a place (2026-12-10, rpg-planner decision, owner Q1(a) #1045 7580116693 S2b-i: the refusal row names this record)
    classes["PlaceSign"] = PlaceSign  # the sign of a remembered place (TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS, rpg-planner ruling 18: the holder row names this record)
    from src.core.strategic import LeadState
    classes["LeadState"] = LeadState  # likewise, only once an entity holds a lead (TCK-20261216, rpg-planner pin approval #1045 7580614369: the area_region_id row names this record)
    from src.core.fight import FightOpponent, FightRecord
    classes["FightRecord"], classes["FightOpponent"] = FightRecord, FightOpponent  # appears in a payload only once an entity has an open fight (TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER, rpg-planner pin approval 2026-12-22, #1045 7580614369)
    from src.core.strategic import ContractState, ContractTask
    classes["ContractState"] = ContractState  # appears in a payload only once an entity holds a contract (the task row, TCK-20261117)
    classes["ContractTask"] = ContractTask  # likewise, only once a contract names a task (the place row, TCK-20261225; rpg-planner approval, step 1 ruling 7)
    from src.core.pregnancy import PregnancyState
    classes["PregnancyState"] = PregnancyState  # likewise, only while a body is pregnant (the father_gift row)
    from src.core.approach_memory import ApproachMemory
    classes["ApproachMemory"] = ApproachMemory  # likewise, only while a move closes on a quarry (the nearest and no_gain rows, TCK-20261215)
    from src.core.state import ScarState, WoundState
    classes["WoundState"], classes["ScarState"] = WoundState, ScarState  # only while a body holds a wound or a scar (TCK-20270102-WOUNDS-HEAL-IN-KINDS)
    from src.core.birth_gift import BirthGift
    classes["BirthGift"] = BirthGift  # only while a body holds a gift (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR, plan step 2: the traits row names this record)
    return classes


# last_hit_attackers / last_hit_damages were declared BEFORE ``_canonical_cache`` by the group-hit batch (#933). Their FIELD_RULES rows were removed (rpg-designer, this ticket): every
# pre-#933 checkpoint lacks a fingerprint and is refused, and a fingerprinted one lacking the pair is an INSERT, refused here. The field order stays.
PRE_933_PAIR = ("last_hit_attackers", "last_hit_damages")


def test_a_pre_933_shaped_combat_header_is_refused_as_an_insert(tmp_path, state, no_loads):
    from src.core.state import CombatComponent
    names = [f.name for f in dataclasses.fields(CombatComponent)]
    assert all(names.index(n) < names.index("_canonical_cache") for n in PRE_933_PAIR), "the order changed: this test no longer describes the shape"
    combat = class_key(CombatComponent)
    with pytest.raises(CheckpointSchemaMismatchError, match="inserted: last_hit_attackers, last_hit_damages") as err:
        ScenarioCheckpointer.restore(_checkpoint(tmp_path, state, lambda sch: sch[combat].__delitem__(slice(names.index("last_hit_attackers"), names.index("_canonical_cache")))), SPEC)
    assert [c["class"] for c in err.value.classes] == [combat]


#: Rows that only rename a field where it stands: no saved shape ends just before it, so they are not appends.
_RENAMED_IN_PLACE = ("birth_gift",)
_APPENDS = [r for r in FIELD_RULES if r.field not in _RENAMED_IN_PLACE]


@pytest.mark.parametrize("rule", [r for r in FIELD_RULES if r.field in _RENAMED_IN_PLACE], ids=_RENAMED_IN_PLACE)
def test_a_rename_named_in_field_rules_passes_the_check(state, rule):
    cls = _record_classes(state)[rule.record]
    old = [rule.replaces if f.name == rule.field else f.name for f in dataclasses.fields(cls)]
    check_schema({class_key(cls): old}, FIELD_RULES)
    with pytest.raises(CheckpointSchemaMismatchError, match="removed or renamed"):
        check_schema({class_key(cls): old}, [])


@pytest.mark.parametrize("rule", _APPENDS, ids=[r.name for r in _APPENDS])
def test_an_append_named_in_field_rules_passes_the_check(state, rule):
    """The fill itself is proved through restore() in test_checkpoint_group_fields.py (the old-shape checkpoints with a fingerprint header)."""
    cls = _record_classes(state)[rule.record]
    names = [f.name for f in dataclasses.fields(cls)]
    check_schema({class_key(cls): names[: names.index(rule.field)]}, FIELD_RULES)
    with pytest.raises(CheckpointSchemaMismatchError, match="appended without a fill rule"):
        check_schema({class_key(cls): names[: names.index(rule.field)]}, [])


def test_a_saved_class_that_is_gone_is_refused_and_a_non_src_module_is_never_imported(monkeypatch):
    imported = []
    real = checkpoint_schema.importlib.import_module
    monkeypatch.setattr(checkpoint_schema.importlib, "import_module", lambda name, *a: imported.append(name) or real(name, *a))
    with pytest.raises(CheckpointSchemaMismatchError, match="class removed or renamed") as err:
        check_schema({"src.core.state.NoSuchRecord": ["a"], "os.path.Evil": ["a"], "evil_module.Thing": ["a"]})
    assert len(err.value.classes) == 3
    assert all(name == "src" or name.startswith("src.") for name in imported)


@pytest.mark.parametrize("make", [
    lambda t: _short(t),
    lambda t: _raw(t, b'{"tick": 1', declared=500),
    lambda t: _raw(t, b"\xff\xfe\x00"),
    lambda t: _raw(t, b"{not json"),
    lambda t: _raw(t, b"[1, 2]"),
    lambda t: _raw(t, b'{"spec_id": "s"}'),
    lambda t: _raw(t, b'{"tick": 1}'),
    lambda t: _raw(t, b'{"tick": 1, "spec_id": "s", "schema": {"a.B": "x"}}'),
], ids=["shorter-than-prefix", "length-past-end", "bad-utf8", "bad-json", "not-an-object", "no-tick", "no-spec_id", "schema-malformed"])
def test_an_unreadable_header_is_a_typed_refusal_before_unpickling(tmp_path, no_loads, make):
    with pytest.raises(CheckpointHeaderError) as err:
        ScenarioCheckpointer.restore(make(tmp_path), SPEC)
    assert isinstance(err.value, ValueError) and err.value.to_detail()["reason"] == "header"


def _short(tmp_path):
    path = tmp_path / "short.bin"
    path.write_bytes(b"\x01\x00")
    return path


def test_a_current_checkpoint_round_trips_byte_equal(tmp_path, state):
    svc = SimpleNamespace(_kernel=SimpleNamespace(state=state), tick=3, _spec=SimpleNamespace(id="s"))
    path = tmp_path / "c.bin"
    ScenarioCheckpointer.save(svc, path)
    with path.open("rb") as f:
        header = read_header(f)
        payload = f.read()
    assert payload == pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL)  # the recording pickler changes no byte
    check_schema(header["schema"])
    again_payload, again_schema = dump_with_schema(pickle.loads(payload))
    assert again_payload == payload and again_schema == header["schema"]


def test_the_classes_met_on_load_are_exactly_the_header_classes(state):
    payload, schema = dump_with_schema(state)
    met = set()

    class Spy(pickle.Unpickler):
        def find_class(self, module, name):
            cls = super().find_class(module, name)
            if isinstance(cls, type) and dataclasses.is_dataclass(cls):
                met.add(class_key(cls))
            return cls

    Spy(io.BytesIO(payload)).load()
    assert met == set(schema) and class_key(GroupRecord) in met and class_key(BuildingState) in met


def _src_record(monkeypatch, name, slots=True):
    """A one-field record that exists under ``src`` only until the patch is undone: a stand-in for a class that a later build removes."""
    cls = dataclasses.make_dataclass(name, [("a", int)], frozen=True, slots=slots)
    cls.__module__ = cognition.__name__
    monkeypatch.setattr(cognition, name, cls, raising=False)
    return cls


def _old_navigation_dump(state, monkeypatch, extra):
    """``state`` as a build wrote it whose NavigationComponent had one more field, ``gone``, in second place and holding ``extra``."""
    def old_state(self):
        values = [getattr(self, f.name) for f in dataclasses.fields(self)]
        return values[:1] + [extra] + values[1:]
    with monkeypatch.context() as m:
        m.setattr(NavigationComponent, "__getstate__", old_state)
        payload, schema = dump_with_schema(state)
    schema[NAV].insert(1, "gone")
    return payload, schema


def _declare_removed(monkeypatch, classes=()):
    monkeypatch.setitem(checkpoint_schema.REMOVED_FIELDS, NAV, ("gone",))
    monkeypatch.setattr(checkpoint_schema, "REMOVED_CLASSES", frozenset(classes))


def _assert_navigation_kept(loaded, state):
    for eid, body in state.entities.items():
        nav = loaded.entities[eid].navigation
        assert type(nav) is NavigationComponent
        assert [getattr(nav, f.name) for f in dataclasses.fields(nav) if f.compare] == [getattr(body.navigation, f.name) for f in dataclasses.fields(nav) if f.compare]


def test_a_declared_removed_field_loads_and_the_others_keep_their_values(state, monkeypatch):
    payload, schema = _old_navigation_dump(state, monkeypatch, "an old value")
    _declare_removed(monkeypatch)
    check_schema(schema)
    loaded = load_payload(payload, schema)
    _assert_navigation_kept(loaded, state)
    assert dump_with_schema(loaded)[1][NAV] == [f.name for f in dataclasses.fields(NavigationComponent)]  # saving again writes the current shape


def test_a_declared_removed_class_loads_and_its_field_is_dropped(state, monkeypatch):
    with monkeypatch.context() as m:
        gone = _src_record(m, "GoneRecord")
        payload, schema = _old_navigation_dump(state, monkeypatch, gone(3))
    _declare_removed(monkeypatch, classes=[class_key(gone)])
    assert not hasattr(cognition, "GoneRecord") and class_key(gone) in schema
    check_schema(schema)
    loaded = load_payload(payload, schema)
    _assert_navigation_kept(loaded, state)
    assert class_key(gone) not in dump_with_schema(loaded)[1]


def test_an_undeclared_removal_is_still_refused_before_unpickling(tmp_path, state, no_loads, monkeypatch):
    _declare_removed(monkeypatch)
    edit = lambda s: s[NAV].extend(["gone", "also_gone"])  # noqa: E731
    with pytest.raises(CheckpointSchemaMismatchError) as err:
        ScenarioCheckpointer.restore(_checkpoint(tmp_path, state, edit), SPEC)
    assert [c["change"] for c in err.value.classes] == ["fields removed or renamed: also_gone"]
    with pytest.raises(CheckpointSchemaMismatchError, match="class removed or renamed"):
        check_schema({f"{cognition.__name__}.GoneRecord": ["a"]})


def test_a_loaded_body_is_hashed_from_its_fields_not_from_its_saved_dict(state):
    fresh = CanonicalStateHasher.get_hash(state)
    old = pickle.loads(pickle.dumps(state))
    assert CanonicalStateHasher.get_hash(old) == fresh
    old.entities[1]._canonical_cache["a_key_that_is_gone"] = 1
    assert CanonicalStateHasher.get_hash(old) != fresh  # the saved dict is what the hash reads while it is there
    payload, schema = dump_with_schema(old)
    assert CanonicalStateHasher.get_hash(load_payload(payload, schema)) == fresh


def test_a_class_with_a_declared_rename_and_a_removed_field_loads(state, monkeypatch):
    first = dataclasses.fields(NavigationComponent)[0].name
    payload, schema = _old_navigation_dump(state, monkeypatch, "an old value")
    schema[NAV][0] = "an_old_name"
    _declare_removed(monkeypatch)
    rule = FieldRule(name="test_rename", records=lambda s: [], field=first, record=NavigationComponent.__qualname__, replaces="an_old_name")
    monkeypatch.setattr(checkpoint_schema, "FIELD_RULES", [*FIELD_RULES, rule])
    check_schema(schema)
    _assert_navigation_kept(load_payload(payload, schema), state)


def test_a_removed_field_on_a_record_not_saved_as_a_list_is_refused(state, monkeypatch):
    loose = _src_record(monkeypatch, "LooseRecord", slots=False)
    payload, schema = dump_with_schema(SimpleNamespace(held=loose(1)))
    monkeypatch.setitem(checkpoint_schema.REMOVED_FIELDS, class_key(loose), ("gone",))
    with pytest.raises(CheckpointSchemaError, match="not a field list"):
        load_payload(payload, {class_key(loose): ["a", "gone"]})
    short, schema = dump_with_schema(state)  # a slotted record whose list is shorter than its fingerprint
    monkeypatch.setitem(checkpoint_schema.REMOVED_FIELDS, NAV, ("gone",))
    with pytest.raises(ValueError, match="zip"):
        load_payload(short, {**schema, NAV: [*schema[NAV], "gone"]})


def _save_in_old_shape(monkeypatch, cls, names, removed):
    """Make ``cls`` save the field list it had before the cut: the removed names hold ``removed``, the others the instance's values."""
    def old_state(self):
        return [removed[n] if n in removed else getattr(self, n) for n in names]
    monkeypatch.setattr(cls, "__getstate__", old_state)


# The field lists these records had before the cut, in their saved order.
_BEFORE_THE_CUT = (
    (MarriageState, ["id", "proposer_entity_id", "target_entity_id", "status", "married_tick"], {"married_tick": 12}),
    (SourceTrustEntry, ["entity_id", "trust", "interactions", "last_outcome"], {"last_outcome": "SUCCESS"}),
    (SocialComponent, ["trust_history", "familiarity_history", "debt_history", "fear_history", "grudge_history", "combat_loss_counts", "salience_history", "bonds", "nemesis_ids",
                       "place_attachment", "regional_reputation", "betrayal_count", "betrayal_records", "public_reputation", "heroism_score", "notoriety_score", "last_offer_tick", "rejection_count"],
     {"debt_history": {2: 0.5}, "fear_history": {2: 0.25}, "salience_history": {2: 1.0}, "place_attachment": {"r": 0.001}, "betrayal_records": [],
      "trust_history": {9: 0.5}, "familiarity_history": {}, "grudge_history": {}, "combat_loss_counts": {}, "bonds": {}, "nemesis_ids": set(), "rejection_count": {}}),
    (cognition.SpatialMemory, ["visited_regions", "safe_routes", "dangerous_routes", "known_resource_sites", "failed_search_locations", "home_base", "known_places", "swept_cells", "area_searches"],
     {"visited_regions": {}, "safe_routes": {}, "dangerous_routes": {}, "known_resource_sites": {}, "failed_search_locations": {}, "home_base": "town"}),
    (StaminaComponent, ["current", "max_stamina", "regen_rate", "rest_regen_rate", "exhaustion_threshold", "exhaustion_penalty", "_canonical_cache"],
     {"exhaustion_threshold": 10.0, "exhaustion_penalty": 0.7}),
)


def test_a_checkpoint_with_a_marriage_and_a_trusted_source_from_before_the_cut_loads(state, monkeypatch):
    eid, body = next(iter(state.entities.items()))
    marriage = MarriageState(id="m1", proposer_entity_id=eid, target_entity_id=9, status=next(iter(MarriageStatus)))
    source = SourceTrustEntry(entity_id=9, trust=0.75, interactions=3)
    memory = body.cognition.memory
    body = dataclasses.replace(
        body,
        strategic=dataclasses.replace(body.strategic, marriages={"m1": marriage}, source_trust={9: source}),
        social=dataclasses.replace(body.social, cards={9: CreatureCard(subject_id=9, trust=0.5)}, betrayal_count=2, last_offer_tick=4),
        cognition=dataclasses.replace(body.cognition, memory=dataclasses.replace(memory, spatial=dataclasses.replace(memory.spatial, swept_cells={(1, 2): 3}))),
    )
    married = dataclasses.replace(state, entities={**state.entities, eid: body})
    with monkeypatch.context() as m:
        for cls, names, removed in _BEFORE_THE_CUT:
            _save_in_old_shape(m, cls, names, removed)
        payload, schema = dump_with_schema(married)
    for cls, names, _ in _BEFORE_THE_CUT:
        schema[class_key(cls)] = list(names)

    check_schema(schema)
    loaded = load_payload(payload, schema)

    after = loaded.entities[eid]
    assert (after.strategic.marriages["m1"], after.strategic.source_trust[9]) == (marriage, source)
    assert (after.social.cards, after.social.betrayal_count, after.social.last_offer_tick) == ({9: CreatureCard(subject_id=9, trust=0.5)}, 2, 4)
    assert after.cognition.memory.spatial.swept_cells == {(1, 2): 3}
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(married)


def test_every_declared_removal_is_really_gone():
    for key, names in checkpoint_schema.REMOVED_FIELDS.items():
        cls = checkpoint_schema._resolve(key)
        assert cls is not None, key
        assert not set(names) & {f.name for f in dataclasses.fields(cls)}, key
    for key in checkpoint_schema.REMOVED_CLASSES:
        assert checkpoint_schema._resolve(key) is None, key


def test_every_field_rule_names_a_record_and_a_real_field_of_it(state):
    classes = _record_classes(state)
    for rule in FIELD_RULES:
        assert rule.record, f"{rule.name}: record unset, so its appended field would be refused"
        assert rule.field in [f.name for f in dataclasses.fields(classes[rule.record])], rule.name
