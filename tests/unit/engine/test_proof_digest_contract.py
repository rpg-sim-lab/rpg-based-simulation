"""The proof digest contract (TCK-20261004-PERF-M1-HASH-POLICY-CHECKPOINT-SLICE, PERF-D5).

Covers three things the PERF-D5 policy relies on:
  1. the flat hash is pinned under its scheme; v2 differs from v1 only by the two state keys that were removed
     (`TCK-20261004-WORK-DEBT-RETIRE-STEP2-CODE`), and the current scheme (v3) differs from v2 only by seven carried-state fields
     (`TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS`);
  2. the certification harness's digest (now taken through the scheduler) equals `get_hash`
     (until PERF-M1-T03b replaces the copy with a call);
  3. no cached canonical dict is stale: the only path by which a stale value can reach the flat hash.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Tuple

import pytest

from src.certification.harness import CertificationHarness
from src.config.profiles import HardwareClass, RuntimeProfile
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import AcquiredMethod, ItemInstance
from src.core.models.quests import QuestOpportunity
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, ClanState, FactionState, ScarState, WoundState
from src.core.strategic import MarriageState, MarriageStatus, SourceTrustEntry
from src.domains.information.providers import (
    InformationProviderArchetype,
    InformationProviderState,
)
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
from src.engine.checkpoint import PROOF_DIGEST_SCHEME, CanonicalStateHasher
from src.engine.kernel import Kernel
from src.perf.scenarios import SCENARIO_BUILDERS
from src.platform.rng import DeterministicRNG

# v1 (`flat-sha256-v1`) `get_hash` of the fixture below *as it was*, with `work_debt={"B": 2, "A": 1}` in the state, computed with
# `src/engine/checkpoint.py` as it was on origin/main (9793aee08). Kept only as history: v1 digests are never compared with v2 ones, and the
# engine no longer computes v1. `test_v2_is_v1_without_the_two_removed_keys` rebuilds the v1 form to prove it still ties to this value.
FIXTURE_DIGEST_V1_ON_MAIN = "13ed76f7fa7f7ba5fc324a20a1bb999295048507fb7630ec1f394fdd81b6fc5f"
# v2 (`flat-sha256-v2`) `get_hash` of the same fixture without the removed fields. It must never change without a new scheme version.
FIXTURE_DIGEST_V2 = "41b03d22dc75548914f32c96aab57ab6d520842b818245d46c491cdcf7a382b7"
# v3 (`flat-sha256-v3`) `get_hash` of `_carried_state()`: the v2 fixture plus non-empty values for the seven carried-state fields. It must never change without a new scheme version.
FIXTURE_DIGEST_V3 = "37679334c2e549023f515e742db36c97d6d028d9f3778b85f6661a59625a619a"
# v4 (`flat-sha256-v4`) `get_hash` of `_carried_state()`: v3 plus `CombatComponent.last_hit_damage` (None in the fixture). It must never change without a new scheme version.
FIXTURE_DIGEST_V4 = "b7dd6509b1f0069ad3ed53ed1c15de6f40cd832562e47e4816dff7a8a359f8d2"
# v5 (`flat-sha256-v5`) `get_hash` of `_carried_state()`: v4 plus `CombatComponent.last_hit_attackers` and `last_hit_damages` (both empty in the fixture). It must never change without a new scheme version.
# Its value moved once with the scheme as it is: attack and defence hold fractions (divergence 2.339), so the fixture's 10 is written 10.0. The older forms write them whole.
FIXTURE_DIGEST_V5 = "dfe420482673fcfaffc191383ab58ed1e2cf05b38129e71c787e10e5df78b68e"
# v6 (`flat-sha256-v6`) `get_hash` of `_carried_state()`: v5 without the dormant cognition and social fields. It must never change without a new scheme version.
FIXTURE_DIGEST_V6 = "dc9181eecd1a1435c033fdf2bc27d52c4023acbae43b127404f07e9a4f3ca0b5"
# v7 (`flat-sha256-v7`) `get_hash` of `_carried_state()`: v6 with the seven per-creature social keys replaced by `cards`. It must never change without a new scheme version.
FIXTURE_DIGEST_V7 = "6ad9a34a14624a4f99c40478c9b68312467a0ada6accec8c22bffeae980d2630"
# v8 (`flat-sha256-v8`) `get_hash` of `_carried_state()`: v7 without the interaction part and with the action record always present. It must never change without a new scheme version.
FIXTURE_DIGEST_V8 = "a1ee1b7ff4889b1c0ccfeba7b9f0203affdf0ca8271e2d63501cafe23346c9bb"
# v9 (`flat-sha256-v9`) `get_hash` of `_carried_state()`: v8 with the birth talent key `birth_gift` in place of `genetic_profile`. It must never change without a new scheme version.
FIXTURE_DIGEST_V9 = "6b01a5d47f14cacfbc830effaf8af141bd088a82b5c911dad044b421f3eac3a5"
# v10 (`flat-sha256-v10`) adds `nearest` and `no_gain` to `task.approach` and drops `stale_ticks` from a pursuit's payload; the fixture holds neither, so its value is v9's.
FIXTURE_DIGEST_V10 = FIXTURE_DIGEST_V9
# v11 (`flat-sha256-v11`) drops `seeking_project_id` from an open question; the fixture holds no open question, so its value is v10's.
FIXTURE_DIGEST_V11 = FIXTURE_DIGEST_V10
# v12 (`flat-sha256-v12`) `get_hash` of `_carried_state()`: v11 without `rest_pressure` in a body's needs. It must never change without a new scheme version.
FIXTURE_DIGEST_V12 = "4ec46c9278c9779a31491804aa212bc89be886c762f4f29f0c6645ffd4f3990a"
# v13 (`flat-sha256-v13`) changes the keys of a wound and a scar; the fixture holds neither, so its value is v12's.
FIXTURE_DIGEST_V13 = FIXTURE_DIGEST_V12
# v13 `get_hash` of `_wounded_state()`: `_carried_state()` with one wound and one scar on the hero. It must never change without a new scheme version.
FIXTURE_DIGEST_V13_WOUNDED = "c0b60f95b739c88bf952a6acac1543a6ed2cf94ee4660bf1486f6b4cebb6d9de"
# v14 (`flat-sha256-v14`) `get_hash` of `_carried_state()` and of `_wounded_state()`: v13 without `last_meal_tick` in a body's needs. Never change one without a new scheme version.
FIXTURE_DIGEST_V14 = "0602e3dc171e7dc49ff6151cbfad367a6390f7904acc97f630c89211587d721d"
FIXTURE_DIGEST_V14_WOUNDED = "4eec83c829b7cdfda9f09cf55e1418ab6a03745854862d10f47531b9b8aebadd"
# The seven per-creature social keys of v6 and the values they had for a body that knows nobody, put back by `_v6_form`.
V7_FOLDED: dict = {"trust_history": {}, "familiarity_history": {}, "grudge_history": {}, "combat_loss_counts": {}, "bonds": {}, "nemesis_ids": [], "rejection_count": {}}
# The default values the removed keys had in v5, put back by `_v5_form`: (path under an entity) -> the key and its value.
V6_REMOVED = (
    (("cognition", "subjective"), "time", {"deadlines": {}, "cooldowns": {}, "stale_facts": {}, "urgency": {}}),
    (("cognition", "memory"), "causal", {"entries_count": 0, "capacity": 30}),
    (("cognition", "memory", "spatial"), "visited_regions_count", 0),
    (("cognition", "subjective"), "risk", {"risks": {}}),
    (("cognition", "memory"), "experience", {"capacity": 50}),
    (("cognition", "memory"), "social", {"coop_records_count": 0}),
    (("cognition", "memory", "spatial"), "home_base", None),
    (("cognition", "motivation"), "ambition", {"strategic_value_targets": []}),
    (("cognition", "motivation"), "moral", {"altruism": 0.5}),
    (("cognition", "relationships"), "private_trust_count", 0),
    (("cognition", "relationships"), "betrayal_records_count", 0),
    (("cognition",), "role_model", {"admired_entity_id": None, "admired_since_tick": None, "last_reconsidered_tick": None, "imitation_fidelity": 0.5}),
    (("cognition", "subjective"), "perception", {"attention_focus": [], "perceived_entities": {}, "perceived_resources": {}, "perceived_services": {}, "perceived_threats": {},
                                                 "perceived_opportunities": {}, "ignored_signals_count": 0, "last_updated_tick": 0}),
    (("strategic",), "candidate_zones", {}),
    (("strategic",), "hypotheses", {}),
    (("social",), "debt_history", {}),
    (("social",), "fear_history", {}),
    (("social",), "salience_history", {}),
    (("social",), "place_attachment", {}),
    (("social",), "betrayal_records", []),
    (("cognition", "memory"), "habit", {"patterns": {}}),
)
V3_ADDED_KEYS = ("item_instances", "recent_world_events", "quest_registry", "factions", "clans", "information_providers")
WHOLE_BEFORE_FRACTIONS = ("atk", "def_stat", "base_atk", "base_def")
REMOVED_KEYS = ("periodic_due_ticks", "work_debt")
# The maximum age the pinned fixture bodies were hashed with (then the component default).
FIXTURE_MAX_AGE_TICKS = 20_160_000


def _fixed_state() -> AuthoritativeState:
    entities = {
        1: V2EntityBuilder(1).kind("hero").location(3.0, 4.0).combat(readiness=100.0).lifecycle(max_age_ticks=FIXTURE_MAX_AGE_TICKS).build(),
        2: V2EntityBuilder(2).kind("villager").location(7.0, 1.0).lifecycle(max_age_ticks=FIXTURE_MAX_AGE_TICKS).build(),
    }
    return AuthoritativeState(tick=3, seed=42, entities=entities, town_center=(0.0, 0.0))


def _carried_state() -> AuthoritativeState:
    """`_fixed_state()` plus a non-empty value for each of the seven carried-state fields (six state fields and `CombatComponent.last_hit_tick`)."""
    base = _fixed_state()
    hero = base.entities[1]
    entities = {**base.entities, 1: dataclasses.replace(hero, combat=dataclasses.replace(hero.combat, last_hit_tick=2))}
    return dataclasses.replace(
        base,
        entities=entities,
        item_instances={7: ItemInstance(7, "iron_sword", ["hero", "villager"], 1, AcquiredMethod.CRAFTED)},
        recent_world_events=[
            WorldEvent(WorldEventCategory.ENTITY_DEATH, 2, region_id="r1", subject="2", severity=2.0, payload={"b": 1.0, "a": 2.0}),
            WorldEvent(WorldEventCategory.RESOURCE_DEPLETED, 3, region_id="r2"),
        ],
        quest_registry={"q1": QuestOpportunity("q1", "resource_crisis", "iron low", ("fetch:iron_ore:3",), {"gold": 5, "xp": 2}, "f1", 30, "e1")},
        factions={"f1": FactionState("f1", territory=("r1",), resources={"iron": 3}, military_strength=2.5)},
        clans={"c1": ClanState("c1", name="Ash", member_entity_ids=(2, 1), founded_tick=1)},
        information_providers={2: InformationProviderState(2, InformationProviderArchetype.MERCHANT, 0.5, ("material_source",), 3, 1)},
    )


def _wounded_state() -> AuthoritativeState:
    """`_carried_state()` with a wound and a scar of literal numbers (not from the data, so a tuned row does not move the pin)."""
    base = _carried_state()
    hero = base.entities[1]
    wound = WoundState(id="w1", kind="cut", severity=0.3, tick_inflicted=2, atk_penalty=0.9, def_penalty=0.6, max_hp_penalty=3.0, healed_ticks=5)
    scar = ScarState(id="s_w0", wound_kind="deep_wound", tick_created=1, atk_penalty=0.54, def_penalty=0.36, max_hp_penalty=1.8)
    combat = dataclasses.replace(hero.combat, wounds=(wound,), scars=(scar,))
    return dataclasses.replace(base, entities={**base.entities, 1: dataclasses.replace(hero, combat=combat)})


def _profile() -> RuntimeProfile:
    return RuntimeProfile(
        name="proof_digest_test", hardware_class=HardwareClass.CLASS_B, max_ram_mb=512, max_cpu_percent=80.0,
        max_worker_count=0, max_queue_depth=500, max_replay_buffer_kb=4096,
        max_observability_budget_percent=10.0, max_tick_budget_ms=50.0,
    )


def _evolved_state(scenario: str, ticks: int = 8) -> AuthoritativeState:
    """A real state after some ticks of a non-combat scenario (the combat path has an open nondeterminism ticket)."""
    extra = {"node_count": 3} if scenario == "resource" else {}
    state = SCENARIO_BUILDERS[scenario](entity_count=6, seed=11, **extra)
    kernel = Kernel(_profile(), state, DeterministicRNG(11), flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True})
    try:
        for _ in range(ticks):
            kernel.tick_once()
        return kernel.state
    finally:
        kernel.shutdown()


# ---------------------------------------------------------------------------
# 1. Byte-identity of the flat hash
# ---------------------------------------------------------------------------

def test_flat_hash_of_carried_fixture_is_pinned_under_v14():
    assert PROOF_DIGEST_SCHEME == "flat-sha256-v14"
    assert CanonicalStateHasher.get_hash(_carried_state()) == FIXTURE_DIGEST_V14


def test_flat_hash_of_a_wounded_fixture_is_pinned_under_v14():
    assert CanonicalStateHasher.get_hash(_wounded_state()) == FIXTURE_DIGEST_V14_WOUNDED


def test_v13_is_v14_with_the_last_meal_tick():
    """Migration proof: put the key back at the zero it held here and both v13 digests are reproduced exactly, so nothing else moved."""
    assert _digest_of(_v13_form(_carried_state())) == FIXTURE_DIGEST_V13
    assert _digest_of(_v13_form(_wounded_state())) == FIXTURE_DIGEST_V13_WOUNDED


def test_v12_is_v11_without_the_rest_pressure():
    """Migration proof: put the key back at the zero it always held here and the v11 digest is reproduced exactly, so nothing else moved."""
    assert _digest_of(_v11_form(_carried_state())) == FIXTURE_DIGEST_V11
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V11


def test_v9_is_v8_with_the_birth_gift_under_its_old_key():
    """Migration proof: put the old key back and the v8 digest is reproduced exactly, so nothing else moved."""
    assert _digest_of(_v8_form(_carried_state())) == FIXTURE_DIGEST_V8
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V8


def test_v8_is_v7_without_the_interaction_part_and_with_the_action_record():
    """Migration proof: put the empty part back and drop the null record and the v7 digest is reproduced exactly, so nothing else moved."""
    assert _digest_of(_v7_form(_carried_state())) == FIXTURE_DIGEST_V7
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V7


def test_v7_is_v6_with_the_card_records_folded_into_cards():
    """Migration proof: put the seven keys back in place of `cards` and the v6 digest is reproduced exactly, so nothing else moved."""
    assert _digest_of(_v6_form(_carried_state())) == FIXTURE_DIGEST_V6
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V6


def test_v7_hashes_every_field_of_a_card():
    """The fixture's bodies know nobody, so the card's own shape is checked here: a field added to the card changes real digests and needs a new scheme."""
    state = _carried_state()
    hero = state.entities[1]
    social = dataclasses.replace(hero.social, cards={2: CreatureCard(subject_id=2, trust=0.5)})
    state = dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, social=social)})
    hashed = CanonicalStateHasher.to_canonical_data(state)["entities"]["1"]["social"]["cards"]["2"]
    assert set(hashed) == {"subject_id", "trust", "feeling", "familiarity", "grudge", "defeats", "refusals", "role", "family", "sworn_enemy", "renewed_tick"}


def test_v7_hashes_the_haste_of_a_walk():
    """Haste decides whether the next step is run, so two states that differ only in it are different. A plain walk leaves no key, so no older digest moves and the scheme stays v7."""
    state = _carried_state()
    hero = state.entities[1]
    hasty = dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, navigation=dataclasses.replace(hero.navigation, haste=120.0))})
    assert "haste" not in CanonicalStateHasher.to_canonical_data(state)["entities"]["1"]["navigation"]
    assert CanonicalStateHasher.to_canonical_data(hasty)["entities"]["1"]["navigation"]["haste"] == 120.0
    assert CanonicalStateHasher.get_hash(hasty) != CanonicalStateHasher.get_hash(state)


def test_v6_is_v5_without_the_removed_fields():
    """Migration proof: put the removed keys back with their default values and the v5 digest is reproduced exactly, so only the named keys moved."""
    assert _digest_of(_v5_form(_carried_state())) == FIXTURE_DIGEST_V5
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V5


def test_v6_hashes_a_marriage_and_a_trusted_source_without_their_removed_field():
    """The fixture has neither, so the two removed fields that could hold a real value are checked by the keys that are left."""
    state = _carried_state()
    hero = state.entities[1]
    strategic = dataclasses.replace(hero.strategic, marriages={"m1": MarriageState("m1", 1, 2, MarriageStatus.ACCEPTED)}, source_trust={2: SourceTrustEntry(2, 0.7, 3)})
    state = dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, strategic=strategic)})
    hashed = CanonicalStateHasher.to_canonical_data(state)["entities"]["1"]["strategic"]
    assert set(hashed["marriages"]["m1"]) == {"id", "proposer_entity_id", "target_entity_id", "status"}
    assert hashed["source_trust"]["2"] == {"entity_id": 2, "trust": 0.7, "interactions": 3}


def _v13_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v13 canonical data of a state whose bodies never ate: v14 data with `last_meal_tick` at 0."""
    data = json.loads(json.dumps(CanonicalStateHasher.to_canonical_data(state)))  # a copy: never edit the entities' cached dicts
    for entity in data["entities"].values():
        assert "last_meal_tick" not in entity["biological"]
        entity["biological"]["last_meal_tick"] = 0
    return data


