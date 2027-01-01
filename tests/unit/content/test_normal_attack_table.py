"""What every body's ordinary blow is, as the game's own code answers it (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK, step 1).

Written from the code before the rows of normal attacks existed; the later steps of the ticket must leave it unchanged. One line a body: ``reach/base reach``, the damage of a
plain blow on defence 4 (``d``), the ticks between two blows (``t``) and the weapon it would put on if it carried every weapon (``p``). Nothing here copies a formula.

One line was changed on purpose, with step 3: ``carried goblin_archer`` read reach 1 bare and base reach 1 armed, because the rebuild of a survivor knew no reach of its own. Reach now comes
from the row of its normal attack, so an archer carried to the next world has its 3 back."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.core.builder import V2EntityBuilder
from src.core.classes import CLASS_REGISTRY
from src.core.items import ItemRegistry
from src.core.models.inventory import InventoryComponent, ItemStack
from src.core.state import AuthoritativeState, EntityState, EquipSlot, ItemKind
from src.core.updates import EntityUpdate, EquipmentUpdate, IdentityUpdate, StateUpdate
from src.domains.campaigns.state import EntityCarryForward
from src.domains.campaigns.survivor_rebuild import (
    _base_body,
    _carried_equipment,
    _recomputed_combat,
)
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import dump_with_schema, load_payload
from src.engine.combat import CombatResolutionSystem
from src.engine.engagement_hold import attack_interval
from src.engine.legality import LegalityServiceV2
from src.engine.wear import wear_choice
from src.entities.archetype_factory import (
    ArchetypeEntityFactory,
    EntitySpawnContext,
    NewbornBirth,
    declared_newborn_role,
)
from src.entities.contract_builder import resolved_archetype_to_contract
from src.entities.runtime_contract import ResolvedEntityRuntimeContract
from src.systems.world_systems.generator import EntityGenerator
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldassembly.models import ResolvedEntityProfile
from src.worldassembly.resolver import CompileProfileResolver

TABLE = Path(__file__).parent / "normal_attack_table.txt"


@pytest.fixture(scope="module")
def catalog() -> CatalogRepository:
    """The shipped catalog."""
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _state(*bodies: EntityState) -> AuthoritativeState:
    return AuthoritativeState(tick=0, seed=42, entities={body.id: body for body in bodies})


def _applied(body: EntityState, **update: Any) -> EntityState:
    """``body`` after the authoritative apply of one update, which works the derived stats out again."""
    return ApplyPath.apply_partial(_state(body), StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, **update)})).entities[body.id]


def _holding(body: EntityState, item_id: str) -> EntityState:
    return _applied(body, equipment=EquipmentUpdate(slot_updates={EquipSlot.MAIN_HAND: item_id}))


def _damage(body: EntityState) -> int:
    attacker = replace(body, combat=replace(body.combat, readiness=100.0), navigation=replace(body.navigation, position=(5.0, 5.0)))
    target = V2EntityBuilder(900).kind("human").location(6.0, 5.0).combat(hp=100000, max_hp=100000, def_stat=4, evasion=0.0).build()
    return CombatResolutionSystem.resolve_attack(attacker, target, _state(attacker, target)).hit_damage_set


def _pick(body: EntityState) -> str:
    stacks = [ItemStack(item_id=item.id, quantity=1) for item in ItemRegistry.definitions() if item.kind is ItemKind.WEAPON]
    choice = wear_choice(replace(body, inventory=InventoryComponent(items=stacks)))
    return "-" if choice is None else choice[1]


def _told(body: EntityState) -> str:
    return f"{body.combat.range}/{body.combat.base_range} d{_damage(body)} t{attack_interval(body.combat.readiness_speed)} p={_pick(body)}"


def _contract(catalog: CatalogRepository, archetype_id: str) -> ResolvedEntityRuntimeContract:
    return resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve(archetype_id))


def _body(catalog: CatalogRepository, archetype_id: str) -> EntityState:
    return ArchetypeEntityFactory().build_entity(1, _contract(catalog, archetype_id), EntitySpawnContext(position=(5.0, 5.0)), 42)


def _own_weapon(body: EntityState) -> str | None:
    carried = sorted(s.item_id for s in body.inventory.items if (item := ItemRegistry.get(s.item_id)) and item.kind is ItemKind.WEAPON)
    return carried[0] if carried else None


def _archetype_lines(catalog: CatalogRepository) -> Iterator[str]:
    for archetype_id in sorted(catalog.entity_archetypes):
        body = _body(catalog, archetype_id)
        line = f"{archetype_id}: bare {_told(body)}"
        again = _told(_applied(body, equipment=EquipmentUpdate()))
        if again != _told(body):
            line += f" | bare-again {again}"
        weapon = _own_weapon(body)
        if weapon:
            line += f" | {weapon} {_told(_holding(body, weapon))}"
        yield line


def _class_lines(catalog: CatalogRepository) -> Iterator[str]:
    for class_id in ("WARRIOR", "MAGE", "ROGUE"):
        gear = {EquipSlot[slot]: item for slot, item in CLASS_REGISTRY[class_id].starting_gear.items() if ItemRegistry.get(item)}
        body = _applied(_body(catalog, "adventurer_hero"), identity=IdentityUpdate(class_id_set=class_id), equipment=EquipmentUpdate(slot_updates=gear))
        yield f"class {class_id}: {_told(body)}"


def _carried(body: EntityState, equipment: dict) -> EntityState:
    """The body a campaign carries into the next episode, built by the rebuild's own steps."""
    cf = EntityCarryForward(
        entity_id=1, level=1, xp=0, equipment=equipment, reputation=0.5, alive=True, kind=body.kind, role=int(body.identity.role),
        faction=int(body.identity.faction), properties=dict(body.identity.properties), attributes=asdict(body.attributes))
    base = _base_body(1, cf)
    worn = _carried_equipment(base, cf)
    return replace(base, equipment=worn, combat=_recomputed_combat(base, worn))


