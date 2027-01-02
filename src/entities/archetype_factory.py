from __future__ import annotations

from dataclasses import dataclass, field
from dataclasses import replace as dc_replace
from typing import Any, Optional, Protocol, Tuple

from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import attack_numbers, graze_rule, readiness_gain
from src.content.common_knowledge_seed import default_self_model
from src.content.home_range import default_leash, keeps_a_home
from src.content.life_stages import start_of
from src.content.progression_settings import largest_stamina
from src.content.schema import EntityArchetypeDefinition
from src.content.skills import birth_offers, natural_offers, skills_at_the_start
from src.content.species_senses import require_species_sense_profile
from src.content_semantics.birth_talent import own_gift, with_birth_gift
from src.content_semantics.personality import (
    build_personality_for_entity,
    get_action_style_for_bravery,
)
from src.core.birth_gift import BirthGift
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.life_span import LifeOrigin
from src.core.models.inventory import InventoryComponent, ItemStack
from src.core.navigation_component import with_home_given
from src.core.state import (
    CombatComponent,
    EntityState,
    IdentityComponent,
    LifecycleComponent,
    NavigationComponent,
)
from src.entities.runtime_contract import ResolvedEntityRuntimeContract


@dataclass(frozen=True)
class EntitySpawnContext:
    """Positional and lifecycle context for spawning a runtime entity."""

    position: tuple[float, float] = (0.0, 0.0)
    spawn_region: Optional[str] = None
    initial_alive: bool = True
    initial_active: bool = True
    current_tick: Optional[int] = None
    name_override: Optional[str] = None
    population_id: Optional[str] = None


def require_archetype_senses(contract: ResolvedEntityRuntimeContract) -> None:
    """PERC-02: an archetype body's senses are derived from its species at every perception check, so a species that is not in content or has no usable sense profile is a
    content error here (``SenseProfileError``), at build, instead of a silent baseline in the gate. The same resolver the gate calls."""
    require_species_sense_profile(contract.species_id, f"archetype {contract.archetype_id!r}")



def newborn_home(mother: Any, kind: Optional[str], birth_tile: Tuple[float, float]) -> Tuple[Optional[Tuple[float, float]], Optional[float]]:
    """A newborn's home position and leash (M1 item 4 S1, designer ruling 5c5f5476 (2); replaces the held ``_COPY_MOTHER_ANCHORS``).

    A kind that keeps a home (``keeps_a_home``, a property read from content, not a name) takes its MOTHER's home position, or the birth tile when she has none, so young share the family
    range instead of drifting to wherever mothers stood at birth. A kind that keeps none gets (None, None).
    LEASH, in this order: the mother's leash when she has a home; else the kind's default from data (``default_leash``: none is declared today, item 6 adds them); else the mother's own
    value. It is never a fixed 0: today every mother's leash is 0 (slice 0), so the inherited value is 0 and no leash reader moves (a home with leash 0 is inert, rpg_depth.py :190/:200/:211/:222)."""
    if not keeps_a_home(kind):
        return None, None
    mother_home = mother.navigation.home_position
    anchor = mother_home if mother_home is not None else (float(birth_tile[0]), float(birth_tile[1]))
    leash = mother.navigation.leash_radius if mother_home is not None else default_leash(kind)
    return anchor, mother.navigation.leash_radius if leash is None else leash


@dataclass(frozen=True)
class NewbornBirth:
    """The birth event a newborn is built for: its two parents, where, when and under which world seed it is born, and the birth gift the caller worked out for it."""

    mother: EntityState
    mate: EntityState
    position: tuple[float, float]
    tick: int
    seed: int
    gift: Optional[BirthGift]
    home_region_id: Optional[str] = None
    newborn_role: EntityRole = EntityRole.CITIZEN  # the mother's archetype declaration (`declared_newborn_role`); a mother with none gets the no-archetype default