def _v11_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v11 canonical data of a state whose bodies never rested: v13 data (v12's on this fixture) with `rest_pressure` at 0."""
    data = _v13_form(state)
    for entity in data["entities"].values():
        assert "rest_pressure" not in entity["biological"]
        entity["biological"]["rest_pressure"] = 0.0
    return data


def _v8_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v8 canonical data of a state with no gift and no pregnancy: v11 data (v9's on this fixture) with `genetic_profile` in the place of `birth_gift`."""
    data = _v11_form(state)
    for entity in data["entities"].values():
        lifecycle = entity["lifecycle"]
        assert lifecycle.pop("birth_gift") is None and "genetic_profile" not in lifecycle and "pregnancy" not in lifecycle
        lifecycle["genetic_profile"] = None
    return data


def _v7_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v7 canonical data of a state whose bodies are idle: v8 data with the empty interaction part and no action key."""
    data = _v8_form(state)
    for entity in data["entities"].values():
        assert entity.pop("action") is None and "interaction" not in entity
        entity["interaction"] = {"target_node_id": None, "progress": 0, "start_tick": 0, "kind": None}
    return data


def _v6_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v6 canonical data of a state whose bodies know nobody: v7 data with the seven keys in place of `cards`."""
    data = _v7_form(state)
    for entity in data["entities"].values():
        assert entity["social"].pop("cards") == {}
        assert not set(V7_FOLDED) & set(entity["social"])
        entity["social"].update(json.loads(json.dumps(V7_FOLDED)))
    return data


def _v5_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v5 canonical data of a state: v6 data plus every removed key at its default."""
    data = _v6_form(state)
    for entity in data["entities"].values():
        for path, key, value in V6_REMOVED:
            at = entity
            for step in path:
                at = at[step]
            assert key not in at, f"{key} is still hashed"
            at[key] = value
    return data


def test_v5_is_v4_plus_the_last_hit_attackers_and_their_shares():
    """Migration proof: drop `last_hit_attackers` and `last_hit_damages` and the v4 digest is reproduced exactly, so nothing else changed."""
    assert _digest_of(_v4_form(_carried_state())) == FIXTURE_DIGEST_V4
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V4


def test_v4_is_v3_plus_the_last_felt_blow():
    """Migration proof: drop `CombatComponent.last_hit_damage` and the v3 digest is reproduced exactly, so nothing else changed."""
    assert _digest_of(_v3_form(_carried_state())) == FIXTURE_DIGEST_V3
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V3


def _older_combat(combat: Dict[str, Any], dropped: Tuple[str, ...]) -> Dict[str, Any]:
    """The combat block as an older scheme wrote it: without `dropped`, and with attack and defence as the whole numbers they are in the fixture."""
    assert all(combat[k] == int(combat[k]) for k in WHOLE_BEFORE_FRACTIONS)
    return {k: int(v) if k in WHOLE_BEFORE_FRACTIONS else v for k, v in combat.items() if k not in dropped}


def _v2_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v2 canonical data of a state: v4 data minus the six added keys and the entities' `last_hit_tick` and `last_hit_damage`."""
    data = _v5_form(state)
    assert set(V3_ADDED_KEYS) <= set(data)
    for key in V3_ADDED_KEYS:
        del data[key]
    for entity in data["entities"].values():
        entity["combat"] = _older_combat(entity["combat"], ("last_hit_tick", "last_hit_damage", "last_hit_attackers", "last_hit_damages"))
    return data


def _v4_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v4 canonical data of a state: v5 data minus the entities' `last_hit_attackers` and `last_hit_damages`."""
    data = _v5_form(state)
    for entity in data["entities"].values():
        entity["combat"] = _older_combat(entity["combat"], ("last_hit_attackers", "last_hit_damages"))
    return data


def _v3_form(state: AuthoritativeState) -> Dict[str, Any]:
    """The v3 canonical data of a state: v4 data minus the entities' `last_hit_damage`."""
    data = _v5_form(state)
    for entity in data["entities"].values():
        entity["combat"] = _older_combat(entity["combat"], ("last_hit_damage", "last_hit_attackers", "last_hit_damages"))
    return data


def _digest_of(data: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def test_v3_is_v2_plus_the_seven_carried_state_fields():
    """Migration proof: take away the seven fields and the v2 digest is reproduced exactly, for the empty fixture and for the carried one
    (whose v2 form is the same state), so nothing else in the canonical JSON changed."""
    assert _digest_of(_v2_form(_fixed_state())) == FIXTURE_DIGEST_V2
    assert _digest_of(_v2_form(_carried_state())) == FIXTURE_DIGEST_V2
    assert CanonicalStateHasher.get_hash(_carried_state()) != FIXTURE_DIGEST_V2


def _vary(state: AuthoritativeState, field_name: str) -> AuthoritativeState:
    """The carried state with exactly one of the seven fields changed."""
    if field_name == "last_hit_damage":
        hero = state.entities[1]
        return dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, combat=dataclasses.replace(hero.combat, last_hit_damage=9))})
    if field_name in ("last_hit_attackers", "last_hit_damages"):
        hero = state.entities[1]
        value = (2, 3) if field_name == "last_hit_attackers" else (4, 5)
        return dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, combat=dataclasses.replace(hero.combat, **{field_name: value}))})
    if field_name == "last_hit_tick":
        hero = state.entities[1]
        return dataclasses.replace(state, entities={**state.entities, 1: dataclasses.replace(hero, combat=dataclasses.replace(hero.combat, last_hit_tick=3))})
    if field_name == "item_instances":
        return dataclasses.replace(state, item_instances={7: dataclasses.replace(state.item_instances[7], owner_history=["hero"])})
    if field_name == "recent_world_events":
        return dataclasses.replace(state, recent_world_events=list(reversed(state.recent_world_events)))
    if field_name == "quest_registry":
        return dataclasses.replace(state, quest_registry={"q1": dataclasses.replace(state.quest_registry["q1"], expiry_ticks=31)})
    if field_name == "factions":
        return dataclasses.replace(state, factions={"f1": dataclasses.replace(state.factions["f1"], military_strength=2.6)})
    if field_name == "clans":
        return dataclasses.replace(state, clans={"c1": dataclasses.replace(state.clans["c1"], clan_reputation=0.9)})
    if field_name == "information_providers":
        return dataclasses.replace(state, information_providers={2: dataclasses.replace(state.information_providers[2], knowledge_age=4)})
    raise AssertionError(field_name)


