# Compliance IDs: WORLD-CAT-004, WORLD-CAT-005, WORLD-CAT-HOTPATH-001
from __future__ import annotations

import os
import threading
import yaml
import hashlib
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Any, Type, TypeVar, Union
from pydantic import BaseModel, ValidationError
from src.core.calendar import TICKS_PER_DAY
from src.core.classes import CLASS_REGISTRY
from src.core.life_span import LifeStagesError


class RisenProfileError(ValueError):
    """A species declares a risen profile it cannot have: it does not exist, names an undeclared source species or archetype, sits on a kind that eats or breeds, or has a body of another species."""


class ReproductionProfileError(ValueError):
    """A species declares a reproduction profile it cannot have: the profile does not exist, or the kind's need profile has no hunger, so "well fed" is undefined."""


class QuestTemplateError(ValueError):
    """A hunt template names a species that is not declared."""


class DefendWeightError(ValueError):
    """An entity archetype declares no ``defend_weight``: a content error, never a dropped record or a silent 0."""


class WalkTicksError(ValueError):
    """A species declares no ``walk_ticks``: a content error, never a dropped record or a guessed pace."""


class SkillUnlockError(ValueError):
    """A level unlock or a class names a skill no row declares, or a skill row requires something no content declares."""


class KindWordError(ValueError):
    """The level-up choice reads a kind's word under a name no species row may use."""


class ContentHotPathViolation(RuntimeError):
    """Raised when CatalogRepository.load_all() is called while a kernel tick is active.

    WORLD-CAT-004 law: content must be fully loaded before any simulation tick begins.
    Calling load_all() inside tick_once() indicates a missing warmup or singleton reset.
    """


# Thread-local flag set by Kernel.tick_once() before entering the tick pipeline.
# CatalogRepository.load_all() checks this to enforce WORLD-CAT-004.
_tick_context_active: threading.local = threading.local()

from src.content.action_schema import (
    ACTION_ROWS_FILE,
    ACTION_SETTINGS_FILE,
    FROM_TARGET,
    ROWS_THE_CODE_NAMES,
    ActionContentError,
    ActionRowDefinition,
    ActionSettingsDefinition,
    action_error_text,
)
from src.content.interruption_schema import (
    InterruptionSettingsDefinition,
    InterruptionSettingsError,
)
from src.content.profile_lookups import ProfileLookups
from src.content.guild_schema import GuildSettingsDefinition, QuestTemplateDefinition
from src.content.schema import (
    BIRTH_CHECK_INTERVAL_TICKS,
    PROPERTY_BANDS,
    CatalogBaseDefinition,
    MaterialDefinition,
    TraitDefinition,
    ThemeDefinition,
    RelationshipAxisDefinition,
    AttributeDefinition,
    ElementDefinition,
    NeedProfileDefinition,
    ReproductionProfileDefinition,
    RisenProfileDefinition,
    SenseProfileDefinition,
    BodyModelDefinition,
    DriveProfileDefinition,
    CognitionProfileDefinition,
    StatsProfileDefinition,
    CombatProfileDefinition,
    InventoryProfileDefinition,
    SkillProfileDefinition,
    SpeciesDefinition,
    FactionDefinition,
    RoleDefinition,
    PerspectiveDefinition,
    FactionRelationshipDefinition,
    SpeciesRelationRecord,
    EntityArchetypeDefinition,
    PopulationRecipeDefinition,
    LegacyEnemyProjectionDefinition,
    ResourceDefinition,
    BuildingDefinition,
    ServiceProfileDefinition,
    TerrainDefinition,
    SpawnTableDefinition,
    ClassTableDefinition,
    BlockerSettingsDefinition,
    EngagementSettingsDefinition,
    ActivitySettingsDefinition,
    NavigationExperienceSettingsDefinition,
    OwnLandSettingsDefinition,
    PerceptionSettingsDefinition,
    WayroundSettingsDefinition,
    HazardSettingsDefinition,
    PowerSettingsDefinition,
    DangerSettingsDefinition,
    DecisionSettingsDefinition,
    PursuitSettingsDefinition,
    DefaultCompileProfile,
    ItemDefinition,
    RecipeDefinition,
    RuntimeRegionDefinition,
    BiomeDefinition,
    EcologyDefinition,
)
from src.content.settings_schema import (
    ATTRIBUTE_NAMES,
    AskSettingsDefinition,
    AttributeUsesDefinition,
    AttributeUsesError,
    attribute_uses_error_text,
    BLOW_SETTINGS_FILE,
    BlowSettingsDefinition,
    BlowSettingsError,
    check_skill_elements,
    BodyStateDefinition,
    CoinSettingsDefinition,
    CreatureCardSettingsDefinition,
    CuriositySettingsDefinition,
    ErrandSettingsDefinition,
    GearSettingsDefinition,
    ItemSortWeightsDefinition,
    ProgressionSettingsDefinition,
    WalkingSettingsDefinition,
    PROGRESSION_SETTINGS_ID,
    ProgressionSettingsError,
    RecoverSettingsDefinition,
    SkillDefinition,
    StrengthSettingsDefinition,
    UpkeepSettingsDefinition,
)

T = TypeVar("T", bound=CatalogBaseDefinition)


@dataclass(frozen=True)
class ContentFamilySpec:
    family: str
    path: str
    schema: Type[BaseModel]
    repository_index: str
    required: bool = True
    state_policy: str = "active"
    schema_version_map: Optional[Dict[str, Type[BaseModel]]] = None


@dataclass
class CatalogLoadReport:
    loaded_families: List[str]
    loaded_files: List[str]
    record_counts: Dict[str, int]
    missing_required_files: List[str]
    missing_optional_files: List[str]
    ignored_files: List[str]
    duplicate_ids: List[str]
    schema_errors: Dict[str, Any]
    fingerprint: str