NO_ARCHETYPE_DEFAULT_ROLE = EntityRole.CITIZEN  # a mother with no archetype_id (a legacy-guard body) or an archetype that declares no newborn_role


class ArchetypeLookup(Protocol):
    """The one catalog method `declared_newborn_role` reads (`CatalogRepository` satisfies it structurally, so the factory imports no repository)."""

    def get_entity_archetype(self, def_id: str) -> Optional[EntityArchetypeDefinition]:
        """The archetype with this id, or None."""


def declared_newborn_role(catalog: ArchetypeLookup, mother: EntityState) -> tuple[EntityRole, str]:
    """(role, source) a newborn of `mother` is born with: the `newborn_role` her archetype declares (source "ARCHETYPE"), else the no-archetype default (source "NO_ARCHETYPE_DEFAULT"). Reads content only, never her role name."""
    archetype_id = (mother.identity.properties or {}).get("archetype_id")
    archetype = catalog.get_entity_archetype(archetype_id) if archetype_id else None
    if archetype is None or archetype.newborn_role is None:
        return NO_ARCHETYPE_DEFAULT_ROLE, "NO_ARCHETYPE_DEFAULT"
    return EntityRole[archetype.newborn_role], "ARCHETYPE"


class ArchetypeEntityFactory:
    """
    Converts ResolvedEntityRuntimeContract + EntitySpawnContext into EntityState.

    This is the archetype-native construction path. Profile IDs that are not
    yet wired to active runtime behavior are preserved in identity.properties
    rather than silently dropped.
    """

    def build_entity(
        self,
        entity_id: int,
        contract: ResolvedEntityRuntimeContract,
        spawn: EntitySpawnContext,
        seed: int = 42,
        *,
        origin: LifeOrigin = LifeOrigin.FOUNDER,
    ) -> EntityState:
        # Metadata carried into properties for traceability
        properties: dict = {
            "archetype_id": contract.archetype_id,
            "faction_id": contract.faction_id,
            "role_id": contract.role_id,
        }
        if contract.profession_id is not None:
            properties["profession_id"] = contract.profession_id
        if contract.cognition_profile_id is not None:
            properties["cognition_profile_id"] = contract.cognition_profile_id
        if contract.drive_profile_id is not None:
            properties["drive_profile_id"] = contract.drive_profile_id
        if contract.need_profile_id is not None:
            properties["need_profile_id"] = contract.need_profile_id
        require_archetype_senses(contract)
        if contract.skill_profile_id is not None:
            properties["skill_profile_id"] = contract.skill_profile_id
        if spawn.spawn_region is not None:
            properties["spawn_region"] = spawn.spawn_region
        if spawn.name_override is not None:
            properties["name"] = spawn.name_override
        if spawn.current_tick is not None:
            properties["spawn_tick"] = spawn.current_tick
        if spawn.population_id is not None:
            properties["population_id"] = spawn.population_id

        # Legacy projection — use contract values if provided, else default (0)
        legacy_role_int = int(contract.legacy_role) if contract.legacy_role is not None else 0
        legacy_faction_int = int(contract.legacy_faction) if contract.legacy_faction is not None else 0

        # Build inventory items
        items = [
            ItemStack(item_id=item_id, quantity=qty)
            for item_id, qty in sorted(contract.inventory_items.items())
        ]

        # Real, per-entity, species/faction-correlated personality -- this path previously left
        # every entity at PersonalityComponent()'s own all-zero default, the same class of bug
        # already fixed once for WorldCompiler.compile()'s own path (TCK-20260619-P0-ENTITY-INIT)
        # (TCK-20260809-WORLDENTITYSPAWNER-ZERO-PERSONALITY). Uses the exact same
        # DeterministicRNG/Domain.WORLD/sub_id convention as WorldCompiler.compile()'s own
        # personality seeding, and the same shared bravery-bias/ActionStyle helpers
        # (src/content_semantics/personality.py) this session's sibling combat tickets added.
        personality = build_personality_for_entity(entity_id, contract.faction_id, seed)

        builder = (
            V2EntityBuilder(entity_id)
            .kind(contract.kind)
            .location(*spawn.position)
            .navigation(home_position=(float(spawn.position[0]), float(spawn.position[1])) if keeps_a_home(contract.kind) else None)  # slice 0: a kind with a home range keeps its placement tile as its home; leash_radius stays 0, a newborn (build_newborn) is not given one
            .identity(
                role=legacy_role_int,
                faction=legacy_faction_int,
                traits=set(contract.traits),
                properties=properties,
                personality=personality,
                occupation=contract.role_id or contract.profession_id,
            )
            .combat(
                hp=contract.hp,
                max_hp=contract.max_hp,
                atk=contract.atk,
                def_stat=contract.def_stat,
                attack_range=contract.attack_range,
                readiness=contract.readiness,
                alive=spawn.initial_alive,
                action_style=get_action_style_for_bravery(personality.bravery),
            )
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers).replace_self_model(default_self_model())
            .life(start_of(contract.kind, origin, f"spawn of entity {entity_id}"))
            .begins_with_skills(skills_at_the_start(contract.kind, birth_offers(contract.kind, contract.archetype_id)))
        )

        entity = with_home_given(builder.build(), spawn.current_tick)

        return with_birth_gift(_with_spawn_state(entity, items, contract, spawn), own_gift(seed, entity_id, entity.kind))

    def build_risen(self, entity_id: int, contract: ResolvedEntityRuntimeContract, position: tuple[float, float], tick: int, seed: int) -> EntityState:
        """A risen subject (M1 risen origin, STR-02): the species' risen archetype built as an ADULT with no occupation and no parents. Nothing of the dead
        body passes on; its faction is the archetype's. `birth_tick` holds the arrival tick (SpawnSource RISEN tells it apart from a birth)."""
        body = self.build_entity(entity_id, contract, EntitySpawnContext(position=position, current_tick=tick), seed, origin=LifeOrigin.RISEN)
        return dc_replace(body, identity=dc_replace(body.identity, occupation=None), lifecycle=dc_replace(body.lifecycle, birth_tick=tick))

    def build_newborn(
        self,
        entity_id: int,
        contract: ResolvedEntityRuntimeContract,
        birth: NewbornBirth,
    ) -> EntityState:
        """A newborn of `birth.mother` and `birth.mate`: the BODY of the species' newborn archetype (stats, body model,
        personality draw keyed by (world seed, newborn id)) at life stage CHILD, and nothing of its job. Role, occupation,
        equipment, inventory and job traits are not taken from the archetype: the role is `birth.newborn_role`, the mother's archetype declaration
        (the caller reads it with `declared_newborn_role`; no role name is compared), gold is 0 and traits are the species' own declared traits (M1 births, rulings v2.2 D3).
        population_id and spawn_region are the mother's (omitted when she has none): on a newborn, spawn_region names its
        population's declared region, not where it was born; home_region_id = mother's, else the birth region (omitted when neither exists), and the mother's home anchor and leash are copied (omitted when she has none). In campaign mode, a surviving newborn can receive its
        population's pending information responses and self-model events in a later episode (resolve_pending_information), but
        only when no member of that population that entered the carried-forward roster before it survives. The resolver takes
        the first match in roster insertion order, with no id rule. Every t0 body enters the roster before any newborn."""
        require_archetype_senses(contract)  # PERC-02: the second line of defence behind the load-time check of every newborn_archetype
        mother, mate = birth.mother, birth.mate
        # A builder argument left None keeps the default (a kind that keeps no home passes None, None).
        anchor, leash = newborn_home(mother, contract.kind, birth.position)
        properties = _newborn_properties(contract, mother)
        personality = build_personality_for_entity(entity_id, properties.get("faction_id"), birth.seed)
        role = birth.newborn_role

        newborn = (
            V2EntityBuilder(entity_id)
            .kind(contract.kind)
            .location(*birth.position)
            .identity(
                role=role, faction=mother.identity.faction, traits=set(contract.species_trait_ids), properties=properties,
                personality=personality, occupation=None,
            )
            .combat(
                hp=contract.hp, max_hp=contract.max_hp, atk=contract.atk, def_stat=contract.def_stat,
                attack_range=contract.attack_range, readiness=contract.readiness,
                action_style=get_action_style_for_bravery(personality.bravery),
            )
            .navigation(home_position=anchor, leash_radius=leash)
            .strategic(home_region_id=birth.home_region_id)
            .birth_record(parent_a_entity_id=mother.id, parent_b_entity_id=mate.id, birth_tick=birth.tick)
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .replace_self_model(default_self_model())
            .life(start_of(contract.kind, LifeOrigin.NEWBORN, f"birth of entity {entity_id}"))
            .begins_with_skills(skills_at_the_start(contract.kind, natural_offers(contract.kind)))  # the kind's only: no job, so no starting skill of it
            .build()
        )
        return with_birth_gift(with_home_given(newborn, birth.tick), birth.gift)