def _restored(body: EntityState) -> EntityState:
    payload, schema = dump_with_schema(_state(body))
    state = load_payload(payload, schema)
    fill_missing_fields(state)
    return state.entities[body.id]


def _life_lines(catalog: CatalogRepository) -> Iterator[str]:
    archer = _body(catalog, "goblin_archer")
    armed = _holding(archer, "basic_bow")
    broken = _applied(replace(armed, equipment=replace(armed.equipment, durability={EquipSlot.MAIN_HAND: 0.0})), equipment=EquipmentUpdate())
    yield f"broken bow, goblin_archer: {_told(broken)}"
    yield f"restored goblin_archer: bare {_told(_restored(archer))} | basic_bow {_told(_restored(armed))}"
    yield f"carried goblin_archer: bare {_told(_carried(archer, {}))} | basic_bow {_told(_carried(archer, {'slots': {'MAIN_HAND': 'basic_bow'}}))}"
    for archetype_id in ("village_worker", "goblin_archer"):
        species = _contract(catalog, archetype_id).species_id
        contract = _contract(catalog, catalog.get_species(species).newborn_archetype)
        mother = V2EntityBuilder(2).kind(species).location(5.0, 5.0).build()
        birth = NewbornBirth(mother, mother, (5.0, 5.0), 10, 42, None, None, declared_newborn_role(catalog, mother)[0])
        yield f"newborn {species}: {_told(ArchetypeEntityFactory().build_newborn(3, contract, birth))}"


def _profile_body(catalog: CatalogRepository, role: str, archetype_id: str | None) -> EntityState:
    """A body whose numbers come from its role's stat profile, through the spawner's path for a population that builds from numbers."""
    stats = CompileProfileResolver(catalog)._resolve_entity_stats(SimpleNamespace(role=role, stats_profile=None))
    hp, max_hp, atk, def_stat, attack_range, readiness = stats
    profile = ResolvedEntityProfile(
        legacy_role=1, legacy_faction=1, hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, attack_range=attack_range, readiness=readiness,
        archetype_id=archetype_id, archetype_label_only=bool(archetype_id), species_id="human", role_id=role)
    return WorldEntitySpawner()._spawn_one(1,profile, EntitySpawnContext(position=(5.0, 5.0)), catalog, 42)


def _other_maker_lines(catalog: CatalogRepository) -> Iterator[str]:
    yield f"label-only adventurer_hero (numbers of role hero): {_told(_profile_body(catalog, 'hero', 'adventurer_hero'))}"
    for role in sorted(catalog.roles):
        yield f"no archetype, role {role}: {_told(_profile_body(catalog, role, None))}"
    for name in ("spawn_hero", "spawn_goblin", "spawn_magical_demonic_entity"):
        yield f"generator {name}: {_told(getattr(EntityGenerator(42), name)((5.0, 5.0)))}"
    yield f"generator spawn_monster: {_told(EntityGenerator(42).spawn_monster((5.0, 5.0), species='wolf', occupation='wolf'))}"
    yield f"builder default (compiler without a context, scenario and campaign runners): {_told(V2EntityBuilder(1).kind('human').build())}"


def test_the_table_of_ordinary_blows_matches_the_recorded_one(catalog: CatalogRepository, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each line that differs from the recorded table is a changed ordinary blow; a line moves there only when a change means it to."""
    monkeypatch.setattr(LegalityServiceV2, "verify_attack_legality", staticmethod(lambda *a, **k: (True, None)))  # who may strike whom is not in the table
    lines = [*_archetype_lines(catalog), *_class_lines(catalog), *_life_lines(catalog), *_other_maker_lines(catalog)]
    expected = TABLE.read_text(encoding="utf-8").splitlines()
    if lines != expected:
        changed = [line for line in lines if line not in expected]
        gone = [line for line in expected if line not in lines]
        pytest.fail("\n".join(["LINES GONE", *gone, "LINES NOW", *changed]), pytrace=False)
