from __future__ import annotations

from typing import Dict, Optional, Tuple

from src.content.archetype_less_breeders import refuse_archetype_less_monster_breeder
from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import attack_numbers, graze_rule, readiness_gain
from src.content.common_knowledge_seed import default_self_model, warmed_catalog
from src.content.life_stages import start_of
from src.content.progression_settings import largest_stamina
from src.content.skills import birth_offers, skills_at_the_start
from src.content.species_senses import require_species_sense_profile
from src.content_semantics.birth_talent import own_gift, with_birth_gift
from src.core.life_span import LifeOrigin
from src.core.species import SpeciesNotDeclaredError
from src.core.state import EntityState
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.worldassembly.context import CompileContext
from src.worldassembly.models import ResolvedEntityProfile
from src.worldbuilding.founder_content import with_profile_inventory


class WorldEntitySpawner:
    """
    Converts CompileContext entity profiles into EntityState objects.

    Primary path: archetype-native — EntityArchetypeResolver → resolved_archetype_to_contract
    → ArchetypeEntityFactory.build_entity(). Used for profiles that carry an archetype_id and are not label only.

    Legacy guard: profiles without archetype_id, and label-only profiles (which keep their id),
    are built by V2EntityBuilder from the profile's own stats. This path exists for bodies the
    archetype row does not describe (town NPCs, synthetic entities, label-only recipes).
    """

    def __init__(self) -> None:
        self._factory = ArchetypeEntityFactory()

    def spawn_from_context(
        self,
        ctx: CompileContext,
        catalog_repo: object,
        *,
        base_entity_id: int = 1,
        default_position: Tuple[float, float] = (0.0, 0.0),
        seed: int = 42,
    ) -> Dict[int, EntityState]:
        """
        Spawn EntityState objects for all entity profiles in a CompileContext.

        Returns a dict mapping entity_id (int) to EntityState.
        Entity IDs are assigned sequentially starting from base_entity_id.

        Profiles with archetype_id use the archetype-native path, unless label only.
        Other profiles use the explicit legacy guard path.

        `seed` drives real, per-entity personality generation (both paths) --
        TCK-20260809-WORLDENTITYSPAWNER-ZERO-PERSONALITY. Given the same CompileContext,
        base_entity_id, and seed, spawn_from_context still produces bit-identical EntityState
        objects (docs/world/assembly_contract.md's own determinism guarantee, now parameterized
        by seed rather than seed-free).
        """
        result: Dict[int, EntityState] = {}
        entity_id = base_entity_id

        for _key, profile in ctx.entities.items():
            # TCK-20260911-REGION-DECLARED-POPULATION-SPAWNED-ENTITY-DIVERGENCE: a profile
            # represents one population GROUP, not one entity -- materialize profile.count
            # individuals (porting WorldCompiler.compile()'s classic pipeline behavior), each
            # tagged with the profile's own registration key as population_id, matching that
            # pipeline's own `properties["population_id"] = pop_key` convention exactly.
            positions = profile.spawn_positions or (profile.spawn_position,) * max(profile.count, 0)
            for i in range(profile.count):
                position = (
                    positions[i]
                    if i < len(positions) and positions[i] is not None
                    else default_position
                )
                spawn = EntitySpawnContext(
                    position=position,
                    spawn_region=profile.spawn_region,
                    initial_alive=True,
                    initial_active=True,
                    population_id=_key,
                )

                state = self._spawn_one(entity_id, profile, spawn, catalog_repo, seed)
                if state is not None:
                    result[entity_id] = state
                entity_id += 1

        return result

    def _spawn_one(
        self,
        entity_id: int,
        profile: ResolvedEntityProfile,
        spawn: EntitySpawnContext,
        catalog_repo: object,
        seed: int,
    ) -> Optional[EntityState]:
        if profile.archetype_id and not profile.archetype_label_only:
            return self._spawn_archetype_native(entity_id, profile, spawn, catalog_repo, seed)
        else:
            return self._spawn_legacy_guard(entity_id, profile, spawn, seed)

    def _spawn_archetype_native(
        self,
        entity_id: int,
        profile: ResolvedEntityProfile,
        spawn: EntitySpawnContext,
        catalog_repo: object,
        seed: int,
    ) -> Optional[EntityState]:
        """Archetype-native path: catalog → resolved archetype → contract → EntityState."""
        # M1 step 4: an archetype that fails to resolve is a typed refusal, no longer swallowed into the legacy guard (which used to default the species to human).
        from src.content.resolver import EntityArchetypeResolver
        try:
            resolver = EntityArchetypeResolver(catalog_repo)  # type: ignore[arg-type]
            resolved_arch = resolver.resolve(profile.archetype_id)
            contract = resolved_archetype_to_contract(resolved_arch)
        except Exception as exc:
            raise SpeciesNotDeclaredError(
                f"archetype {profile.archetype_id!r} did not resolve, so entity {entity_id} has no declared species: {exc}"
            ) from exc
        return self._factory.build_entity(entity_id, contract, spawn, seed)

    @staticmethod
    def _refuse_monster_breeder(entity_id: int, profile: ResolvedEntityProfile, population_id: Optional[str]) -> None:
        """The legacy (archetype-less) spawn path's call of the shared refusal, with the profile's legacy role (M1 births)."""
        if not profile.archetype_id:  # a label-only body has an id, hence a newborn_role (the compiler's condition)
            refuse_archetype_less_monster_breeder(population_id, profile.species_id, profile.legacy_role, warmed_catalog())

    def _spawn_legacy_guard(
        self,
        entity_id: int,
        profile: ResolvedEntityProfile,
        spawn: EntitySpawnContext,
        seed: int,
    ) -> EntityState:
        # LEGACY GUARD: no archetype_id, or one that is only a label. Builds from the profile's stats. M1 step 4: the profile must declare its species (`kind` = species_id); there is no default.
        if not profile.species_id:
            raise SpeciesNotDeclaredError(f"profile of entity {entity_id} (population {spawn.population_id!r}) declares no species_id")
        from src.content_semantics.personality import (
            build_personality_for_entity,
            get_action_style_for_bravery,
        )
        from src.core.builder import V2EntityBuilder
        require_species_sense_profile(profile.species_id, f"spawn of entity {entity_id}")
        self._refuse_monster_breeder(entity_id, profile, spawn.population_id)
        personality = build_personality_for_entity(entity_id, profile.faction_id, seed)
        builder = (
            V2EntityBuilder(entity_id)
            .kind(profile.species_id)
            .location(*spawn.position)
            .identity(
                role=profile.legacy_role,
                faction=profile.legacy_faction,
                traits=set(profile.traits),
                properties={
                    "archetype_id": profile.archetype_id,
                    "faction_id": profile.faction_id,
                    "role_id": profile.role_id,
                    "population_id": spawn.population_id,
                    # a label-only body's row names them; an archetype-less one has none
                    **{key: value for key in ("need_profile_id", "drive_profile_id") if (value := getattr(profile, key))},
                },
                personality=personality,
                occupation=profile.role_id,
            )
            .combat(
                hp=profile.hp,
                max_hp=profile.max_hp,
                atk=profile.atk,
                def_stat=profile.def_stat,
                attack_range=profile.attack_range,
                readiness=profile.readiness,
                alive=True,
                action_style=get_action_style_for_bravery(personality.bravery),
            )
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .replace_self_model(default_self_model())
            .life(start_of(profile.species_id, LifeOrigin.FOUNDER, f"spawn of entity {entity_id}"))
            .begins_with_skills(skills_at_the_start(profile.species_id, birth_offers(profile.species_id, profile.archetype_id)))
        )
        entity: EntityState = with_profile_inventory(builder, profile).build()
        return with_birth_gift(entity, own_gift(seed, entity_id, entity.kind))
