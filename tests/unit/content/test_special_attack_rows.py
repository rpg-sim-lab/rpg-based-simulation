"""The special attacks of the magic users and the slash, as the shipped content gives them (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC)."""
from __future__ import annotations

import shutil
from dataclasses import fields, replace
from pathlib import Path
from typing import Callable

import pytest
import yaml

from src.content.blow_settings import normal_attack_of
from src.content.common_knowledge_seed import warmed_catalog
from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.content.skill_checks import SkillUnlockError
from src.content.skills import skill_row
from src.core.items import ItemRegistry
from src.core.models.inventory import InventoryComponent, ItemStack
from src.core.state import AuthoritativeState, CombatComponent, EntityState, EquipSlot
from src.core.updates import EntityUpdate, EquipmentUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.blow_numbers import weapon_terms
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import dump_with_schema, load_payload
from src.engine.wear import wear_choice
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract

REAL = Path("data/content")
ARCHETYPES = "entities/entity_archetypes.yaml"
# archetype: (weapon in hand, the row, its sort, reach, strength)
SPECIALS = {
    "apprentice_mage": ("wooden_staff", "spark", "magical", 2, 1.2),
    "arcane_mage": ("wooden_staff", "arcane_bolt", "magical", 4, 1.1),
    "moon_cult_sorcerer": ("wooden_staff", "moon_ray", "magical", 5, 1.15),
    "forest_druid": ("wooden_staff", "thorn_shot", "magical", 3, 1.3),
    "lizardfolk_shaman": ("apprentice_staff", "water_jet", "magical", 3, 1.0),
    "spirit_guardian": (None, "cold_touch", "magical", 1, 1.25),
    "dragon_cult_champion": (None, "dragon_fire", "magical", 2, 1.35),
    "frontier_guard": ("iron_sword", "slash", "physical", 1, 1.15),
    "adventurer_hero": ("ember_axe", "slash", "physical", 1, 1.15),
    "town_hero": ("iron_sword", "slash", "physical", 1, 1.15),
}
FIREBALL_FROM_THE_START = {"arcane_mage", "moon_cult_sorcerer", "lizardfolk_shaman", "forest_druid"}


def _body(archetype_id: str, held: str | None = None, bag: tuple[str, ...] = ()) -> EntityState:
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(warmed_catalog()).resolve(archetype_id))
    body = ArchetypeEntityFactory().build_entity(1, contract, EntitySpawnContext(position=(5.0, 5.0)), 42)
    items = [ItemStack(item_id=item_id, quantity=1) for item_id in (*(() if held is None else (held,)), *bag)]
    body = _replaced(body, items)
    if held is None:
        return body
    state = AuthoritativeState(tick=0, seed=42, entities={body.id: body})
    update = EntityUpdate(entity_id=body.id, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: held}))
    return ApplyPath.apply_partial(state, StateUpdate(entity_updates={body.id: update})).entities[body.id]


def _replaced(body: EntityState, items: list[ItemStack]) -> EntityState:
    return replace(body, inventory=InventoryComponent(items=items))


@pytest.mark.parametrize("archetype_id", sorted(SPECIALS))
def test_the_special_attack_of_an_archetype_with_its_weapon(archetype_id: str) -> None:
    held, row_id, sort, reach, strength = SPECIALS[archetype_id]
    body = _body(archetype_id, held)
    row = normal_attack_of(body)
    assert (row.id, row.sort, row.strength, row.pace) == (row_id, sort, strength, 1.0)
    assert body.combat.range == reach


@pytest.mark.parametrize("archetype_id, held, row_id, reach", [
    ("arcane_mage", None, "fists", 1),
    ("arcane_mage", "iron_sword", "sword_blow", 1),
    ("frontier_guard", "wooden_staff", "staff_blow", 1),
    ("town_healer", "wooden_staff", "staff_blow", 1),
    ("village_worker", "apprentice_staff", "staff_blow", 1),
])
def test_a_weapon_the_special_attack_does_not_list_gives_the_basic_blow(archetype_id: str, held: str | None, row_id: str, reach: int) -> None:
    body = _body(archetype_id, held)
    assert (normal_attack_of(body).id, body.combat.range) == (row_id, reach)


@pytest.mark.parametrize("archetype_id", ["arcane_mage", "moon_cult_sorcerer", "forest_druid"])
def test_a_caster_keeps_its_staff_over_an_iron_sword(archetype_id: str) -> None:
    choice = wear_choice(_body(archetype_id, "wooden_staff", ("iron_sword",)))
    assert choice is None