@pytest.mark.parametrize("field_name", [*V3_ADDED_KEYS, "last_hit_tick", "last_hit_damage", "last_hit_attackers", "last_hit_damages"])
def test_each_carried_state_field_alone_changes_the_v3_digest(field_name: str):
    """Positive control: the digest sees a divergence in that one field (the seven fields were invisible under v2)."""
    base = _carried_state()
    assert CanonicalStateHasher.get_hash(_vary(base, field_name)) != CanonicalStateHasher.get_hash(base)


def test_v2_is_v1_without_the_two_removed_keys():
    """Migration proof: put the two keys back (with the old fixture's debt) and the v1 digest on main is reproduced exactly, so nothing
    else in the canonical JSON changed. The v2 digest of the same state is a different value, as the scheme bump says."""
    data = _v2_form(_fixed_state())
    assert not set(REMOVED_KEYS) & set(data)
    v1_form = {**data, "periodic_due_ticks": {}, "work_debt": {"A": 1, "B": 2}}
    v1_digest = _digest_of(v1_form)
    assert v1_digest == FIXTURE_DIGEST_V1_ON_MAIN
    assert _digest_of(data) != v1_digest


def test_the_authoritative_state_has_no_removed_fields():
    assert not set(REMOVED_KEYS) & set(AuthoritativeState.__dataclass_fields__)