def _newborn_properties(contract: ResolvedEntityRuntimeContract, mother: EntityState) -> dict:
    """The mother's faction and population keys (a key is omitted when she has none, never written as None), the id of the archetype the body is built from (the species' newborn
    archetype, never the mother's) and its profile ids; no job ids."""
    properties: dict = {"archetype_id": contract.archetype_id}
    for key in ("faction_id", "population_id", "spawn_region"):
        inherited = mother.identity.properties.get(key)
        if inherited is not None:
            properties[key] = inherited
    for key, value in (
        ("need_profile_id", contract.need_profile_id),
        ("sense_profile_id", contract.sense_profile_id),
        ("cognition_profile_id", contract.cognition_profile_id),
        ("drive_profile_id", contract.drive_profile_id),
    ):
        if value is not None:
            properties[key] = value
    return properties


def _with_spawn_state(entity: EntityState, items: list, contract: ResolvedEntityRuntimeContract, spawn: EntitySpawnContext) -> EntityState:
    """The built body with its starting items and gold, and inactive when the spawn asks for that."""
    if items or contract.starting_gold > 0:
        entity = _replace_inventory(entity, InventoryComponent(items=items, gold=int(contract.starting_gold)))
    if not spawn.initial_active:
        entity = _replace_lifecycle(entity, active=False)
    return entity