@pytest.mark.parametrize("archetype_id", ["apprentice_mage", "arcane_mage", "moon_cult_sorcerer", "lizardfolk_shaman"])
def test_a_magic_user_takes_its_staff_in_hand_by_itself(archetype_id: str) -> None:
    body = _body(archetype_id, None, ("wooden_staff", "iron_sword"))
    staff = weapon_terms(body, ItemRegistry.get("wooden_staff"))
    assert staff.worth > 0.0  # the empty hand is worth 0; the sword's worth is higher, but it loses for the reach it gives up
    assert wear_choice(body) == (EquipSlot.MAIN_HAND, "wooden_staff")


def test_a_guard_keeps_its_sword_over_a_staff() -> None:
    assert wear_choice(_body("frontier_guard", "iron_sword", ("apprentice_staff",))) is None


def test_fireball_reaches_four_tiles_and_the_full_magic_users_start_with_it() -> None:
    assert skill_row("fireball").range == 4
    knows = {archetype_id for archetype_id in warmed_catalog().entity_archetypes if "fireball" in _body(archetype_id).identity.learned_skills}
    assert knows == FIREBALL_FROM_THE_START


def test_a_restored_mage_has_its_reach_before_anything_recomputes_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """A save from before the own reach comes back with the reach and speed of the row."""
    fresh = _body("arcane_mage", "wooden_staff")
    old = replace(fresh, combat=replace(fresh.combat, range=3, readiness_speed=999.0))  # the reach of the old staff row, and no own reach
    CanonicalStateHasher.to_canonical_data(AuthoritativeState(tick=0, seed=42, entities={old.id: old}))  # a saved body carries its canonical dict
    monkeypatch.setattr(CombatComponent, "__getstate__", lambda self: [getattr(self, f.name) for f in fields(self) if f.name != "base_range"], raising=False)
    payload, schema = dump_with_schema(AuthoritativeState(tick=0, seed=42, entities={old.id: old}))
    monkeypatch.undo()
    restored = load_payload(payload, schema)
    fill_missing_fields(restored)
    body = restored.entities[fresh.id]
    assert (body.combat.range, body.combat.base_range, body.combat.readiness_speed) == (4, fresh.combat.base_range, fresh.combat.readiness_speed)
    assert normal_attack_of(body).id == "arcane_bolt"
    assert body.combat.to_canonical_dict()["range"] == 4


def test_a_save_of_todays_code_comes_back_with_the_same_digest() -> None:
    """A state that carries every field is not touched by the restore."""
    mage = _body("arcane_mage", "wooden_staff")
    state = AuthoritativeState(tick=0, seed=42, entities={mage.id: mage})
    payload, schema = dump_with_schema(state)
    restored = load_payload(payload, schema)
    fill_missing_fields(restored)
    assert CanonicalStateHasher.to_canonical_data(restored) == CanonicalStateHasher.to_canonical_data(state)


@pytest.mark.parametrize("archetype_id, skills, named", [
    ("village_worker", ["fireball"], "village_worker"),  # no feeling for magic
    ("arcane_mage", ["no_such_skill"], "no_such_skill"),
])
def test_a_starting_skill_the_archetype_does_not_meet_stops_the_load(tmp_path: Path, archetype_id: str, skills: list[str], named: str) -> None:
    def edit(records: list) -> None:
        next(row for row in records if row["id"] == archetype_id)["starting_skills"] = skills

    with pytest.raises(SkillUnlockError, match=named):
        CatalogRepository(str(_content_with(tmp_path, edit))).load_all(strict=True)


def test_an_id_that_is_a_skill_and_a_normal_attack_stops_the_load(tmp_path: Path) -> None:
    """One field of a swing's record holds either, so the load names both files."""
    def edit(records: list) -> None:
        records.append({**records[0], "id": "slash"})

    with pytest.raises(SkillUnlockError, match=r"'slash' .*progression/skills\.yaml.*entities/normal_attacks\.yaml"):
        CatalogRepository(str(_content_with(tmp_path, edit, "progression/skills.yaml"))).load_all(strict=True)


def _content_with(tmp_path: Path, edit: Callable[[list], None], file: str = ARCHETYPES) -> Path:
    """A copy of the shipped content with ``edit`` applied to the rows of ``file``."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    records = yaml.safe_load((root / file).read_text(encoding="utf-8"))
    edit(records)
    (root / file).write_text(yaml.safe_dump(records, sort_keys=False), encoding="utf-8")
    return root
