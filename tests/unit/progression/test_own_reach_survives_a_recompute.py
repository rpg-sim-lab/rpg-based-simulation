"""TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH: ``CombatComponent.base_range`` is the body's own reach, and the derived-stat recompute starts from it."""
from __future__ import annotations

import pickle
from dataclasses import fields

import pytest

from src.content.attribute_uses import attribute_uses
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.models.inventory import EquipSlot
from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate, EquipmentUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import fill_missing_fields
from src.entities.archetype_factory import ArchetypeEntityFactory, NewbornBirth
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from tests.unit.entities.test_archetype_entity_factory import _contract, _spawn

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

BODY = 1
OWN, SWORD, BOW = 3, "rusted_sword", "basic_bow"  # the sword states reach 1, the bow 3


def _body(reach: int, *, spawned: bool = True) -> EntityState:
    builder = V2EntityBuilder(BODY).kind("goblin").combat(hp=40, max_hp=40, atk=10, attack_range=reach)
    return (builder.spawn_combat_stats_are_final(attribute_uses()) if spawned else builder).build()


def _apply(body: EntityState, **parts: object) -> EntityState:
    state = AuthoritativeState(tick=1, seed=1, entities={BODY: body})
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, **parts)})
    return ApplyPath.apply_generation(state, update, 2, 2).entities[BODY]


def _level_up(body: EntityState) -> EntityState:
    return _apply(body, identity=IdentityUpdate(evolution_level_set=body.identity.evolution_level + 1))


def _wear(body: EntityState, item: str | None, durability: float = 100.0) -> EntityState:
    return _apply(body, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: item}, durability_set={EquipSlot.MAIN_HAND: durability}))


def test_a_spawned_body_records_its_own_reach() -> None:
    assert _body(OWN).combat.base_range == OWN
    assert _body(OWN, spawned=False).combat.base_range == 1  # no spawn opt-in: the generic baseline, like the other base terms


@pytest.mark.parametrize("path", ["live_spawn", "newborn"])
def test_a_body_built_outside_the_compiler_keeps_its_reach_after_a_recompute(path: str) -> None:
    factory, contract = ArchetypeEntityFactory(), _contract(attack_range=OWN)
    body = factory.build_entity(BODY, contract, _spawn())
    if path == "newborn":
        profile = GeneticsSystem.generate_profile_from_seed(1)
        body = factory.build_newborn(BODY, contract, NewbornBirth(body, body, (3.0, 4.0), 1, 42, profile, profile, "r1", EntityRole.CITIZEN))

    after = _level_up(body)

    assert after.identity.evolution_level > body.identity.evolution_level
    assert (body.combat.base_range, after.combat.range) == (OWN, OWN)


def test_a_level_change_keeps_the_own_reach() -> None:
    assert _level_up(_body(OWN)).combat.range == OWN


def test_a_worn_weapon_replaces_the_reach_only_while_worn() -> None:
    armed = _wear(_body(OWN), SWORD)
    assert (armed.combat.range, armed.combat.base_range) == (1, OWN)
    assert _wear(armed, None).combat.range == OWN
    assert _wear(_body(1), BOW).combat.range == 3


def test_a_broken_weapon_gives_the_own_reach_back() -> None:
    assert _wear(_body(OWN), SWORD, durability=0.0).combat.range == OWN
    assert _wear(_body(1), BOW, durability=0.0).combat.range == 1


def test_the_reach_is_hashed_only_when_it_is_not_one() -> None:
    assert "base_range" not in _body(1).combat.to_canonical_dict()
    assert _body(OWN).combat.to_canonical_dict()["base_range"] == OWN


def test_the_reach_survives_the_read_only_view_and_a_pickle() -> None:
    body = _body(OWN)
    assert body.to_readonly().combat.base_range == OWN
    state = AuthoritativeState(tick=1, seed=1, entities={BODY: body})
    assert pickle.loads(pickle.dumps(state)).entities[BODY].combat.base_range == OWN


def test_a_checkpoint_from_before_the_field_reads_reach_one(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.core.state import CombatComponent
    monkeypatch.setattr(CombatComponent, "__getstate__", lambda self: [getattr(self, f.name) for f in fields(self) if f.name != "base_range"], raising=False)
    blob = pickle.dumps(AuthoritativeState(tick=1, seed=1, entities={BODY: _body(OWN)}))
    monkeypatch.undo()
    old = pickle.loads(blob)
    fill_missing_fields(old)
    assert old.entities[BODY].combat.base_range == 1