# ---------------------------------------------------------------------------
# 2. The harness's digest equals get_hash
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("scenario", ["movement", "resource"])
def test_certification_harness_digest_equals_get_hash(tmp_path: Path, scenario: str):
    """`CertificationHarness._write_full_evidence` takes its digest through the scheduler (PERF-M1-T03b)."""
    state = _evolved_state(scenario)
    harness = CertificationHarness.__new__(CertificationHarness)  # only `_output_dir` is read
    harness._output_dir = tmp_path
    written = harness._write_full_evidence(SimpleNamespace(final_state=state, run_id="run_x"))

    assert written is not None
    _, harness_digest = written
    assert harness_digest == CanonicalStateHasher.get_hash(state)


# ---------------------------------------------------------------------------
# 3. Audit of cached canonical dicts
# ---------------------------------------------------------------------------

def _cached_objects(root: Any) -> List[Any]:
    """Every object reachable from *root* that holds a populated `_canonical_cache`."""
    found: List[Any] = []
    seen: set = set()

    def walk(obj: Any) -> None:
        if obj is None or isinstance(obj, (str, bytes, int, float, bool)) or id(obj) in seen:
            return
        seen.add(id(obj))
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(k)
                walk(v)
        elif isinstance(obj, (list, tuple, set, frozenset)):
            for v in obj:
                walk(v)
        elif dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            if getattr(obj, "_canonical_cache", None) is not None:
                found.append(obj)
            for f in dataclasses.fields(obj):
                if f.name != "_canonical_cache":
                    walk(getattr(obj, f.name, None))

    walk(root)
    return found