CANONICAL_FAMILIES: List[ContentFamilySpec] = [
    # 1. Foundation
    ContentFamilySpec("foundation.materials", "foundation/materials.yaml", MaterialDefinition, "materials"),
    ContentFamilySpec("foundation.traits", "foundation/traits.yaml", TraitDefinition, "traits"),
    ContentFamilySpec("foundation.themes", "foundation/themes.yaml", ThemeDefinition, "themes"),
    ContentFamilySpec("foundation.relationship_axes", "foundation/relationship_axes.yaml", RelationshipAxisDefinition, "relationship_axes"),
    ContentFamilySpec("foundation.attributes", "foundation/attributes.yaml", AttributeDefinition, "attributes"),
    ContentFamilySpec("foundation.elements", "foundation/elements.yaml", ElementDefinition, "elements"),

    # 2. Living
    ContentFamilySpec("living.species", "living/species.yaml", SpeciesDefinition, "species"),
    ContentFamilySpec("living.need_profiles", "living/need_profiles.yaml", NeedProfileDefinition, "need_profiles"),
    ContentFamilySpec("living.reproduction_profiles", "living/reproduction_profiles.yaml", ReproductionProfileDefinition, "reproduction_profiles", required=False),
    ContentFamilySpec("living.risen_profiles", "living/risen_profiles.yaml", RisenProfileDefinition, "risen_profiles", required=False),
    ContentFamilySpec("living.sense_profiles", "living/sense_profiles.yaml", SenseProfileDefinition, "sense_profiles"),
    ContentFamilySpec("living.body_models", "living/body_models.yaml", BodyModelDefinition, "body_models"),
    ContentFamilySpec("living.drive_profiles", "living/drive_profiles.yaml", DriveProfileDefinition, "drive_profiles"),
    ContentFamilySpec("living.cognition_profiles", "living/cognition_profiles.yaml", CognitionProfileDefinition, "cognition_profiles"),

    # 3. Social
    ContentFamilySpec("social.roles", "social/roles.yaml", RoleDefinition, "roles"),
    ContentFamilySpec("social.factions", "social/factions.yaml", FactionDefinition, "factions"),
    ContentFamilySpec("social.perspectives", "social/perspectives.yaml", PerspectiveDefinition, "perspectives"),
    ContentFamilySpec("social.faction_relationships", "social/faction_relationships.yaml", FactionRelationshipDefinition, "faction_relationships"),
    ContentFamilySpec("social.species_relations", "social/species_relations.yaml", SpeciesRelationRecord, "species_relations"),

    # 4. Entities
    ContentFamilySpec("entities.stat_profiles", "entities/stat_profiles.yaml", StatsProfileDefinition, "stats_profiles"),
    ContentFamilySpec("entities.combat_profiles", "entities/combat_profiles.yaml", CombatProfileDefinition, "combat_profiles"),
    ContentFamilySpec("entities.inventory_profiles", "entities/inventory_profiles.yaml", InventoryProfileDefinition, "inventory_profiles"),
    ContentFamilySpec("entities.skill_profiles", "entities/skill_profiles.yaml", SkillProfileDefinition, "skill_profiles"),
    ContentFamilySpec("entities.populations", "entities/populations.yaml", PopulationRecipeDefinition, "populations"),
    ContentFamilySpec("entities.entity_archetypes", "entities/entity_archetypes.yaml", EntityArchetypeDefinition, "entity_archetypes"),

    # 5. World
    ContentFamilySpec("world.buildings", "world/buildings.yaml", BuildingDefinition, "buildings"),
    ContentFamilySpec("world.terrain", "world/terrain.yaml", TerrainDefinition, "terrain"),
    ContentFamilySpec("world.services", "world/services.yaml", ServiceProfileDefinition, "services"),
    ContentFamilySpec("world.regions", "world/runtime_regions.yaml", RuntimeRegionDefinition, "regions"),
    ContentFamilySpec("world.recipes", "world/recipes.yaml", RecipeDefinition, "recipes"),
    ContentFamilySpec("world.resources", "world/resources.yaml", ResourceDefinition, "resources"),
    ContentFamilySpec("world.items", "world/items.yaml", ItemDefinition, "items"),
    ContentFamilySpec("world.item_sort_weights", "world/item_sort_weights.yaml", ItemSortWeightsDefinition, "item_sort_weights", required=False),  # a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("world.biomes", "world/biomes.yaml", BiomeDefinition, "biomes"),
    ContentFamilySpec("world.ecologies", "world/ecologies.yaml", EcologyDefinition, "ecologies"),

    # 6. Defaults & Legacy
    ContentFamilySpec("defaults", "defaults.yaml", DefaultCompileProfile, "defaults", required=False),
    ContentFamilySpec("movement.wayround_settings", "movement/wayround_settings.yaml", WayroundSettingsDefinition, "wayround_settings", required=False),  # F1/F2: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("movement.pursuit_settings", "movement/pursuit_settings.yaml", PursuitSettingsDefinition, "pursuit_settings", required=False),  # 2.270: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("movement.walking_settings", "movement/walking_settings.yaml", WalkingSettingsDefinition, "walking_settings", required=False),  # a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("combat.body_states", "combat/body_states.yaml", BodyStateDefinition, "body_states", required=False),  # the states a body enters by a measure of itself; in the catalog fingerprint
    ContentFamilySpec("strategy.recover_settings", "strategy/recover_settings.yaml", RecoverSettingsDefinition, "recover_settings", required=False),  # a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.power_settings", "strategy/power_settings.yaml", PowerSettingsDefinition, "power_settings", required=False),  # M1 item 2: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("world.hazard_settings", "world/hazard_settings.yaml", HazardSettingsDefinition, "hazard_settings", required=False),  # a one-record family, so its value is in the catalog fingerprint
    ContentFamilySpec("world.upkeep_settings", "world/upkeep_settings.yaml", UpkeepSettingsDefinition, "upkeep_settings", required=False),  # a one-record family, so its value is in the catalog fingerprint
    ContentFamilySpec("perception.danger_settings", "perception/danger_settings.yaml", DangerSettingsDefinition, "danger_settings", required=False),  # town defence step A: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.decision_settings", "strategy/decision_settings.yaml", DecisionSettingsDefinition, "decision_settings", required=False),  # scored brain slice 1: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.ask_settings", "strategy/ask_settings.yaml", AskSettingsDefinition, "ask_settings", required=False),  # F2: a one-record family, so its value is in the catalog fingerprint
    ContentFamilySpec("strategy.blocker_settings", "strategy/blocker_settings.yaml", BlockerSettingsDefinition, "blocker_settings", required=False),  # F2: a one-record family, so its value is in the catalog fingerprint
    ContentFamilySpec("strategy.guild_settings", "strategy/guild_settings.yaml", GuildSettingsDefinition, "guild_settings", required=False),  # item 8 JOIN: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.quest_templates", "strategy/quest_templates.yaml", QuestTemplateDefinition, "quest_templates", required=False),
    ContentFamilySpec("strategy.interruption_settings", "strategy/interruption_settings.yaml", InterruptionSettingsDefinition, "interruption_settings", required=False),  # a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.activity_settings", "strategy/activity_settings.yaml", ActivitySettingsDefinition, "activity_settings", required=False),  # a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("strategy.engagement_settings", "strategy/engagement_settings.yaml", EngagementSettingsDefinition, "engagement_settings", required=False),  # PERC-02b: a one-record family, so its value is in the catalog fingerprint
    ContentFamilySpec("strategy.coin_settings", "strategy/coin_settings.yaml", CoinSettingsDefinition, "coin_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("strategy.errand_settings", "strategy/errand_settings.yaml", ErrandSettingsDefinition, "errand_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("strategy.curiosity_settings", "strategy/curiosity_settings.yaml", CuriositySettingsDefinition, "curiosity_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("strategy.gear_settings", "strategy/gear_settings.yaml", GearSettingsDefinition, "gear_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("strategy.strength_settings", "strategy/strength_settings.yaml", StrengthSettingsDefinition, "strength_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("social.creature_card_settings", "social/creature_card_settings.yaml", CreatureCardSettingsDefinition, "creature_card_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("living.own_land","living/own_land.yaml", OwnLandSettingsDefinition, "own_land_settings", required=False),  # one record, in the catalog fingerprint
    ContentFamilySpec("perception.perception_settings", "perception/perception_settings.yaml", PerceptionSettingsDefinition, "perception_settings", required=False),  # PERC 3a: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("progression.progression_settings", "progression/progression_settings.yaml", ProgressionSettingsDefinition, "progression_settings", required=False),  # levelling step 1: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("progression.attribute_uses", "progression/attribute_uses.yaml", AttributeUsesDefinition, "attribute_uses", required=False),  # what a point gives, one record of rows; in the catalog fingerprint
    ContentFamilySpec("combat.blow_settings", "combat/blow_settings.yaml", BlowSettingsDefinition, "blow_settings", required=False),  # the numbers of a blow, one record; in the catalog fingerprint
    ContentFamilySpec("progression.skills", "progression/skills.yaml", SkillDefinition, "skills", required=False),  # one row per skill; in the catalog fingerprint
    ContentFamilySpec("actions.action_rows", "actions/action_rows.yaml", ActionRowDefinition, "action_rows", required=False),  # one row per action; in the catalog fingerprint
    ContentFamilySpec("actions.action_settings", "actions/action_settings.yaml", ActionSettingsDefinition, "action_settings", required=False),  # what the rows share, one record; in the catalog fingerprint
    ContentFamilySpec("strategy.navigation_experience_settings", "strategy/navigation_experience_settings.yaml", NavigationExperienceSettingsDefinition, "navigation_experience_settings", required=False),  # the #996 rework: a one-record family, so its values are in the catalog fingerprint
    ContentFamilySpec("spawn_tables", "spawn_tables.yaml", SpawnTableDefinition, "spawn_tables", required=False,
                      schema_version_map={"spawntabledefinition.v1": SpawnTableDefinition, "classtable.v1": ClassTableDefinition}),

    # 7. Compatibility
    ContentFamilySpec("compatibility.legacy_enemy_projection", "compatibility/legacy_enemy_projection.yaml", LegacyEnemyProjectionDefinition, "legacy_enemy_projections", required=False, state_policy="compatibility"),
]


from src.content.paths import ContentPathConfig
from src.core.species import SenseProfileError


def _schema_error_text(family: str, item: dict, err: Exception) -> str:
    """The schema error to record for a rejected record. Three omissions raise a typed error naming the record instead, because recording one would silently drop it: a species declaring ``sense_profile: null``
    (``SenseProfileError``, PERC-02a; a later lookup would die with a bare ``KeyError``), a species with no usable ``walk_ticks`` (``WalkTicksError``; missing, null, zero or below, or no number) and an entity archetype with no ``defend_weight``
    (``DefendWeightError``). A wrong name or number of the attribute table stops every load (``AttributeUsesError``, naming the file and the row)."""
    if family.startswith("actions."):
        path = ACTION_ROWS_FILE if family == "actions.action_rows" else ACTION_SETTINGS_FILE
        raise ActionContentError(action_error_text(path, item, err)) from err
    if family == "strategy.interruption_settings":
        raise InterruptionSettingsError(f"data/content/strategy/interruption_settings.yaml: {err}") from err
    if family == "progression.attribute_uses":
        raise AttributeUsesError(attribute_uses_error_text(item, err)) from err
    if family == "combat.blow_settings":
        raise BlowSettingsError(f"{BLOW_SETTINGS_FILE}: {err}") from err
    if family == "living.species" and "sense_profile" in item and item["sense_profile"] is None:
        raise SenseProfileError(f"species {item.get('id')!r} declares no sense profile (sense_profile: null)") from err
    if family == "living.species" and isinstance(err, ValidationError) and any(e["loc"][:1] == ("walk_ticks",) for e in err.errors()):
        raise WalkTicksError(f"species {item.get('id')!r} declares no usable walk_ticks (ticks it takes to walk one plain tile, above 0): {item.get('walk_ticks')!r}") from err
    if family == "entities.entity_archetypes" and item.get("defend_weight") is None:
        raise DefendWeightError(f"entity archetype {item.get('id')!r} declares no defend_weight (write 0.0 for one that never answers)") from err
    return str(err)


from src.content.sense_resolution import species_sense_profile

# Directories inside data/content/ that are managed by loaders other than CatalogRepository
# (WorldModuleRepository, ScenarioLabOrchestrator). Files in these
# directories must not be reported as "ignored" by strict mode.
NON_CATALOG_DIRS: frozenset = frozenset({"world_modules", "simulation_scenarios"})

# Individual YAML files that are DESIGN_ONLY (schema=None in content_usage_matrix.md) and are
# intentionally not validated by CatalogRepository. These are human/tooling reference files,
# not runtime catalog records. Paths are relative to data/content/.
NON_CATALOG_FILES: frozenset = frozenset({
    "compatibility/migration_map.yaml",
    "packs/swamp_border_pack.yaml",
    "packs/frontier_extended_pack.yaml",
    # Real gameplay-tuning data read directly by src/worldbuilding/compiler.py, not a
    # CatalogRepository content family (no per-record schema needed for a small bias/threshold
    # table). TCK-20260809-COMBAT-PERSONALITY-RACE-CORRELATION / COMBAT-ACTIONSTYLE-WIRING.
    "social/personality_bias.yaml",
})


def check_reproduction_profiles(repo: "CatalogRepository") -> None:
    """Births are only for kinds that eat (owner B2): refuse, typed, a profile that is missing or sits on a species whose need profile declares no hunger, and a newborn_archetype that is missing, unknown or another species'."""
    for profile_id, profile in repo.reproduction_profiles.items():
        _check_gestation_and_litter(profile_id, profile)
    for species_id, species in repo.species.items():
        declared_profile = species.reproduction_profile
        if declared_profile is None:
            if species.newborn_archetype is not None:
                raise ReproductionProfileError(f"species {species_id!r} declares newborn_archetype {species.newborn_archetype!r} but no reproduction_profile")
            continue
        if declared_profile not in repo.reproduction_profiles:
            raise ReproductionProfileError(f"species {species_id!r} names reproduction profile {declared_profile!r}, which is not declared")
        need_profile = repo.need_profiles.get(species.need_profile)
        if need_profile is not None and need_profile.needs.get("hunger") == "none":
            raise ReproductionProfileError(f"species {species_id!r} declares reproduction profile {declared_profile!r} but its need profile {species.need_profile!r} has hunger 'none': a kind that does not eat has no births")
        _check_newborn_archetype(repo, species_id, species)
    _check_newborn_roles(repo)


def _check_action_rows(repo: "CatalogRepository") -> None:
    """The action rows that data and code name can be used. Skipped for a catalog with no action rows."""
    if not repo.action_rows:
        return
    _check_harvest_actions(repo)
    _check_rows_the_code_names(repo)


def _check_harvest_actions(repo: "CatalogRepository") -> None:
    """A resource row, and the shared default, name a gathering row that exists; an unknown name stops the load."""
    named = [(f"resource {res_id!r}", res.harvest_action) for res_id, res in repo.resources.items() if res.harvest_action is not None]
    named += [(f"record {key!r}", record.default_harvest_action) for key, record in repo.action_settings.items()]
    for where, action_id in named:
        row = repo.action_rows.get(action_id)
        if row is None or row.sort != "take":
            raise ActionContentError(f"{ACTION_ROWS_FILE}: {where} names {action_id!r}, which is no row of sort 'take'")


def _check_rows_the_code_names(repo: "CatalogRepository") -> None:
    """Every row the code names exists, has the sort the code expects and states its own length."""
    for action_id, sort in ROWS_THE_CODE_NAMES.items():
        row = repo.action_rows.get(action_id)
        if row is None or row.sort != sort:
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r} is named by the code and must be a row of sort {sort!r}")
        if row.ticks == FROM_TARGET:
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r}: ticks must be a number, the code has no length to give it")


def _check_newborn_roles(repo: "CatalogRepository") -> None:
    """An archetype whose species breeds declares `newborn_role` (MONSTER or CITIZEN; the schema refuses a job role): a mother's child is born with it, read from the archetype and never from her role name."""
    for archetype_id, archetype in repo.entity_archetypes.items():
        species = repo.species.get(archetype.species)
        if species is not None and species.reproduction_profile is not None and archetype.newborn_role is None:
            raise ReproductionProfileError(
                f"archetype {archetype_id!r} has species {archetype.species!r}, which breeds, but declares no newborn_role (MONSTER or CITIZEN)")


def check_life_stages(repo: "CatalogRepository") -> None:
    """Refuse, typed: stages out of order (adult < old < death), a species with a reproduction profile and no life stages, or a pregnancy not shorter than its childhood."""
    for species_id, species in repo.species.items():
        stages = species.life_stages
        if stages is not None and not stages.adult < stages.old < stages.death:
            raise LifeStagesError(f"species {species_id!r} life_stages need adult < old < death, not {stages.adult}, {stages.old}, {stages.death}")
        if species.reproduction_profile is None:
            continue
        if stages is None:
            raise LifeStagesError(f"species {species_id!r} has births but declares no life_stages")
        gestation = repo.reproduction_profiles[species.reproduction_profile].gestation_ticks
        if gestation >= stages.adult * TICKS_PER_DAY:
            raise LifeStagesError(f"species {species_id!r}: pregnancy ({gestation} ticks) is not shorter than childhood ({stages.adult} days)")


def check_species_declarations(repo: "CatalogRepository") -> None:
    """The cross-file refusals on what a species declares, in load order."""
    check_reproduction_profiles(repo)
    check_life_stages(repo)
    check_risen_profiles(repo)
    check_hunt_targets(repo)
    check_skill_unlocks(repo)
    check_skill_elements(repo.skills, repo.elements)
    check_kind_words(repo)
    check_points_a_level(repo)


def check_kind_words(repo: "CatalogRepository") -> None:
    """A species row names its tendencies by the foundation attributes, so the level-up choice may read an open attribute under no other name."""
    for settings in repo.progression_settings.values():
        choice = settings.level_up_choice
        for attribute in choice.open_attributes:
            word = choice.kind_word.get(attribute, attribute)
            if word not in repo.attributes:
                raise KindWordError(f"the kind's word for {attribute!r} is read as {word!r}, which foundation/attributes.yaml does not declare")


def check_skill_unlocks(repo: "CatalogRepository") -> None:
    """A level unlock teaches a declared skill: a body never learns an id that has no row. A missing skills file shows up here."""
    for settings in repo.progression_settings.values():
        for level, skill_ids in settings.skill_unlocks.items():
            for skill_id in skill_ids:
                if skill_id not in repo.skills:
                    raise SkillUnlockError(f"the level {level} unlock names skill {skill_id!r}, for which progression/skills.yaml has no valid row")
    if repo.skills:
        _check_class_skills(repo)
        _check_skill_requirements(repo)


def _check_class_skills(repo: "CatalogRepository") -> None:
    for class_id, definition in CLASS_REGISTRY.items():
        for skill_id in definition.starting_skills:
            if skill_id not in repo.skills:
                raise SkillUnlockError(f"class {class_id!r} starts with skill {skill_id!r}, for which progression/skills.yaml has no valid row")


def _check_skill_requirements(repo: "CatalogRepository") -> None:
    """A requirement names a declared trait (or a body part of a body model or species), attribute or other skill."""
    traits = set(repo.traits)
    for body_model in repo.body_models.values():
        traits.update(body_model.traits)
    for species in repo.species.values():
        traits.update(species.natural_traits)
    declared = {"trait": traits, "attribute": set(ATTRIBUTE_NAMES), "skill": set(repo.skills), "wits": set(PROPERTY_BANDS)}
    for row_id, row in repo.skills.items():
        for need in row.requires:
            _check_requirement(row_id, need, declared)
    _check_skill_rings(repo)


def _check_skill_rings(repo: "CatalogRepository") -> None:
    """Skills that wait for each other can never be learned: take out every skill whose earlier skills are out already; what stays is a ring."""
    earlier = {row_id: {need.skill for need in row.requires if need.skill is not None} for row_id, row in repo.skills.items()}
    while free := {row_id for row_id, skills in earlier.items() if not skills & set(earlier)}:
        earlier = {row_id: skills for row_id, skills in earlier.items() if row_id not in free}
    if earlier:
        raise SkillUnlockError(f"progression/skills.yaml: skills {sorted(earlier)} require each other, so none can be learned")


def _check_requirement(row_id: str, need: BaseModel, declared: Dict[str, set]) -> None:
    word, value = next((word, value) for word, value in need if value is not None and word != "at_least")
    if word == "skill" and value == row_id:
        raise SkillUnlockError(f"progression/skills.yaml: skill {row_id!r} requires itself")
    if value not in declared[word]:
        raise SkillUnlockError(f"progression/skills.yaml: skill {row_id!r} requires {word} {value!r}, which no content declares")


def check_points_a_level(repo: "CatalogRepository") -> None:
    """A kind's ``points_a_level`` must leave points to place: more than the gains of the attributes that are not open to choice."""
    record = repo.progression_settings.get(PROGRESSION_SETTINGS_ID)
    if record is None:
        return
    fixed = sum(gain for attribute, gain in record.attribute_gain_per_level.items() if attribute not in record.level_up_choice.open_attributes)
    for species_id, species in repo.species.items():
        if species.points_a_level is not None and species.points_a_level <= fixed:
            raise ProgressionSettingsError(
                f"data/content/living/species.yaml: species {species_id!r} points_a_level {species.points_a_level} leaves nothing to place; it must be at least {fixed + 1}")


def check_hunt_targets(repo: "CatalogRepository") -> None:
    """A hunt is of a declared species: a quest template with an unknown ``target_kind`` could never be completed."""
    for template_id, template in repo.quest_templates.items():
        if template.target_kind is not None and template.target_kind not in repo.species:
            raise QuestTemplateError(f"quest template {template_id!r} names species {template.target_kind!r}, which is not declared")


def check_risen_profiles(repo: "CatalogRepository") -> None:
    """Risen is for kinds that do not eat or breed: refuse, typed, a profile that is missing, names an undeclared source species or archetype, sits on a kind that has hunger or a reproduction profile, or whose archetype belongs to another species."""
    for species_id, species in repo.species.items():
        if species.risen_profile is None:
            continue
        profile = repo.risen_profiles.get(species.risen_profile)
        if profile is None:
            raise RisenProfileError(f"species {species_id!r} names risen profile {species.risen_profile!r}, which is not declared")
        _check_risen_kind(repo, species_id, species)
        _check_risen_profile(repo, species.risen_profile, profile, species_id)


def _check_risen_kind(repo: "CatalogRepository", species_id: str, species: SpeciesDefinition) -> None:
    if species.reproduction_profile is not None:
        raise RisenProfileError(f"species {species_id!r} declares both a risen profile and a reproduction profile: one origin per species in M1")
    need_profile = repo.need_profiles.get(species.need_profile)
    if need_profile is not None and need_profile.needs.get("hunger") != "none":
        raise RisenProfileError(f"species {species_id!r} declares risen profile {species.risen_profile!r} but its need profile {species.need_profile!r} has hunger: risen is for kinds that do not eat")


def _check_risen_profile(repo: "CatalogRepository", profile_id: str, profile: RisenProfileDefinition, species_id: str) -> None:
    for source in profile.source_species:
        if source not in repo.species:
            raise RisenProfileError(f"risen profile {profile_id!r} names source species {source!r}, which is not declared")
    archetype = repo.entity_archetypes.get(profile.risen_archetype)
    if archetype is None:
        raise RisenProfileError(f"risen profile {profile_id!r} names risen_archetype {profile.risen_archetype!r}, which is not declared")
    if archetype.species != species_id:
        raise RisenProfileError(f"risen profile {profile_id!r} names risen_archetype {profile.risen_archetype!r}, which belongs to species {archetype.species!r}, not {species_id!r}")


def _check_gestation_and_litter(profile_id: str, profile: "ReproductionProfileDefinition") -> None:
    """A gestation that is not a positive multiple of the births check interval would give a birth tick no check visits; a litter table must be non-empty with sizes >= 1 and weights > 0."""
    if profile.gestation_ticks <= 0 or profile.gestation_ticks % BIRTH_CHECK_INTERVAL_TICKS != 0:
        raise ReproductionProfileError(
            f"reproduction profile {profile_id!r} declares gestation_ticks {profile.gestation_ticks}, which is not a positive multiple of {BIRTH_CHECK_INTERVAL_TICKS}")
    if (profile.mate_gate == "bond") != (profile.min_mutual_sentiment is not None):
        raise ReproductionProfileError(f"reproduction profile {profile_id!r}: mate_gate {profile.mate_gate!r} and min_mutual_sentiment {profile.min_mutual_sentiment!r} disagree (bond needs it, none has none)")
    if not profile.litter_weights:
        raise ReproductionProfileError(f"reproduction profile {profile_id!r} declares an empty litter_weights table")
    for size, weight in profile.litter_weights.items():
        if size < 1 or not weight > 0:
            raise ReproductionProfileError(f"reproduction profile {profile_id!r} litter_weights entry {size}: {weight} needs a size >= 1 and a weight > 0")


def _check_newborn_archetype(repo: "CatalogRepository", species_id: str, species: SpeciesDefinition) -> None:
    archetype_id = species.newborn_archetype
    if archetype_id is None:
        raise ReproductionProfileError(f"species {species_id!r} declares a reproduction profile but no newborn_archetype")
    archetype = repo.entity_archetypes.get(archetype_id)
    if archetype is None:
        raise ReproductionProfileError(f"species {species_id!r} names newborn_archetype {archetype_id!r}, which is not declared")
    if archetype.species != species_id:
        raise ReproductionProfileError(f"species {species_id!r} names newborn_archetype {archetype_id!r}, which belongs to species {archetype.species!r}")
    species_sense_profile(repo, species_id)  # PERC-02: a species that bears newborns resolves a usable sense profile at load (SenseProfileError), before tick 0 in every process


def check_sense_profiles(repo: "CatalogRepository") -> None:
    """Every species in content resolves a usable sense profile (``SenseProfileError`` naming it), so a mid-run spawn never meets a broken species first (PERC-02).

    A build gate, not part of ``load_all``: a catalog with a broken species must still load for ``CatalogValidator`` to report it."""
    for species_id in repo.species:
        species_sense_profile(repo, species_id)


class CatalogRepository(ProfileLookups):
    """
    Thread-safe repository loader that coordinates static catalog schema configuration loading
    from data/content/**/*.yaml. Exposes clean lookup operations.
    """

    def __init__(self, content_dir: Optional[str] = None):
        self.content_dir = content_dir or ContentPathConfig().content_root
        
        # In-memory indices
        # Foundational
        self.materials: Dict[str, MaterialDefinition] = {}
        self.traits: Dict[str, TraitDefinition] = {}
        self.themes: Dict[str, ThemeDefinition] = {}
        self.relationship_axes: Dict[str, RelationshipAxisDefinition] = {}
        self.attributes: Dict[str, AttributeDefinition] = {}
        self.elements: Dict[str, ElementDefinition] = {}
        
        # Living Profiles
        self.species: Dict[str, SpeciesDefinition] = {}
        self.need_profiles: Dict[str, NeedProfileDefinition] = {}
        self.reproduction_profiles: Dict[str, ReproductionProfileDefinition] = {}
        self.risen_profiles: Dict[str, RisenProfileDefinition] = {}
        self.sense_profiles: Dict[str, SenseProfileDefinition] = {}
        self.body_models: Dict[str, BodyModelDefinition] = {}
        self.drive_profiles: Dict[str, DriveProfileDefinition] = {}
        self.cognition_profiles: Dict[str, CognitionProfileDefinition] = {}
        
        # Entity Profiles
        self.stats_profiles: Dict[str, StatsProfileDefinition] = {}
        self.combat_profiles: Dict[str, CombatProfileDefinition] = {}
        self.inventory_profiles: Dict[str, InventoryProfileDefinition] = {}
        self.skill_profiles: Dict[str, SkillProfileDefinition] = {}
        self.populations: Dict[str, PopulationRecipeDefinition] = {}
        self.entity_archetypes: Dict[str, EntityArchetypeDefinition] = {}
        
        # Social & Factions
        self.roles: Dict[str, RoleDefinition] = {}
        self.factions: Dict[str, FactionDefinition] = {}
        self.perspectives: Dict[str, PerspectiveDefinition] = {}
        self.faction_relationships: Dict[str, FactionRelationshipDefinition] = {}
        self.species_relations: Dict[str, SpeciesRelationRecord] = {}

        # World
        self.buildings: Dict[str, BuildingDefinition] = {}
        self.terrain: Dict[str, TerrainDefinition] = {}
        self.services: Dict[str, ServiceProfileDefinition] = {}
        self.regions: Dict[str, RuntimeRegionDefinition] = {}
        self.recipes: Dict[str, RecipeDefinition] = {}
        self.resources: Dict[str, ResourceDefinition] = {}
        self.items: Dict[str, ItemDefinition] = {}
        self.biomes: Dict[str, BiomeDefinition] = {}
        self.ecologies: Dict[str, EcologyDefinition] = {}
        
        # Legacy Spawns/Defaults
        self.spawn_tables: Dict[str, SpawnTableDefinition] = {}
        self.class_tables: Dict[str, ClassTableDefinition] = {}
        self.defaults: Dict[str, DefaultCompileProfile] = {}
        self._init_settings_indices()
        
        # Compatibility Projection
        self.legacy_enemy_projections: Dict[str, LegacyEnemyProjectionDefinition] = {}
        
        # Raw parsed structures for diagnostic/validation tracking
        self.raw_data: Dict[str, List[Dict[str, Any]]] = {}
        self._fingerprint: str = ""
        self._version: str = "2.0.0"
        self.last_report: Optional[CatalogLoadReport] = None

    def _init_settings_indices(self) -> None:
        """The indices of the one-record settings families (values that move a run, kept in data)."""
        self.ask_settings: Dict[str, AskSettingsDefinition] = {}
        self.blocker_settings: Dict[str, BlockerSettingsDefinition] = {}
        self.guild_settings: Dict[str, GuildSettingsDefinition] = {}
        self.quest_templates: Dict[str, QuestTemplateDefinition] = {}
        self.navigation_experience_settings: Dict[str, NavigationExperienceSettingsDefinition] = {}
        self.engagement_settings: Dict[str, EngagementSettingsDefinition] = {}
        self.activity_settings: Dict[str, ActivitySettingsDefinition] = {}
        self.interruption_settings: Dict[str, InterruptionSettingsDefinition] = {}
        self.own_land_settings: Dict[str, OwnLandSettingsDefinition] = {}
        self.coin_settings: Dict[str, CoinSettingsDefinition] = {}
        self.errand_settings: Dict[str, ErrandSettingsDefinition] = {}
        self.curiosity_settings: Dict[str, CuriositySettingsDefinition] = {}
        self.gear_settings: Dict[str, GearSettingsDefinition] = {}
        self.strength_settings: Dict[str, StrengthSettingsDefinition] = {}
        self.creature_card_settings: Dict[str, CreatureCardSettingsDefinition] = {}
        self.perception_settings: Dict[str, PerceptionSettingsDefinition] = {}
        self.progression_settings: Dict[str, ProgressionSettingsDefinition] = {}
        self.attribute_uses: Dict[str, AttributeUsesDefinition] = {}
        self.blow_settings: Dict[str, BlowSettingsDefinition] = {}
        self.action_rows: Dict[str, ActionRowDefinition] = {}
        self.action_settings: Dict[str, ActionSettingsDefinition] = {}
        self.wayround_settings: Dict[str, WayroundSettingsDefinition] = {}
        self.pursuit_settings: Dict[str, PursuitSettingsDefinition] = {}
        self.walking_settings: Dict[str, WalkingSettingsDefinition] = {}
        self.item_sort_weights: Dict[str, ItemSortWeightsDefinition] = {}
        self.body_states: Dict[str, BodyStateDefinition] = {}
        self.skills: Dict[str, SkillDefinition] = {}
        self.recover_settings: Dict[str, RecoverSettingsDefinition] = {}
        self.power_settings: Dict[str, PowerSettingsDefinition] = {}
        self.hazard_settings: Dict[str, HazardSettingsDefinition] = {}
        self.upkeep_settings: Dict[str, UpkeepSettingsDefinition] = {}
        self.danger_settings: Dict[str, DangerSettingsDefinition] = {}
        self.decision_settings: Dict[str, DecisionSettingsDefinition] = {}

    def _yaml_rel_paths(self) -> Iterator[str]:
        """The yaml files under the content directory, as paths relative to it with forward slashes."""
        if os.path.exists(self.content_dir):
            for root, _, files in os.walk(self.content_dir):
                for file in files:
                    if file.endswith((".yaml", ".yml")):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, self.content_dir)
                        rel_path = rel_path.replace(os.sep, "/")
                        yield rel_path

    def _find_ignored_files(self) -> List[str]:
        """The yaml files under the content directory that no family registers and no non-catalog list excuses."""
        ignored_files: List[str] = []
        registered_paths = {spec.path for spec in CANONICAL_FAMILIES}
        for rel_path in self._yaml_rel_paths():
            if rel_path.split("/")[0] in NON_CATALOG_DIRS:
                continue
            if rel_path in NON_CATALOG_FILES:
                continue
            if rel_path not in registered_paths:
                ignored_files.append(rel_path)
        return ignored_files

    def load_all(self, strict: bool = False) -> CatalogLoadReport:
        """Loads and parses all files under the content directory into structured indices based on CANONICAL_FAMILIES."""
        # WORLD-CAT-004: content must be fully loaded before any simulation tick begins.
        if getattr(_tick_context_active, "active", False):
            raise ContentHotPathViolation(
                "CatalogRepository.load_all() called while a kernel tick is active. "
                "Ensure ContentWarmupService.warmup() is called during kernel __init__ "
                "before the first tick_once() invocation."
            )
        # Check duplicate paths in specs
        seen_paths = set()
        for spec in CANONICAL_FAMILIES:
            if spec.path in seen_paths:
                if strict:
                    raise ValueError(f"Duplicate family path detected: {spec.path}")
            seen_paths.add(spec.path)

        loaded_families: List[str] = []
        loaded_files: List[str] = []
        record_counts: Dict[str, int] = {}
        missing_required_files: List[str] = []
        missing_optional_files: List[str] = []
        duplicate_ids: List[str] = []
        schema_errors: Dict[str, Any] = {}

        # Reset raw_data
        self.raw_data = {}

        for spec in CANONICAL_FAMILIES:
            filepath = os.path.join(self.content_dir, spec.path)
            if not os.path.exists(filepath):
                if spec.required:
                    missing_required_files.append(spec.path)
                else:
                    missing_optional_files.append(spec.path)
                setattr(self, spec.repository_index, {})
                record_counts[spec.family] = 0
                continue

            loaded_families.append(spec.family)
            loaded_files.append(spec.path)

            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
            except Exception as e:
                schema_errors[spec.path] = str(e)
                setattr(self, spec.repository_index, {})
                record_counts[spec.family] = 0
                self.raw_data[spec.path] = []
                continue

            if not data:
                setattr(self, spec.repository_index, {})
                record_counts[spec.family] = 0
                self.raw_data[spec.path] = []
                continue

            items: List[Any] = []
            format_error = False
            if isinstance(data, dict):
                items = data.get("items", []) or list(data.values())
            elif isinstance(data, list):
                items = data
            else:
                format_error = True
                err_msg = f"Catalog file {spec.path} must contain a list or map of definitions"
                schema_errors[spec.path] = err_msg
                setattr(self, spec.repository_index, {})
                record_counts[spec.family] = 0
                self.raw_data[spec.path] = []

            if not format_error:
                self.raw_data[spec.path] = items
                results = {}
                for item in items:
                    if not isinstance(item, dict) or "id" not in item:
                        err_msg = f"Definition in {spec.path} is malformed or missing 'id'"
                        schema_errors[spec.path] = err_msg
                        continue

                    def_id = item["id"]
                    if def_id in results:
                        duplicate_ids.append(def_id)
                        continue

                    try:
                        if spec.schema_version_map and "schema_version" in item:
                            item_schema = spec.schema_version_map.get(item["schema_version"], spec.schema)
                        else:
                            item_schema = spec.schema
                        validated = item_schema(**item)
                        results[def_id] = validated
                    except Exception as e:
                        schema_errors[spec.path] = _schema_error_text(spec.family, item, e)
                        continue

                # When schema_version_map is active, route records to secondary indices by type
                if spec.schema_version_map:
                    primary_results = {}
                    secondary_buckets: Dict[str, Dict[str, BaseModel]] = {}
                    for schema_cls in spec.schema_version_map.values():
                        if schema_cls is not spec.schema:
                            # Derive secondary index name: class name lowercased, strip "Definition", pluralise
                            idx_name = schema_cls.__name__.lower().replace("definition", "") + "s"
                            secondary_buckets[idx_name] = {}
                    for rec_id, obj in results.items():
                        if isinstance(obj, spec.schema):
                            primary_results[rec_id] = obj
                        else:
                            idx_name = type(obj).__name__.lower().replace("definition", "") + "s"
                            secondary_buckets.setdefault(idx_name, {})[rec_id] = obj
                    setattr(self, spec.repository_index, primary_results)
                    for idx_name, bucket in secondary_buckets.items():
                        if hasattr(self, idx_name):
                            setattr(self, idx_name, bucket)
                else:
                    setattr(self, spec.repository_index, results)
                record_counts[spec.family] = len(results)

        if strict:  # before the cross-checks below: they would report a family that did not load as an undeclared reference, and hide the file
            if missing_required_files:
                raise ValueError(f"Missing required catalog files: {missing_required_files}")
            if schema_errors:
                raise ValueError(f"Schema validation errors found: {schema_errors}")

        check_species_declarations(self)

        # Detect ignored files
        ignored_files = self._find_ignored_files()

        _check_action_rows(self)  # before the content fingerprint
        self._compute_fingerprint()

        empty_required_families = []
        for spec in CANONICAL_FAMILIES:
            if spec.required and record_counts.get(spec.family, 0) == 0:
                empty_required_families.append(spec.family)

        report = CatalogLoadReport(
            loaded_families=loaded_families,
            loaded_files=loaded_files,
            record_counts=record_counts,
            missing_required_files=missing_required_files,
            missing_optional_files=missing_optional_files,
            ignored_files=sorted(ignored_files),
            duplicate_ids=duplicate_ids,
            schema_errors=schema_errors,
            fingerprint=self.fingerprint
        )
        self.last_report = report

        # Strict checks
        if strict:
            if duplicate_ids:
                raise ValueError(f"Duplicate IDs detected: {duplicate_ids}")
            if ignored_files:
                raise ValueError(f"Ignored active YAML files found in repository: {ignored_files}")
            if empty_required_families:
                raise ValueError(f"Empty required active families found: {empty_required_families}")

        return report

    def _compute_fingerprint(self) -> None:
        """Deterministically generates a hash signature of the active catalog repository data."""
        sha = hashlib.sha256()
        for filename in sorted(self.raw_data.keys()):
            sha.update(filename.encode("utf-8"))
            items = self.raw_data[filename]
            # Convert dict keys deterministically to string representations
            serialized = str(sorted(str(sorted(d.items())) for d in items if isinstance(d, dict)))
            sha.update(serialized.encode("utf-8"))
        self._fingerprint = sha.hexdigest()

    # Read-only Lookup API
    def get_material(self, def_id: str) -> Optional[MaterialDefinition]:
        return self.materials.get(def_id)

    def get_trait(self, def_id: str) -> Optional[TraitDefinition]:
        return self.traits.get(def_id)

    def get_theme(self, def_id: str) -> Optional[ThemeDefinition]:
        return self.themes.get(def_id)

    def get_relationship_axis(self, def_id: str) -> Optional[RelationshipAxisDefinition]:
        return self.relationship_axes.get(def_id)

    def get_attribute(self, def_id: str) -> Optional[AttributeDefinition]:
        return self.attributes.get(def_id)

    def get_element(self, def_id: str) -> Optional[ElementDefinition]:
        return self.elements.get(def_id)

    def get_species(self, def_id: str) -> Optional[SpeciesDefinition]:
        return self.species.get(def_id)

    def get_body_model(self, def_id: str) -> Optional[BodyModelDefinition]:
        return self.body_models.get(def_id)

    def get_population_recipe(self, def_id: str) -> Optional[PopulationRecipeDefinition]:
        return self.populations.get(def_id)

    def get_entity_archetype(self, def_id: str) -> Optional[EntityArchetypeDefinition]:
        return self.entity_archetypes.get(def_id)

    def get_role(self, def_id: str) -> Optional[RoleDefinition]:
        return self.roles.get(def_id)

    def get_faction(self, def_id: str) -> Optional[FactionDefinition]:
        return self.factions.get(def_id)

    def get_perspective(self, def_id: str) -> Optional[PerspectiveDefinition]:
        return self.perspectives.get(def_id)

    def get_faction_relationship(self, def_id: str) -> Optional[FactionRelationshipDefinition]:
        return self.faction_relationships.get(def_id)

    def get_species_relationship(self, def_id: str) -> Optional[SpeciesRelationRecord]:
        return self.species_relations.get(def_id)

    def get_building(self, def_id: str) -> Optional[BuildingDefinition]:
        return self.buildings.get(def_id)

    def get_terrain(self, def_id: str) -> Optional[TerrainDefinition]:
        return self.terrain.get(def_id)

    def get_service_profile(self, def_id: str) -> Optional[ServiceProfileDefinition]:
        return self.services.get(def_id)

    def get_region(self, def_id: str) -> Optional[RuntimeRegionDefinition]:
        return self.regions.get(def_id)

    def get_recipe(self, def_id: str) -> Optional[RecipeDefinition]:
        return self.recipes.get(def_id)

    def get_resource(self, def_id: str) -> Optional[ResourceDefinition]:
        return self.resources.get(def_id)

    def get_item(self, def_id: str) -> Optional[ItemDefinition]:
        return self.items.get(def_id)

    def get_biome(self, def_id: str) -> Optional[BiomeDefinition]:
        return self.biomes.get(def_id)

    def get_ecology(self, def_id: str) -> Optional[EcologyDefinition]:
        return self.ecologies.get(def_id)

    def get_spawn_table(self, def_id: str) -> Optional[SpawnTableDefinition]:
        return self.spawn_tables.get(def_id)

    def get_class_table(self, def_id: str) -> Optional[ClassTableDefinition]:
        return self.class_tables.get(def_id)

    def get_default_profile(self, def_id: str) -> Optional[DefaultCompileProfile]:
        return self.defaults.get(def_id)

    def get_legacy_enemy_projection(self, def_id: str) -> Optional[LegacyEnemyProjectionDefinition]:
        return self.legacy_enemy_projections.get(def_id)

    # Repository Metadata Queries
    def _registries_by_kind(self) -> Dict[str, Dict[str, Any]]:
        """Every definition registry by its content-kind name: the one table the id and the deprecation queries read."""
        return {
            "material": self.materials,
            "trait": self.traits,
            "theme": self.themes,
            "relationship_axis": self.relationship_axes,
            "attribute": self.attributes,
            "element": self.elements,
            "species": self.species,
            "need_profile": self.need_profiles,
            "reproduction_profile": self.reproduction_profiles,
            "risen_profile": self.risen_profiles,
            "sense_profile": self.sense_profiles,
            "body_model": self.body_models,
            "drive_profile": self.drive_profiles,
            "cognition_profile": self.cognition_profiles,
            "stats_profile": self.stats_profiles,
            "combat_profile": self.combat_profiles,
            "inventory_profile": self.inventory_profiles,
            "skill_profile": self.skill_profiles,
            "population": self.populations,
            "entity_archetype": self.entity_archetypes,
            "role": self.roles,
            "faction": self.factions,
            "perspective": self.perspectives,
            "faction_relationship": self.faction_relationships,
            "building": self.buildings,
            "terrain": self.terrain,
            "service_profile": self.services,
            "region": self.regions,
            "recipe": self.recipes,
            "resource": self.resources,
            "item": self.items,
            "biome": self.biomes,
            "ecology": self.ecologies,
            "spawn_table": self.spawn_tables,
            "class_table": self.class_tables,
            "defaults": self.defaults,
            "ask_settings": self.ask_settings,
            "blocker_settings": self.blocker_settings,
            "guild_settings": self.guild_settings,
            "quest_templates": self.quest_templates,
            "navigation_experience_settings": self.navigation_experience_settings,
            "engagement_settings": self.engagement_settings,
            "activity_settings": self.activity_settings,
            "interruption_settings": self.interruption_settings,
            "own_land_settings": self.own_land_settings,
            "coin_settings": self.coin_settings,
            "errand_settings": self.errand_settings,
            "curiosity_settings": self.curiosity_settings,
            "gear_settings": self.gear_settings,
            "strength_settings": self.strength_settings,
            "creature_card_settings": self.creature_card_settings,
            "perception_settings": self.perception_settings,
            "progression_settings": self.progression_settings,
            "attribute_uses": self.attribute_uses,
            "blow_settings": self.blow_settings,
            "action_rows": self.action_rows, "action_settings": self.action_settings,
            "wayround_settings": self.wayround_settings,
            "pursuit_settings": self.pursuit_settings,
            "body_states": self.body_states,
            "skills": self.skills,
            "recover_settings": self.recover_settings,
            "power_settings": self.power_settings,
            "hazard_settings": self.hazard_settings,
            "upkeep_settings": self.upkeep_settings,
            "danger_settings": self.danger_settings,
            "decision_settings": self.decision_settings,
            "legacy_enemy_projection": self.legacy_enemy_projections,
        }

    def get_all_ids_by_type(self, type_name: str) -> List[str]:
        return list(self._registries_by_kind().get(type_name.lower(), {}).keys())

    def get_deprecated_ids(self) -> Dict[str, List[str]]:
        return {kind: [item_id for item_id, obj in registry.items() if obj.deprecated] for kind, registry in self._registries_by_kind().items()}

    def get_lowest_cost_for_type(self, content_type: str) -> Dict[str, Any]:
        """Return catalog entries for content_type, ordered cheapest-first.

        Used in degraded mode to prefer the lowest-cost catalog entries over
        static hardcoded defaults.  Returns all loaded entries for the type,
        sorted by their natural cost field.  Returns an empty dict if the
        content_type is unrecognised or the index has no loaded entries.

        Supported content_type values:
          'items'     — sorted ascending by ItemDefinition.base_value
          'resources' — sorted: entries with no required_tool first, then
                        alphabetically by record id
        """
        if content_type == "items":
            return dict(
                sorted(self.items.items(), key=lambda kv: kv[1].base_value)
            )
        if content_type == "resources":
            return dict(
                sorted(
                    self.resources.items(),
                    key=lambda kv: (kv[1].required_tool is not None, kv[0]),
                )
            )
        return {}

    @property
    def fingerprint(self) -> str:
        return self._fingerprint

    @property
    def version(self) -> str:
        return self._version
