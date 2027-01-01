"""The one function for a body's normal attack, and the reach and speed worked out from its row (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK, step 3)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.actions import swing_length
from src.content.blow_settings import normal_attack_of
from src.content.common_knowledge_seed import warmed_catalog
from src.content.resolver import EntityArchetypeResolver
from src.core.state import AuthoritativeState, EntityState, EquipSlot
from src.core.updates import EntityUpdate, EquipmentUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.engagement_hold import (
    MIN_RECOVERY_SCALE,
    attack_interval,
    longest_default_attack_interval,
)
from src.engine.swing import BLOW_ROW
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract


def _body(archetype_id: str) -> EntityState:
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(warmed_catalog()).resolve(archetype_id))
    return ArchetypeEntityFactory().build_entity(1, contract, EntitySpawnContext(position=(5.0, 5.0)), 42)


def _recomputed(body: EntityState, slots: dict | None = None) -> EntityState:
    state = AuthoritativeState(tick=0, seed=42, entities={body.id: body})
    update = EntityUpdate(entity_id=body.id, equipment=EquipmentUpdate(slot_updates=slots or {}))
    return ApplyPath.apply_partial(state, StateUpdate(entity_updates={body.id: update})).entities[body.id]


def _names(body: EntityState) -> dict[str, str]:
    return {kind: normal_attack_of(body, kind).id for kind in ("none", "sword", "axe", "staff")}


def _special_for_sword_and_axe(monkeypatch: pytest.MonkeyPatch, archetype_id: str) -> None:
    cat = warmed_catalog()
    row = cat.normal_attacks["sword_blow"].model_copy(update={"id": "test_edge", "special": True, "weapon_types": ["sword", "axe"]})
    monkeypatch.setitem(cat.normal_attacks, "test_edge", row)
    monkeypatch.setitem(cat.entity_archetypes, archetype_id, cat.entity_archetypes[archetype_id].model_copy(update={"special_attack": "test_edge"}))


def test_the_special_attack_is_used_only_with_a_weapon_type_its_row_lists() -> None:
    assert _names(_body("arcane_mage")) == {"none": "arcane_bolt", "sword": "sword_blow", "axe": "axe_blow", "staff": "staff_blow"}


def test_a_body_without_a_special_attack_has_the_basic_blows() -> None:
    assert _names(_body("village_worker")) == {"none": "fists", "sword": "sword_blow", "axe": "axe_blow", "staff": "staff_blow"}


def test_the_weapon_in_the_hand_is_asked_and_a_broken_one_counts_as_none() -> None:
    armed = _recomputed(_body("goblin_archer"), {EquipSlot.MAIN_HAND: "iron_sword"})
    assert normal_attack_of(armed).id == "sword_blow"
    broken = replace(armed, equipment=replace(armed.equipment, durability={EquipSlot.MAIN_HAND: 0.0}))
    assert normal_attack_of(broken).id == "ranged_archer"


def test_one_special_attack_serves_every_weapon_type_it_lists_and_the_reach_follows_the_row(monkeypatch: pytest.MonkeyPatch) -> None:
    body = _body("goblin_archer")
    assert (body.combat.range, body.combat.base_range) == (3, 3)
    _special_for_sword_and_axe(monkeypatch, "goblin_archer")
    assert _names(body) == {"none": "fists", "sword": "test_edge", "axe": "test_edge", "staff": "staff_blow"}
    changed = _recomputed(body)
    assert (changed.combat.range, changed.combat.base_range) == (1, 1)


def test_the_pace_of_the_row_slows_the_bar_the_swing_and_stays_inside_the_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    cat = warmed_catalog()
    plain = _body("village_worker")
    plain_longest = longest_default_attack_interval(cat)
    monkeypatch.setitem(cat.normal_attacks, "fists", cat.normal_attacks["fists"].model_copy(update={"pace": 2.0}))
    slow = _body("village_worker")
    assert slow.combat.readiness_speed == pytest.approx(plain.combat.readiness_speed / 2.0)
    assert _recomputed(slow).combat.readiness_speed == slow.combat.readiness_speed
    quick_swing, slow_swing = (swing_length(BLOW_ROW, attack_interval(b.combat.readiness_speed), None, cat) for b in (plain, slow))
    assert slow_swing > quick_swing
    longest = longest_default_attack_interval(cat)
    assert longest > plain_longest
    assert attack_interval(slow.combat.readiness_speed, MIN_RECOVERY_SCALE, cat) <= longest


def test_a_checkpoint_from_before_the_own_reach_field_gets_the_rows_reach() -> None:
    archer, worker = _body("goblin_archer"), _body("village_worker")
    for body in (archer, worker):
        object.__delattr__(body.combat, "base_range")
    for number, body in enumerate((archer, worker), start=1):
        fill_missing_fields(AuthoritativeState(tick=0, seed=number, entities={body.id: body}))
    assert (archer.combat.base_range, worker.combat.base_range) == (3, 1)