def audit_cached_canonical_dicts(state: AuthoritativeState) -> List[str]:
    """Recompute every cached canonical dict from scratch and return a description of each mismatch.

    All caches are cleared first, so a stale cache of a child cannot hide inside its parent's recompute.
    The original caches are restored afterwards.
    """
    holders = _cached_objects(state)
    saved = [(h, h._canonical_cache) for h in holders]
    mismatches: List[str] = []
    try:
        for h, _ in saved:
            object.__setattr__(h, "_canonical_cache", None)
        for h, cached in saved:
            fresh = h.to_canonical_dict()
            if json.dumps(fresh, sort_keys=True, default=str) != json.dumps(cached, sort_keys=True, default=str):
                mismatches.append(f"{type(h).__name__}: cached canonical dict differs from a fresh recompute")
    finally:
        for h, cached in saved:
            object.__setattr__(h, "_canonical_cache", cached)
    return mismatches


@pytest.mark.parametrize("scenario", ["movement", "resource"])
def test_no_cached_canonical_dict_is_stale_after_a_real_run(scenario: str):
    state = _evolved_state(scenario)
    CanonicalStateHasher.get_hash(state)  # populate the caches the way a run does
    assert _cached_objects(state), "the audit found no cached canonical dicts; it would pass vacuously"
    assert audit_cached_canonical_dicts(state) == []


def test_audit_detects_a_cached_dict_mutated_in_place():
    """Guards the guard: this is the failure the audit exists to catch."""
    state = _evolved_state("movement")
    CanonicalStateHasher.get_hash(state)
    victim = _cached_objects(state)[0]
    victim._canonical_cache["__poisoned__"] = 1  # in-place mutation of the cached dict

    mismatches = audit_cached_canonical_dicts(state)
    assert any(type(victim).__name__ in m for m in mismatches)
