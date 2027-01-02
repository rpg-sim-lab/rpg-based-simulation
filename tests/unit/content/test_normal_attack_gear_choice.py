"""The gear choice counts what the normal attack with a weapon would do (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK, step 4)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.resolver import EntityArchetypeResolver
from src.core.items import ItemRegistry
from src.core.models.inventory import InventoryComponent, ItemStack
from src.core.state import AuthoritativeState, EntityState, EquipSlot
from src.core.updates import EntityUpdate, EquipmentUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.blow_numbers import weapon_terms
from src.engine.wear import wear_choice
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract


def _body(archetype_id: str, weapon: str | None = None, bag: tuple[str, ...] = ()) -> EntityState:
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(warmed_catalog()).resolve(archetype_id))
    body = ArchetypeEntityFactory().build_entity(1, contract, EntitySpawnContext(position=(5.0, 5.0)), 42)
    held = () if weapon is None else (weapon,)
    body = replace(body, inventory=InventoryComponent(items=[ItemStack(item_id=item_id, quantity=1) for item_id in (*held, *bag)]))
    if weapon is None:
        return body
    state = AuthoritativeState(tick=0, seed=42, entities={body.id: body})
    update = EntityUpdate(entity_id=body.id, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: weapon}))
    return ApplyPath.apply_partial(state, StateUpdate(entity_updates={body.id: update})).entities[body.id]


def _pick(body: EntityState) -> str | None:
    choice = wear_choice(body)
    return None if choice is None else choice[1]


def _attack(item_id: str) -> float:
    return ItemRegistry.get(item_id).properties["atk_bonus"]


def _special(monkeypatch: pytest.MonkeyPatch, archetype_id: str, weapon_types: list[str], strength: float) -> None:
    cat = warmed_catalog()
    row = cat.normal_attacks["sword_blow"].model_copy(update={"id": "test_edge", "special": True, "weapon_types": weapon_types, "strength": strength})
    monkeypatch.setitem(cat.normal_attacks, "test_edge", row)
    monkeypatch.setitem(cat.entity_archetypes, archetype_id, cat.entity_archetypes[archetype_id].model_copy(update={"special_attack": "test_edge"}))


@pytest.mark.parametrize("weapon", ["iron_sword", "ember_axe", "apprentice_staff", "basic_bow"])
@pytest.mark.parametrize("held", [None, "rusted_sword"])
def test_a_plain_weapon_is_worth_its_attack(weapon: str, held: str | None) -> None:
    assert weapon_terms(_body("village_worker", held), ItemRegistry.get(weapon)).worth == _attack(weapon)


def test_a_mage_whose_special_attack_is_the_bolt_keeps_its_staff(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = warmed_catalog().normal_attacks
    bolt = rows["arcane_bolt"].model_copy(update={"sort": "magical", "weapon_types": ["none", "staff"], "strength": 3.0})
    monkeypatch.setitem(rows, "arcane_bolt", bolt)
    assert _pick(_body("arcane_mage", "apprentice_staff", ("iron_sword",))) is None


def test_a_special_attack_for_the_sword_prefers_a_sword_to_a_better_axe_but_not_to_any(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _attack("ember_axe") > _attack("iron_sword")
    assert _pick(_body("village_worker", bag=("iron_sword", "ember_axe"))) == "ember_axe"
    _special(monkeypatch, "village_worker", ["sword"], 3.0)
    assert _pick(_body("village_worker", bag=("iron_sword", "ember_axe"))) == "iron_sword"
    _special(monkeypatch, "village_worker", ["sword"], 1.0)
    assert _pick(_body("village_worker", bag=("iron_sword", "ember_axe"))) == "ember_axe"


def test_a_special_attack_for_sword_and_axe_takes_the_better_of_the_two(monkeypatch: pytest.MonkeyPatch) -> None:
    _special(monkeypatch, "village_worker", ["sword", "axe"], 3.0)
    assert _pick(_body("village_worker", bag=("iron_sword", "ember_axe"))) == "ember_axe"