def _replace_inventory(entity: EntityState, inv: InventoryComponent) -> EntityState:
    """Return a new EntityState with inventory replaced."""
    return EntityState(
        id=entity.id,
        kind=entity.kind,
        identity=entity.identity,
        attributes=entity.attributes,
        inventory=inv,
        action=entity.action,
        strategic=entity.strategic,
        social=entity.social,
        biological=entity.biological,
        lifecycle=entity.lifecycle,
        aptitude=entity.aptitude,
        combat=entity.combat,
        equipment=entity.equipment,
        navigation=entity.navigation,
        task=entity.task,
        stamina=entity.stamina,
        self_model=entity.self_model,
        cognition=entity.cognition,
    )


def _replace_lifecycle(entity: EntityState, *, active: bool) -> EntityState:
    """Return a new EntityState with lifecycle.active replaced."""
    from dataclasses import replace as dc_replace
    lc = dc_replace(entity.lifecycle, active=active)
    return EntityState(
        id=entity.id,
        kind=entity.kind,
        identity=entity.identity,
        attributes=entity.attributes,
        inventory=entity.inventory,
        strategic=entity.strategic,
        social=entity.social,
        biological=entity.biological,
        lifecycle=lc,
        action=entity.action,
        aptitude=entity.aptitude,
        combat=entity.combat,
        equipment=entity.equipment,
        navigation=entity.navigation,
        task=entity.task,
        stamina=entity.stamina,
        self_model=entity.self_model,
        cognition=entity.cognition,
    )
