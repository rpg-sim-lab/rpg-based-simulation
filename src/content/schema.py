# Compliance IDs: WORLD-CAT-001, WORLD-CAT-002, WORLD-CAT-003
from __future__ import annotations

import math
from typing import Optional, Any, Dict, List, Literal, Tuple
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator, ValidationInfo
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.enums import ReasonCode
from src.core.food_taboos import validate_taboos
from src.content.wear_fields import WearFields
from src.content.life_stage_factors import LifeStageFactors


class CatalogBaseDefinition(BaseModel):
    """Base class for all content catalog definitions."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(..., min_length=1, description="Unique content identifier")
    display_name: Optional[str] = Field(None, description="User-friendly display name")
    description: Optional[str] = Field(None, description="Optional textual description")
    tags: List[str] = Field(default_factory=list, description="Associated semantic classification tags")
    schema_version: Optional[str] = Field(None, description="Schema version identifier")
    deprecated: bool = Field(False, description="Whether this definition is deprecated")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom extensible metadata dict")
    extension: Dict[str, Any] = Field(default_factory=dict, description="Custom extensible compatibility dict")
    design_notes: Optional[str] = Field(None, description="Developer design notes")


# ==========================================
# 1. Foundation Models
# ==========================================

class MaterialDefinition(CatalogBaseDefinition):
    """Schema for raw raw materials."""
    categories: List[str] = Field(default_factory=list, description="Material classifications")
    common_regions: List[str] = Field(default_factory=list, description="Regions where this material is found")
    source_materials: List[str] = Field(default_factory=list, description="Precursor materials if crafted")


class TraitDefinition(CatalogBaseDefinition):
    """Schema for entity qualitative traits."""
    pass


class ThemeDefinition(CatalogBaseDefinition):
    """Schema for aesthetic/semantic theme tags."""
    pass


class RelationshipAxisDefinition(CatalogBaseDefinition):
    """Schema for dimensions of social relationships."""
    pass


class AttributeDefinition(CatalogBaseDefinition):
    """Schema for basic entity attributes."""
    pass


class ElementDefinition(CatalogBaseDefinition):
    """Schema for elemental/damage types."""
    pass


# ==========================================
# 2. Living & Profile Models
# ==========================================

# The biological needs the simulation models (SURV-05). A need profile must declare each, `none` included: an
# absent key is a content gap (missing data declares nothing), reported by the validator, never read as "no need".
MODELLED_BIOLOGICAL_NEEDS = ("hunger", "sleep")
# KNOW-04: the levels a species' declared common knowledge may name for how dangerous the kind is.
COMMON_KNOWLEDGE_DANGER_LEVELS = ("low", "medium", "high", "extreme")
# Decisions 46 and 50: a kind declares PROPERTIES in coarse bands, never a label (no predator/prey/grazer/hunter flag).
PROPERTY_BANDS = ("small", "medium", "large")
DANGER_BANDS = PROPERTY_BANDS + ("extreme",)  # the four-step power and danger scale; the index is the step
TEMPERAMENTS = ("timid", "steady", "aggressive")
GROUP_HABITS = ("solitary", "group", "pack")
HOME_RANGE_BANDS = ("none",) + PROPERTY_BANDS  # a kind's home range: none keeps no home, else the coarse band (the tiles table is Item 6 stage R1)
HAZARD_KINDS = ("PHYSICAL", "NATURAL_TERRAIN", "UNDEAD_CORRUPTION", "ARCANE_CORRUPTION", "TOXIC_GAS")  # what a region's `hazard_kind` can be, and so what a kind's tolerance can name
# Decision 44: food classes name what a body can eat (diet) and what its own body feeds (edibility). Behaviour derives
# hunting, grazing and fleeing from these properties; no module may read a role or trait list for it.
FOOD_CLASSES = ("plant", "meat", "prepared", "graze")
FERTILITY_BANDS = ("low", "medium", "high")  # coarse land fertility (decision 50: bands, no exact figures in the vocabulary)


class NeedProfileDefinition(CatalogBaseDefinition):
    """Schema for entity drives and survival needs weights."""
    needs: Dict[str, str] = Field(default_factory=dict, description="Motivation/need values (e.g. high, medium)")


class SentimentThreshold(str, Enum):
    """The named sentiment lines a mate gate may reference (a value in content, never a copied number); each maps to its constant in code."""

    FRIEND = "friend"  # RelationshipService.FRIEND_SENTIMENT_THRESHOLD


# The births check interval in ticks (SystemCadence.births default); a gestation is a multiple of it so a birth falls on a check tick.
BIRTH_CHECK_INTERVAL_TICKS = 30


class ReproductionProfileDefinition(CatalogBaseDefinition):
    """How a kind that eats has young (M1 births): a chance per 30-tick check for a fed adult with a mate of its kind nearby. A kind with no profile has no births."""
    birth_chance_per_check: float = Field(..., ge=0.0, le=1.0, description="Chance an eligible mother births at one check")
    min_birth_interval_ticks: int = Field(..., ge=1, description="Ticks both parents stay ineligible after a birth")
    gestation_ticks: int = Field(..., ge=1, description="Ticks from conception to the birth; a positive multiple of the births check interval (checked at load)")
    litter_weights: Dict[int, float] = Field(..., description="Litter size -> weight; one size is drawn at conception (each size >= 1, each weight > 0, checked at load)")
    mate_radius_tiles: float = Field(..., gt=0.0, description="Chebyshev radius in tiles within which a same-kind adult counts as a mate")
    fed_line: float = Field(..., ge=0.0, le=100.0, description="Highest mother hunger (0 fed to 100 starving) that still counts as well fed")
    birth_hunger_cost: float = Field(..., gt=0.0, le=100.0, description="Hunger the mother gains at a birth")
    mate_gate: Literal["none", "bond"] = Field("none", description="none reads no social state; bond needs an accepted marriage or both directed sentiments at min_mutual_sentiment")
    min_mutual_sentiment: Optional[SentimentThreshold] = Field(None, description="The named sentiment line a bond gate needs (required with bond, absent with none)")


class RisenProfileDefinition(CatalogBaseDefinition):
    """How a kind that does not eat arises from a corpse (M1 risen origin): a chance per births-cadence check for each corpse of a listed species. The rise is a new subject (STR-02)."""
    source_species: List[str] = Field(..., min_length=1, description="Species whose corpses can rise as this kind")
    rise_chance_per_check: float = Field(..., ge=0.0, le=1.0, description="Chance an eligible corpse rises at one check")
    risen_archetype: str = Field(..., min_length=1, description="Referenced EntityArchetypeDefinition ID whose body the risen subject is built from")


class SenseProfileDefinition(CatalogBaseDefinition):
    """Schema for sensory perception factors."""
    vision: Optional[str] = Field(None)
    hearing: Optional[str] = Field(None)
    smell: Optional[str] = Field(None)
    magic_sense: Optional[str] = Field(None)
    social_reading: Optional[str] = Field(None)
    vibration: Optional[str] = Field(None)
    life_sense: Optional[str] = Field(None)
    night_vision: bool = Field(False, description="PERC-02: True when the kind sees as well at night as by day; absent/False = vision counts two levels lower at night")


# PERC-02: the signals a body can give off, as the body model declares them (the gate's levels). `life` is the gate's life_signal and `magic` its magic_signal.
BODY_SIGNAL_KEYS = ("visibility", "noise", "scent", "vibration", "life", "magic")
SIGNAL_LEVELS = ("very_high", "high", "medium_high", "medium", "low_medium", "low", "very_low", "none")


class BodyModelDefinition(CatalogBaseDefinition, WearFields):
    """Schema for anatomical structures and equipment slots."""
    traits: List[str] = Field(default_factory=list)
    movement_modes: List[str] = Field(default_factory=list)
    equipment_slots: List[str] = Field(default_factory=list)
    size: Optional[str] = Field(None, description="Coarse body size band: small, medium or large (absent = undeclared)")
    diet: Optional[List[str]] = Field(None, description="Food classes this body can eat; [] declares none, absent is undeclared (decision 44)")
    edible_as: Optional[List[str]] = Field(None, description="Food classes this body feeds when eaten; [] declares none, absent is undeclared (decision 44)")
    meat_yield: int = Field(0, ge=0, description="Raw meat units a dead body of this kind leaves (0 for a body that does not feed meat)")
    yields: List[str] = Field(default_factory=list, description="Item ids a dead body of this model leaves beside its meat, by what it is made of; quantities are the item's quantity_by_size")
    signals: Optional[Dict[str, str]] = Field(None, description="PERC-02: signal levels this body gives off that differ from the body-derived default (keys: visibility, noise, scent, vibration, life, magic)")
    cries_out: bool = Field(True, description="Whether a body of this model cries out when a damaging hit takes it, so others can hear the attack")

    @field_validator("signals")
    @classmethod
    def _signals_are_known(cls, value: Optional[Dict[str, str]]) -> Optional[Dict[str, str]]:
        for key, level in (value or {}).items():
            if key not in BODY_SIGNAL_KEYS or level not in SIGNAL_LEVELS:
                raise ValueError(f"body signal {key!r}={level!r}: keys are {BODY_SIGNAL_KEYS}, levels {SIGNAL_LEVELS}")
        return value

    @field_validator("size")
    @classmethod
    def validate_size(cls, v: Optional[str]) -> Optional[str]:
        """Reject a size outside the coarse band vocabulary."""
        if v is not None and v not in PROPERTY_BANDS:
            raise ValueError(f"size must be one of {PROPERTY_BANDS}")
        return v

    @field_validator("diet", "edible_as")
    @classmethod
    def validate_food_classes(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Reject a food class outside the declared vocabulary."""
        bad = [c for c in (v or []) if c not in FOOD_CLASSES]
        if bad:
            raise ValueError(f"food classes must be drawn from {FOOD_CLASSES}, got {bad}")
        return v


class DriveProfileDefinition(CatalogBaseDefinition):
    """Schema for behavioral motivations and goals weights."""
    drives: Dict[str, str] = Field(default_factory=dict)


class CognitionProfileDefinition(CatalogBaseDefinition):
    """Schema for mental modeling and decision constraints."""
    planning_depth: Optional[str] = Field(None)
    abstraction: Optional[str] = Field(None)
    memory_span: Optional[str] = Field(None)
    language_capacity: Optional[Literal["none", "low", "medium", "high"]] = Field(None)
    tool_reasoning: Optional[str] = Field(None)
    social_reading: Optional[str] = Field(None)
    social_reasoning: Optional[str] = Field(None)
    risk_modeling: Optional[str] = Field(None)
    supports_adventure_routing: bool = Field(False)


class OwnMagicError(ValueError):
    """A stat profile has no usable ``own_magic``; the message names the file and the row."""


class StatsProfileDefinition(CatalogBaseDefinition):
    """Schema for entity statistical properties defaults."""
    hp: int = Field(..., gt=0, description="Base starting HP")
    max_hp: int = Field(..., gt=0, description="Base maximum HP")
    atk: int = Field(..., ge=0, description="Base attack power")
    def_stat: int = Field(..., ge=0, description="Base defense power", alias="def")
    attack_range: int = Field(..., gt=0, description="Reach of a body that names no archetype; an archetype's reach comes from its normal attack row only")
    readiness: float = Field(100.0, ge=0.0, description="Default starting readiness")
    attribute_bias: Dict[str, str] = Field(default_factory=dict, description="Attribute priority biases")
    own_magic: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="magic attack the body starts from, before its attributes")


class WeaponTypeDefinition(CatalogBaseDefinition):
    """A type of weapon; the row ``none`` is the body itself, with nothing in its hand."""


class NormalAttackDefinition(CatalogBaseDefinition):
    """One ordinary blow: the basic one of a weapon type, or a special one a body has from what it is, for the weapon types it lists."""
    weapon_types: List[str] = Field(..., min_length=1, description="Referenced WeaponTypeDefinition IDs: a basic row names one, a special row one or more")
    special: bool = Field(..., description="False for the basic blow of a weapon type, which anybody has")
    sort: Literal["physical", "magical"] = Field(..., description="The attack the blow starts from and the defence it meets")
    range: Optional[int] = Field(None, gt=0, description="Reach in tiles; not given, the weapon's")
    strength: float = Field(..., gt=0.0, description="Multiplier of the attack of the row's sort")
    pace: float = Field(..., gt=0.0, description="Multiplier of the time between two blows")
    damage_tags: List[str] = Field(default_factory=list, description="Damage type marks; the kind of wound a blow leaves is picked by them (combat/wound_kinds.yaml)")

    @model_validator(mode="after")
    def check_basic_names_one_type(self) -> NormalAttackDefinition:
        """A basic row is the blow of exactly one weapon type."""
        if not self.special and len(self.weapon_types) != 1:
            raise ValueError(f"basic normal attack {self.id!r} must name exactly one weapon type, not {self.weapon_types}")
        return self


class InventoryProfileDefinition(CatalogBaseDefinition):
    """Schema specifying starting item stacks and equipment rules."""
    starting_items: Dict[str, int] = Field(default_factory=dict, description="Mapping of item kind to amount")
    starting_gold: float = Field(0.0, ge=0.0, description="Starting pocket gold")


class SkillProfileDefinition(CatalogBaseDefinition):
    """A skill profile is the id an archetype names; a body keeps it in its saved properties. It lists no skills (the skills are ``SkillDefinition`` rows)."""


class CommonKnowledgeDefinition(BaseModel):
    """What everyone commonly believes about a kind (KNOW-04). Folk belief: it may be wrong, it is not derived from
    the kind's stats, and it describes the kind in general, never one individual (no level, position or health)."""
    model_config = ConfigDict(extra="forbid")
    danger: str = Field(..., description="Common belief about how dangerous the kind is: low, medium, high or extreme")

    @field_validator("danger")
    @classmethod
    def validate_danger(cls, v: str) -> str:
        """Reject a danger level outside the declared vocabulary."""
        if v not in COMMON_KNOWLEDGE_DANGER_LEVELS:
            raise ValueError(f"danger must be one of {COMMON_KNOWLEDGE_DANGER_LEVELS}")
        return v


class LifeStagesDefinition(BaseModel):
    """The ages of a kind, in days; the order is checked at load (check_life_stages)."""
    model_config = ConfigDict(extra="forbid")

    adult: int = Field(..., ge=1, strict=True, description="Age in days at which a child becomes an adult")
    old: int = Field(..., ge=1, strict=True, description="Age in days at which an adult becomes an elder")
    death: int = Field(..., ge=1, strict=True, description="Age in days at which the body dies of age")


class SpeciesDefinition(CatalogBaseDefinition):
    """Schema for dynamic species definition (TCK-20260904-SPECIES-CORE-SCHEMA-RENAME:
    renamed from RaceDefinition, part of the race->species terminology migration)."""
    body_model: str = Field(..., description="Referenced BodyModelDefinition ID")
    yields: Optional[List[str]] = Field(None, description="Item ids a dead body of this species leaves instead of its body model's yields; absent means the body model's")
    need_profile: str = Field(..., description="Referenced NeedProfileDefinition ID")
    reproduction_profile: Optional[str] = Field(None, min_length=1, description="Optional. Referenced ReproductionProfileDefinition ID; absent means the kind has no births and the species loads exactly as before. A species that sets it must also set newborn_archetype, and its need profile must declare hunger")
    risen_profile: Optional[str] = Field(None, min_length=1, description="Optional. Referenced RisenProfileDefinition ID; absent means no corpse rises as this kind")
    newborn_archetype: Optional[str] = Field(None, min_length=1, description="Optional, and applies only to a species with a reproduction_profile. Referenced EntityArchetypeDefinition ID whose body (stats, attributes, body model) a newborn of this species takes, with no role, occupation, equipment, inventory or job traits. Required when reproduction_profile is set, refused when it is not; absent otherwise. The archetype must belong to this species")
    life_stages: Optional[LifeStagesDefinition] = Field(None, description="Optional. The ages of the kind; absent means it has no stages and does not die of age. A species with a reproduction_profile must declare it")
    sense_profile: str = Field(..., description="Referenced SenseProfileDefinition ID")
    active_peak_hour: int = Field(..., ge=0, le=23, strict=True, description="The hour of the day at which this kind is most active (SURV-08); read through src.core.activity")
    rhythm_strength: float = Field(..., ge=0.0, le=1.0, description="How much time of day moves this kind's goal scores; 0 = not at all")
    cognition_profile: str = Field(..., description="Referenced CognitionProfileDefinition ID")
    drive_profile: str = Field(..., description="Referenced DriveProfileDefinition ID")
    intelligence_tier: str = Field(..., description="Species cognitive-sophistication classification: 'high' or 'low', anchored via tool_user presence in natural_traits (see docs/mechanics species-tier note if authored) with explicitly justified exceptions.")
    natural_traits: List[str] = Field(default_factory=list)
    natural_skills: List[str] = Field(default_factory=list, description="Skill ids the kind itself offers its bodies, at their making and at each level-up; each needs a skill row, and the row's trait and wits must be the kind's (checked at load)")
    attribute_tendencies: Dict[str, str] = Field(default_factory=dict)
    compatible_roles: List[str] = Field(default_factory=list)
    camp_spawn_kind: Optional[str] = Field(None, min_length=1, description="The spawn kind a camp or nest of this species spawns; absent means the species itself (checked against the spawn catalogue by a test)")
    power: Optional[str] = Field(None, description="Coarse power band of the kind: small, medium or large (absent = undeclared)")
    wits: Optional[str] = Field(None, description="Coarse wits band of the kind: small, medium or large (absent = undeclared)")
    points_a_level: Optional[int] = Field(None, strict=True, description="How many attribute points one level is worth to a body of this kind, the fixed ones included; absent means the sum of the progression settings' attribute_gain_per_level. Must be above the fixed part (checked at load)")
    common_knowledge: Optional[CommonKnowledgeDefinition] = Field(
        None, description="KNOW-04: declared folk belief about this kind; absent means nothing is commonly believed")
    food_taboos: List[str] = Field(default_factory=lambda: ["own_species"], description="Item 6 stage R2: the body relations this kind will not eat, from the closed vocabulary in src/core/food_taboos.py (own_species: a body of the same species; own_faction: a body of the same faction; any_people: a body whose kind is a person, a people culture declares it). The default is own_species; an empty list means the kind may eat its own. A body's list is this list plus its culture's list (today the faction's food_taboos, a STAND-IN for a culture list). A taboo turns the diet gate off for that body, so it also silences same-species PREDATION, WARY and THREATENING and changes attack_allowed and is_feeding_kill (engine/hostility.py). Body relations only: item-class food taboos, burial, looting and combat targeting are other lists")
    home_range: Optional[str] = Field(None, description="Item 6 stage R1 (slice 0, no reader yet): the home range a kind keeps, none, small, medium or large; a kind that is not none gets a home position at placement (absent = undeclared)")

    danger: Optional[str] = Field(None, description="How dangerous the kind is in truth: small, medium, large or extreme (absent = its power band); no reader yet")
    hazard_tolerance: Dict[str, float] = Field(default_factory=dict, description="Hazard kind -> the share of that hazard's damage a body of this kind takes, 0 to 1 (BODY-08); a hazard not named takes 1. Read through src.content_semantics.land_hazard")
    walk_ticks: float = Field(..., gt=0.0, description="Ticks a body of this kind takes to walk one plain tile (read by src.engine.walking_clock); required, so a kind without it fails at load")
    run_factor: Optional[float] = Field(None, gt=0.0, le=1.0, description="A running tile of this kind takes this many times its walking ticks (absent = the walking settings' run_factor; 1.0 = it never runs)")
    temperament: Optional[str] = Field(None, description="timid, steady or aggressive (absent = undeclared); no reader yet")
    group_habit: Optional[str] = Field(None, description="solitary, group or pack (absent = undeclared); no reader yet")

    @field_validator("attribute_tendencies")
    @classmethod
    def validate_tendency_words(cls, v: Dict[str, str], info: ValidationInfo) -> Dict[str, str]:
        """Every tendency word is a signal level; the error names the kind and the attribute."""
        for attribute, word in v.items():
            if word not in SIGNAL_LEVELS:
                raise ValueError(f"kind {info.data.get('id')!r}: attribute_tendencies {attribute!r}={word!r} is not one of {SIGNAL_LEVELS}")
        return v

    @field_validator("hazard_tolerance")
    @classmethod
    def validate_hazard_tolerance(cls, v: Dict[str, float], info: ValidationInfo) -> Dict[str, float]:
        """Refuse a hazard name no land carries and a share outside 0 to 1; either would silently mean the whole damage or a healing hazard."""
        for hazard, share in v.items():
            if hazard not in HAZARD_KINDS:
                raise ValueError(f"kind {info.data.get('id')!r}: hazard_tolerance names {hazard!r}, which is not one of {HAZARD_KINDS}")
            if not 0.0 <= share <= 1.0:
                raise ValueError(f"kind {info.data.get('id')!r}: hazard_tolerance {hazard!r}={share} is not between 0 and 1")
        return v

    @field_validator("danger", "temperament", "group_habit")
    @classmethod
    def validate_kind_word(cls, v: Optional[str], info: ValidationInfo) -> Optional[str]:
        """Reject a kind property outside its closed vocabulary."""
        words = {"danger": DANGER_BANDS, "temperament": TEMPERAMENTS, "group_habit": GROUP_HABITS}[str(info.field_name)]
        if v is not None and v not in words:
            raise ValueError(f"{info.field_name} must be one of {words}")
        return v

    @field_validator("food_taboos")
    @classmethod
    def validate_food_taboos(cls, v: List[str]) -> List[str]:
        """Reject a taboo outside the closed vocabulary."""
        return list(validate_taboos(v))

    @field_validator("home_range")
    @classmethod
    def validate_home_range(cls, v: Optional[str]) -> Optional[str]:
        """Reject a home range outside none, small, medium, large."""
        if v is not None and v not in HOME_RANGE_BANDS:
            raise ValueError(f"home_range must be one of {HOME_RANGE_BANDS}")
        return v

    @field_validator("power", "wits")
    @classmethod
    def validate_band(cls, v: Optional[str]) -> Optional[str]:
        """Reject a power or wits band outside the coarse vocabulary."""
        if v is not None and v not in PROPERTY_BANDS:
            raise ValueError(f"band must be one of {PROPERTY_BANDS}")
        return v

    @field_validator("intelligence_tier")
    @classmethod
    def validate_intelligence_tier(cls, v: str) -> str:
        valid_tiers = {"high", "low"}
        if v not in valid_tiers:
            raise ValueError(f"intelligence_tier must be one of {valid_tiers}")
        return v


# ==========================================
# 3. Social & Faction Models
# ==========================================

class FactionDefinition(CatalogBaseDefinition):
    """Schema for Faction definitions inside content catalog."""
    alignment_bucket: str = Field(..., description="Faction moral or behavior alignment (e.g., defender, invader, neutral)")
    influence_role: str = Field(..., description="Influence role (e.g., sovereign, challenger, non_combatant)")
    relationship_group: Optional[str] = Field(None, description="Optional legacy relationship group")
    legacy_engine_bucket: str = Field(..., description="Legacy Faction enum name mapping")
    common_species: List[str] = Field(default_factory=list)
    themes: List[str] = Field(default_factory=list)
    food_taboos: List[str] = Field(default_factory=list, description="Item 6 stage R2: body relations this faction's members will not eat, added to their species' list (closed vocabulary in src/core/food_taboos.py; people factions declare own_faction and any_people, the latter refusing a body whose kind is a person whatever its faction). STAND-IN for a culture list: no culture content record exists yet, so the faction record carries it (owner #1093 7835620934); a later CultureDefinition changes only engine culture_taboos_of(facts). Body relations only. Limit: own_faction is applied by appraisal and when eating in place, not yet on the scavenge path (a carcass key has no faction, and eat_at_hunger_corpse routes to the EAT action, which checks diet and the kind-only taboos; follow-up TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND)")

    @field_validator("food_taboos")
    @classmethod
    def validate_food_taboos(cls, v: List[str]) -> List[str]:
        """Reject a taboo outside the closed vocabulary."""
        return list(validate_taboos(v))

    @field_validator("legacy_engine_bucket")
    @classmethod
    def validate_legacy_bucket(cls, v: str) -> str:
        valid_buckets = {"HERO_GUILD", "MONSTER_HORDE", "TOWN_COUNCIL", "NEUTRAL"}
        if v.upper() not in valid_buckets:
            raise ValueError(f"legacy_engine_bucket must be one of {valid_buckets}")
        return v.upper()


class OpenJobSettings(BaseModel):
    """What a job a body may take up declares about itself (item 6 stage R3c)."""
    model_config = ConfigDict(extra="forbid")

    order: int = Field(..., description="Position in the job list. It only serves the job change's first-fit pick: the first job in this order with a free slot and enough aptitude wins.")
    density: float = Field(..., gt=0, description="Target bodies in this job per 100x100 area of a region")
    aptitude_attribute: Literal["strength", "agility", "vitality", "endurance", "intelligence", "spirit", "wisdom", "perception", "charisma"] = Field(..., description="The attribute a job change asks for")
    personality_trait: Literal["greed", "bravery", "sociability", "industry"] = Field(..., description="The personality trait that leans a body coming of age towards this job")


class RoleDefinition(CatalogBaseDefinition):
    """Schema for Entity Role definitions."""
    role_family: str = Field(..., description="Family class (e.g., combatant, worker, civilian)")
    legacy_engine_role: str = Field(..., description="Legacy EntityRole enum name mapping")
    default_stats_profile: Optional[str] = Field(None, description="Default stats template ID")
    default_inventory_profile: Optional[str] = Field(None, description="Default starting inventory profile ID")
    default_cognition_profile: Optional[str] = Field(None, description="Default memory profile ID")
    compatible_traits: List[str] = Field(default_factory=list)
    guild_affinity: Optional[str] = Field(None, description="The guild hall (a building catalog id with hosts_guild) this occupation is drawn to: the join scorer reads it, never the occupation id (item 8 JOIN, owner Q1 = A). None = drawn to no guild.")
    open_job: bool = Field(False, description="A body may take this occupation during a run (a job change or coming of age). At most one open job per legacy_engine_role (CAT-REL-021); read through src/content/open_job.py (item 8 stage 8a).")
    job: Optional[OpenJobSettings] = Field(None, description="Settings of an open job; declared exactly when open_job is true.")
    fills_job: Optional[str] = Field(None, description="The open_job role whose slots a body of this occupation fills: headcounts and a parent's example count it (CAT-REL-022).")
    may_take_open_job: bool = Field(False, description="A body of this occupation may change to an open job or take one on coming of age.")
    goal_utility_boosts: Dict[Literal["harvesting"], float] = Field(default_factory=dict, description="Extra utility this occupation gives a project of that kind")

    @model_validator(mode="after")
    def validate_job_settings(self) -> "RoleDefinition":
        """Refuse an open job with no settings, and settings on a role that is not one."""
        if self.open_job != (self.job is not None):
            raise ValueError("a role declares 'job' exactly when it declares 'open_job: true'")
        return self

    @field_validator("legacy_engine_role")
    @classmethod
    def validate_legacy_role(cls, v: str) -> str:
        valid_roles = {"HERO", "SHOPKEEPER", "MONSTER", "CITIZEN", "WORKER", "GUARD"}
        if v.upper() not in valid_roles:
            raise ValueError(f"legacy_engine_role must be one of {valid_roles}")
        return v.upper()


class PerspectiveDefinition(CatalogBaseDefinition):
    """Schema for a faction's point-of-view projections."""
    chosen_faction: str = Field(..., description="Referenced FactionDefinition ID")
    default_focus: str = Field(..., description="Primary goal driver")
    projected_labels: Dict[str, List[str]] = Field(default_factory=dict, description="Groups classified by hostily/ally labels")


class FactionRelationshipDefinition(CatalogBaseDefinition):
    """Schema for relationship values between two factions."""
    source_faction: str = Field(..., description="Source FactionDefinition ID")
    target_faction: str = Field(..., description="Target FactionDefinition ID")
    relationship_model: str = Field(..., description="Relationship classification")
    axes: Dict[str, str] = Field(default_factory=dict)


class SpeciesRelationRecord(CatalogBaseDefinition):
    """Schema for hostility/relationship axes between two species (TCK-20260904-
    SPECIES-RELATIONS-SUBSYSTEM-RENAME: renamed from RaceRelationRecord)."""
    source_species: str = Field(..., description="Source SpeciesDefinition ID")
    target_species: str = Field(..., description="Target SpeciesDefinition ID")
    relationship_model: str = Field(..., description="Relationship classification")
    axes: Dict[str, str] = Field(default_factory=dict)


# ==========================================
# 4. Entity & World Models
# ==========================================

class EntityArchetypeDefinition(CatalogBaseDefinition):
    """Schema for the spawnable entity archetype templates."""
    species: str = Field(..., description="Referenced SpeciesDefinition ID")
    faction: str = Field(..., description="Referenced FactionDefinition ID")
    role: str = Field(..., description="Referenced RoleDefinition ID")
    stat_profile: str = Field(..., description="Referenced StatsProfileDefinition ID")
    special_attack: Optional[str] = Field(None, description="Referenced NormalAttackDefinition ID of a special row; none for a body that has only the basic blows")
    cognition_profile: str = Field(..., description="Referenced CognitionProfileDefinition ID")
    drive_profile: str = Field(..., description="Referenced DriveProfileDefinition ID")
    inventory_profile: str = Field(..., description="Referenced InventoryProfileDefinition ID")
    skill_profile: Optional[str] = Field(None, description="Referenced SkillProfileDefinition ID")
    starting_skills: List[str] = Field(default_factory=list, description="Referenced SkillDefinition IDs a body of this archetype begins with; it must meet their requirements")
    traits: List[str] = Field(default_factory=list)
    themes: List[str] = Field(default_factory=list)
    defend_weight: float = Field(..., ge=0.0, le=1.0, description="How strongly a body of this archetype stands for its side: answers a reported attack, and fights a body whose only offence is that it attacked its side (0 = it does neither)")
    newborn_role: Optional[Literal["MONSTER", "CITIZEN"]] = Field(
        None,
        description="M1 births: the role a child of a mother built from this archetype is born with (a child has no job, so a job role is refused here). Required when the species has a reproduction profile (checked at load); absent otherwise",
    )


class PopulationRecipeDefinition(CatalogBaseDefinition):
    """Schema for grouping entity archetypes together in biomes/ecologies."""
    members: Dict[str, int] = Field(..., description="Mapping of EntityArchetypeDefinition IDs to counts")
    preferred_regions: List[str] = Field(default_factory=list)


class LegacyEnemyProjectionDefinition(CatalogBaseDefinition):
    """Schema defining translation layers back to legacy EnemyDef objects."""
    archetype_id: str = Field(..., description="Referenced EntityArchetypeDefinition ID")
    legacy_enemy_id: str = Field(..., description="Referenced legacy EnemyRegistry ID key")
    danger_hint: str = Field(..., description="Legacy threat level (e.g. MEDIUM, BOSS)")
    loot_table: Dict[str, float] = Field(default_factory=dict, description="Mapping of ItemDefinition ID to chance")
    spawn_regions: List[str] = Field(default_factory=list)


class ResourceDefinition(CatalogBaseDefinition):
    """Schema for gatherable resource node types."""
    resource_type: str = Field(..., description="Resource item identifier")
    required_ticks: int = Field(10, gt=0, description="Standard ticks required to harvest one charge")
    default_charges: int = Field(10, gt=0, description="Default remaining charges")
    material: Optional[str] = Field(None, description="Material ID yielded by harvesting")
    preferred_biomes: List[str] = Field(default_factory=list, description="Biomes where this resource commonly spawns")
    runtime_kind: Optional[str] = Field(None, description="Explicit runtime resource type")
    legacy_id: Optional[str] = Field(None, description="Explicit legacy ID mapping")
    required_tool: Optional[str] = Field(None, description="Explicit required tool")
    harvest_action: Optional[str] = Field(None, description="The action row gathering this kind runs on (data/content/actions); None: the shared default")
    regrowth_mode: Literal["none", "regrow"] = Field(
        "none",
        description=(
            "'none' (the default for every existing kind): the legacy rules, no wait is started when the node is emptied. 'regrow': the harvest that "
            "empties the node starts a bare wait of ``bare_wait_ticks``; the wait ends with no charges added and the ecology regrowth resumes from zero."
        ),
    )
    bare_wait_ticks: int = Field(0, ge=0, description="Ticks a 'regrow' node stays bare after being emptied (the land's fertility band); 0 for 'none'")
    fertility: Optional[str] = Field(None, description="Land fertility band this kind of plant cover belongs to (low, medium, high); set on cover kinds only")
    density_per_1000_tiles: Optional[int] = Field(None, gt=0, description="Patches of this kind a biome places per 1,000 tiles of a region's bounds (a cover kind a biome names)")
    regen_per_check: Optional[int] = Field(None, ge=0, description="Charges restored per ecology check; None keeps the node spec's own default")
    placement: Optional[str] = Field(
        None,
        description=(
            "Placement rule at compile time. None (the default for every kind): redraw from the node's seeded stream until the tile belongs "
            "to the declared region by region precedence, so a node declared in wild land never lands on a tile a town or another region owns. "
            "'uniform': the old rule, any tile of the declared region's bounding box."
        ),
    )


class BuildingDefinition(CatalogBaseDefinition):
    """Schema for constructed regional building types."""
    hp: int = Field(500, gt=0, description="Standard starting HP")
    max_hp: int = Field(500, gt=0, description="Standard max HP")
    service_profile_id: Optional[str] = Field(None, description="Default service profile mapping")
    themes: List[str] = Field(default_factory=list, description="Aesthetic/functional themes of the building")
    starting_gold: int = Field(0, ge=0, description="The building's till at world creation: coin the place holds (EXCH-02, owner decision 37)")
    starting_stock: Dict[str, int] = Field(default_factory=dict, description="Items the building holds for sale at world creation (item id to quantity)")
    shelf_slots: Optional[int] = Field(None, gt=0, description="Stacks the building's own inventory holds; unset keeps a backpack's")
    shelf_weight: Optional[float] = Field(None, gt=0, description="Weight the building's own inventory holds; unset keeps a backpack's")
    hires_for_pay: bool = Field(False, description="The building offers commercial paid work, paid from its OWN purse only, no treasury top-up (EXCH-02, owner decision 34 and ruling 66)")
    beds: int = Field(0, ge=0, description="Beds the building lodges: a subject served a bed here lodges inside it, up to this many at once (F3, divergence 2.155). 0 = the building lodges no one; its rest is served on the reach tile as before.")
    maintenance_shifts: int = Field(1, ge=0, description="Maintenance shifts the building needs each upkeep period (EXCH-02, ruling 61: upkeep in work, shifts times the wage; a coarse band, D50). 0 = no upkeep")
    hosts_guild: bool = Field(False, description="The building is a guild hall: the compile seeds one guild, keyed by this building's catalog id, holding the hall (item 8 stage 8b, ORG-05). Occupations name the guild they are drawn to by this id (guild_affinity).")


class ServiceProfileDefinition(CatalogBaseDefinition):
    """Schema for commercial or healing services supplied by buildings."""
    provided_items: List[str] = Field(default_factory=list, description="Items sold or stocked")
    heal_amount: Optional[int] = Field(0, ge=0, description="Amount of health restored by service")
    gold_cost: float = Field(0.0, ge=0.0, description="Cost of service in gold")
    service_type: Optional[str] = Field(None, description="Role/type of the service")
    provided_recipes: List[str] = Field(default_factory=list, description="Recipes supported by this service station")
    resource_bias: List[str] = Field(default_factory=list, description="Associated resources for extraction bias")
    affordances: List[str] = Field(default_factory=list, description="Explicit service affordances")


class TerrainDefinition(CatalogBaseDefinition):
    """Schema for ground terrain speed, hazard multipliers and descriptions."""
    move_cost_multiplier: float = Field(..., gt=0.0, description="Readiness cost factor for one step onto this terrain (D72). Required: a terrain without a declared cost is a content error, never a silent 1.0")
    gives_cover: bool = Field(..., description="Whether a defender standing against this terrain is behind cover (the combat cover check reads it). Required: a terrain that does not say is a content error")
    high_ground: bool = Field(..., description="Whether an attacker standing on this terrain has the high-ground edge (the combat high-ground check reads it). Required: a terrain that does not say is a content error")
    hazard_multiplier: float = Field(1.0, ge=0.0, description="Scaling factor for hazard damage")


class SpawnTableDefinition(CatalogBaseDefinition):
    """Schema for structural population spawning weights."""
    spawn_weights: Dict[str, float] = Field(..., description="Mapping of role id to spawning weight factor")


class ClassTableDefinition(CatalogBaseDefinition):
    """Schema for class assignment tables mapping entity roles to eligible class IDs."""
    class_id_by_role: Dict[str, List[str]] = Field(..., description="Mapping of role id to list of eligible class IDs")


class DefaultCompileProfile(CatalogBaseDefinition):
    """Schema for global world compilation fallbacks and constraints."""
    default_entity_hp: int = Field(100, gt=0)
    default_entity_atk: int = Field(10, ge=0)
    default_entity_def: int = Field(0, ge=0)
    default_entity_range: int = Field(1, gt=0)
    default_entity_readiness: float = Field(100.0, ge=0.0)
    default_resource_required_ticks: int = Field(10, gt=0)
    default_building_hp: int = Field(500, gt=0)
    default_faction_starting_gold: float = Field(1000.0, ge=0.0)
    default_tax_share: float = Field(0.0, ge=0.0, le=1.0, description="Share of a sale or a wage paid to the treasury of the faction holding the place, rounded down per transaction (decision 51)")
    default_town_owner: str = Field(..., min_length=1, description="Catalog faction that holds a town region declaring no controlling_faction, and a region with no town when it is liberated")


class BlockerSettingsDefinition(CatalogBaseDefinition):
    """Schema for the blocker settings that are balance values, not law (F2, divergence 2.220): a one-record family like `defaults`, so the value is part of the catalog fingerprint (the run's identity)."""
    access_giveup_limit: int = Field(..., ge=1, strict=True, description="Give-ups of one place for one purpose, across projects (the navigation experience's project_giveups), that end the current project and close the place for closed_place_ticks; an integer >= 1")
    service_refusal_limit: int = Field(..., ge=1, le=8, strict=True, description="Consecutive typed refusals of one building service (action, building) that file the access blocker for that way; an integer >= 1 and at most the held-record cap (src/core/service_refusals.py)")
    service_refusal_window: int = Field(..., ge=1, strict=True, description="Ticks within which a refusal continues the streak of the previous one; an integer >= 1")
    service_refusal_reasons: List[str] = Field(..., min_length=1, description="The ReasonCode names a refusal must carry to be counted (a transient reason is not listed)")
    service_refusal_severity: float = Field(..., gt=0.0, lt=1.0, description="Severity of the blocker the rule files, in (0, 1) (the congestion blocker's is 0.5)")

    @field_validator("service_refusal_reasons")
    @classmethod
    def _reasons_are_reason_codes(cls, value: List[str]) -> List[str]:
        unknown = [name for name in value if name not in {r.value for r in ReasonCode}]
        if unknown:
            raise ValueError(f"service_refusal_reasons names no ReasonCode: {unknown}")
        return value


class NavigationExperienceSettingsDefinition(CatalogBaseDefinition):
    """Schema for the navigation experience memory's balance values (the #996 rework, design section 9): a one-record family like `blocker_settings`, so the values are part of the catalog fingerprint (the run's identity). All seven are integers >= 1."""
    oscillation_review_delay: int = Field(..., ge=1, strict=True, description="Ticks after an oscillation give-up before the place is due for another try; an integer >= 1")
    bodies_review_delay: int = Field(..., ge=1, strict=True, description="Ticks after a ring block with bodies among its evidence before the place is due; an integer >= 1")
    approach_change_radius: int = Field(..., ge=1, strict=True, description="Tiles (Chebyshev) from where the subject gave up that count as a changed approach; an integer >= 1")
    navigation_experience_cap: int = Field(..., ge=1, strict=True, description="Navigation experiences one subject keeps; an integer >= 1")
    occupied_review_delay: int = Field(..., ge=1, strict=True, description="Ticks after an OCCUPIED give-up (other bodies at the place: waiting, not failure) before the place is due for another try; an integer >= 1")
    usual_wait_ticks: int = Field(..., ge=1, strict=True, description="The wait a body at a crowded place expects before it has waited longer; it goes elsewhere only when the walk is shorter; an integer >= 1")
    closed_place_ticks: int = Field(..., ge=1, strict=True, description="Ticks a place stays closed after access_giveup_limit real give-ups of it for one purpose, and the age at which its count of give-ups starts again; an integer >= 1")


class EngagementSettingsDefinition(CatalogBaseDefinition):
    """Schema for the engagement hold (PERC-02b, divergence 2.89 as amended by 2.211): a one-record family like `navigation_experience_settings`, so the value is part of the catalog fingerprint (the run's identity).
    The values are range-checked here (integers >= 1); the hold is checked against the attack-interval constants at load by `src.engine.engagement_hold` (the schema layer cannot import the engine)."""
    engagement_hold_ticks: int = Field(..., ge=1, strict=True, description="Ticks after a hit between two bodies that the pair still counts as engaged (the held stored step beside an adjacent hostile); an integer >= 1, at least the longest default attack interval")
    closing_recent_ticks: int = Field(..., ge=1, strict=True, description="Ticks after a body's last move that its closing step still counts as an act (a hostile that closed and then stands still or sleeps stops acting on the subject); an integer >= 1")


class GoalRhythm(BaseModel):
    """One goal's multipliers by time of day; never above 1, so time of day only turns a goal down."""
    model_config = ConfigDict(extra="forbid")
    active: float = Field(..., ge=0.0, le=1.0, description="multiplier at the kind's active peak")
    rest: float = Field(..., ge=0.0, le=1.0, description="multiplier in the kind's deepest rest")


class SleepNumbers(BaseModel):
    """When a sleep ends, where its pull escalates and how far a body walks for a bed."""
    model_config = ConfigDict(extra="forbid")
    rested_debt: float = Field(..., ge=0.0, le=100.0, description="sleep debt below which a sleeper is rested and its sleep ends")
    rest_start_debt: float = Field(..., ge=0.0, le=100.0, description="sleep debt from which a rest starts, new or taken up again")
    pull_onset: float = Field(..., gt=0.0, le=1.0, description="fraction of the sleep line at which the escalation starts")
    pull_full: float = Field(..., gt=0.0, le=1.0, description="fraction of the sleep line at which the escalation is full")
    bed_reach_tiles: float = Field(..., gt=0.0, description="tiles (Manhattan) a body walks for a bed it remembers; a farther one is not a way")
    door_clearance_tiles: int = Field(..., ge=1, le=5, strict=True, description="tiles a body resting without a bed keeps from every door tile; 1 (not a door tile) only where no tile has this many")
    rest_search_tiles: int = Field(..., ge=1, le=30, strict=True, description="tiles (Manhattan) a body with no bed searches for a tile to rest on")

    @model_validator(mode="after")
    def onset_below_full(self) -> "SleepNumbers":
        """The escalation must start below where it is full."""
        if self.pull_onset >= self.pull_full:
            raise ValueError("pull_onset must be below pull_full")
        return self

    @model_validator(mode="after")
    def rested_not_above_start(self) -> "SleepNumbers":
        """A rest that starts must have something to sleep off."""
        if self.rested_debt > self.rest_start_debt:
            raise ValueError("rested_debt must not be above rest_start_debt")
        return self


class ActivitySettingsDefinition(CatalogBaseDefinition):
    """Schema for the time-of-day goal table: a one-record family, so its values are part of the catalog fingerprint. That every goal kind is listed is checked by `src.content.activity_settings`."""
    twilight_ticks: int = Field(..., ge=1, le=600, strict=True, description="ticks each side of a crossing (a quarter day from the peak) over which a kind's activity changes")
    goals: Dict[str, GoalRhythm] = Field(..., description="goal kind -> its multipliers")
    sleep: SleepNumbers = Field(..., description="when a sleep ends and where its pull escalates")


class OwnLandSettingsDefinition(CatalogBaseDefinition):
    """Schema for a territorial body's own land (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND): a one-record family, so the values are part of the catalog fingerprint."""
    radius_tiles: Dict[str, int] = Field(..., description="The land's radius in tiles by the species' home_range word; each word a kind declares needs a row")
    rounds_points: int = Field(..., ge=1, strict=True, description="Fixed points of the rounds around the home")
    point_period_ticks: int = Field(..., ge=1, strict=True, description="How long each point is the aim")
    ring_share_numerator: int = Field(..., ge=0, strict=True, description="The ring of the points as a share of the radius: numerator")
    ring_share_denominator: int = Field(..., ge=1, strict=True, description="The ring share's denominator")
    leave_after_days: int = Field(..., ge=1, strict=True, description="A meal off the land moves the home once the land has not fed the body for this many days")
    bid_base: float = Field(..., ge=0.0, description="The rounds' bid before the drive")
    bid_per_territory_drive: float = Field(..., ge=0.0, description="Added per unit of territory drive (0 to 1)")

    @field_validator("radius_tiles")
    @classmethod
    def _radii(cls, value: Dict[str, int]) -> Dict[str, int]:
        missing = {"small", "medium", "large"} - set(value)
        if missing or any(v < 0 for v in value.values()):
            raise ValueError(f"radius_tiles needs small, medium and large, none negative; missing {sorted(missing)}, got {value}")
        return value

    @model_validator(mode="after")
    def _ring_inside_the_land(self) -> "OwnLandSettingsDefinition":
        if self.ring_share_numerator > self.ring_share_denominator:
            raise ValueError("the ring share must be at most 1: the points lie on the land")
        return self


class PerceptionSettingsDefinition(CatalogBaseDefinition):
    """Schema for the perception gate's calibration (PERC 3a): a one-record family like `navigation_experience_settings`, so the values are part of the catalog fingerprint (the run's identity).
    The shape checks live here; the checks that need the gate's ladder and the derived still signals (the threshold above the still-body ceiling, the floor that never admits) are
    `src.world.perception.gate.validate_perception_settings`, run when a gate is built."""
    perception_threshold: float = Field(..., gt=0.0, le=1.0, strict=True, description="Score a channel needs to be perceived; strictly above the still-body ceiling (checked at gate construction)")
    distance_falloff_per_tile: float = Field(..., gt=0.0, le=0.1, strict=True, description="Linear fall-off of a channel's score per tile of Manhattan distance")
    distance_factor_min: float = Field(..., gt=0.0, lt=1.0, strict=True, description="Floor of the distance factor; the floor alone must not admit a channel")
    night_vision_steps: int = Field(..., ge=0, le=7, strict=True, description="Ladder rungs vision drops at night unless the profile declares night vision")
    size_visibility: Dict[str, str] = Field(..., description="Visibility a body gives off by size: small, medium, large (strictly increasing on the signal ladder); an undeclared size gives off the medium entry")
    settlement_region_types: Dict[str, bool] = Field(..., description="Region type (the compiled region kind, upper case) to whether it is a settlement: a trading body placed in a settlement region starts knowing its buildings (M1 item 4 S1)")
    place_perception_every_ticks: int = Field(..., ge=1, strict=True, description="A subject perceives places on ticks where (tick + entity id) % N == 0 (M1 item 4, S1); deterministic, no RNG")
    known_places_per_kind: int = Field(..., ge=1, strict=True, description="The K most recent known places kept per place kind (M1 item 4 spec 2)")
    known_place_refresh_ticks: int = Field(..., ge=1, strict=True, description="a re-sight that changes nothing but last_seen_tick refreshes it only when the stored one is at least this many ticks old (M1 item 4 S1, rpg-designer): a change of place, sign, position or kind writes at once. Keeps the writer from dirtying every body near a place every few ticks.")
    search_cell_tiles: int = Field(..., ge=1, strict=True, description="the SEARCH step's cell rule (S2a): side in tiles of a world-anchored search cell (the place-perception radius is the first value)")
    search_mark_tiles: float = Field(..., gt=0, description="a search cell is swept when the body is within this many tiles of its centre")
    search_cell_forget_ticks: int = Field(..., ge=1, strict=True, description="a swept mark expires after this many ticks; the cell is unswept again")
    search_cells_max: int = Field(..., ge=1, strict=True, description="bound on swept marks per body; the oldest is evicted first, ties by the smaller cell")
    search_region_rings_max: int = Field(..., ge=0, strict=True, description="rings of regions an unhomed body (or a homed one in famine) widens its search by")
    search_ring_gap_tiles: int = Field(..., ge=0, strict=True, description="a search ring takes every region within this gap of the previous ring; the gap between two rectangles is max(dx, dy) of the empty distance between their bounds, 0 when they touch (owner #1045 7518315598)")
    search_stall_ticks: int = Field(..., ge=1, strict=True, description="SLOW_SEARCH, information only: no new mark for this many ticks while SEARCH is current")
    search_stuck_ticks: int = Field(..., ge=1, strict=True, description="STUCK, the hard bar (0 allowed): no new mark for this many ticks while reachable unswept cells remain")
    search_look_wait_cells: int = Field(..., ge=1, strict=True, description="a look target (the town centre, a known settlement place) in a farther search tier opens once the body holds this many unexpired marks in the nearer tiers, or all of their cells are swept (designer, owner bundle Q-near); it counts marks, not a distance, so it is independent of the cell + mark <= DEFAULT_RADIUS load check")
    search_widen_hunger_onset: float = Field(..., ge=0, description="desperation widens the search (owner 2026-12-11): from this hunger on, a search takes more rings of regions than search_region_rings_max")
    search_widen_hunger_step: float = Field(..., gt=0, description="one more ring for every this much hunger above the onset")
    search_widen_rings_cap: int = Field(..., ge=0, strict=True, description="the most extra rings hunger can add")
    search_night_hunger_line: float = Field(..., ge=0, description="from this hunger on, a body the dark would stop may search on at a reduced reach (owner 2026-12-11)")
    search_night_reach_tiles: float = Field(..., gt=0, description="the distance at which every searchable class must be perceived at night for that reduced search; at most search_cell_tiles + search_mark_tiles (checked at gate construction)")
    search_night_utility_factor: float = Field(..., gt=0, le=1.0, description="a night search scores raw hunger + this x (escalated pull - raw hunger), so rest can beat it while it still beats ordinary goals")
    search_night_mark_forget_ticks: int = Field(..., ge=1, strict=True, description="a mark written under a night search expires after this many ticks; checked against search_cell_forget_ticks at gate construction")
    prey_sighting_ticks: int = Field(..., ge=1, strict=True, description="How long a body goes on remembering where it last saw game")
    place_recheck_ticks: int = Field(..., ge=1, strict=True, description="M1 item 4 S2b-i: a place whose last arrival refused it (no hire or sale, or no bed; KnownPlace.refusals) is not chosen again for that purpose for this many ticks; must be at least twice known_place_refresh_ticks")
    lead_search_ticks: int = Field(..., ge=1, strict=True, description="M1 item 4 S3: the ticks, counted only inside the told region and headed where the search says, that mark it searched")
    lead_search_recheck_ticks: int = Field(..., ge=1, strict=True, description="M1 item 4 S3: how long a searched mark stands before that lead is taken up again")
    lead_search_give_up_ticks: int = Field(..., ge=1, strict=True, description="M1 item 4 S3: how long a told region stays the destination before it is given up, not searched")
    home_food_radius_tiles: float = Field(..., gt=0.0, strict=True, description="the reach in tiles of a homed creature's STARTING knowledge of food places around its home (M1 item 4 S1, rpg-designer Q1(i)); read only by starting knowledge, never by perception (perceived_neighbours' DEFAULT_RADIUS is a different value with other readers). Interim until M1 item 6's home-range tiles.")
    place_signals: Dict[str, Dict[str, Any]] = Field(..., description="What each place kind (building, resource_node, carcass) gives off: visibility and optional scent on the signal ladder, and food_visible (true, false or null = derived)")

    @field_validator("settlement_region_types")
    @classmethod
    def validate_settlement_region_types(cls, value: Dict[str, bool]) -> Dict[str, bool]:
        """Not empty; each key an upper-case region type, each value a real bool (strict: 1 and "true" are refused)."""
        if not value:
            raise ValueError("settlement_region_types must declare at least one region type")
        bad = {k: v for k, v in value.items() if not k or k != k.upper() or not isinstance(v, bool)}
        if bad:
            raise ValueError(f"settlement_region_types keys must be upper-case region types and values true or false; got {bad}")
        return value

    @staticmethod
    def _check_place_signal(kind: str, sig: Dict[str, Any]) -> None:
        """One place kind's signals: a visibility above none, an optional scent level, food_visible (bool or null), and, for resource_node only, an optional food_scent level."""
        if set(sig) - {"visibility", "scent", "food_visible", "food_scent"} or "visibility" not in sig or "food_visible" not in sig:
            raise ValueError(f"place_signals[{kind!r}] must declare visibility and food_visible and may declare scent (and, for resource_node only, food_scent); got {sorted(sig)}")
        if "food_scent" in sig and (kind != "resource_node" or sig["food_scent"] not in SIGNAL_LEVELS):
            raise ValueError(f"place_signals[{kind!r}].food_scent is allowed on resource_node only and must be a signal level; got {sig['food_scent']!r}")
        if sig["visibility"] not in SIGNAL_LEVELS or sig["visibility"] == "none":
            raise ValueError(f"place_signals[{kind!r}].visibility must be a signal level above none; got {sig['visibility']!r}")
        if "scent" in sig and sig["scent"] not in SIGNAL_LEVELS:
            raise ValueError(f"place_signals[{kind!r}].scent must be a signal level; got {sig['scent']!r}")
        if sig["food_visible"] is not None and not isinstance(sig["food_visible"], bool):
            raise ValueError(f"place_signals[{kind!r}].food_visible must be true, false or null; got {sig['food_visible']!r}")

    @field_validator("place_signals")
    @classmethod
    def validate_place_signals(cls, value: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Exactly building, resource_node and carcass; each declares a visibility (a signal level other than none), an optional scent level, and food_visible (bool or null); resource_node may also declare food_scent, the scent a node gives off only while its yield is food."""
        if set(value) != {"building", "resource_node", "carcass"}:
            raise ValueError(f"place_signals keys must be exactly building, resource_node, carcass; got {sorted(value)}")
        for kind, sig in value.items():
            cls._check_place_signal(kind, sig)
        return value

    @field_validator("size_visibility")
    @classmethod
    def validate_size_visibility(cls, value: Dict[str, str]) -> Dict[str, str]:
        """Exactly small, medium and large, each a signal level, strictly increasing small < medium < large."""
        if set(value) != {"small", "medium", "large"}:
            raise ValueError(f"size_visibility keys must be exactly small, medium, large; got {sorted(value)}")
        bad = {k: v for k, v in value.items() if v not in SIGNAL_LEVELS}
        if bad:
            raise ValueError(f"size_visibility levels must be in {SIGNAL_LEVELS}; got {bad}")
        rank = {level: len(SIGNAL_LEVELS) - i for i, level in enumerate(SIGNAL_LEVELS)}  # a higher rank is a stronger signal
        if not rank[value["small"]] < rank[value["medium"]] < rank[value["large"]]:
            raise ValueError(f"size_visibility must be strictly increasing small < medium < large; got {value}")
        return value


class WayroundSettingsDefinition(CatalogBaseDefinition):
    """Schema for the way-round law's two numbers (F1, divergence 2.213): a one-record family like `defaults`, so the values are part of the catalog fingerprint (the run's identity). Both are integers >= 1; there is no cross-check between them (one counts steps, the other ticks)."""
    wayround_limit: int = Field(..., ge=1, strict=True, description="Way-round steps allowed on one target with no net progress before the oscillation replan is the real one; an integer >= 1")
    wayround_quiet_ticks: int = Field(..., ge=1, strict=True, description="The longest gap, in ticks, between two events of one pursuit; past it the next event opens a fresh count; an integer >= 1")


class PursuitSettingsDefinition(CatalogBaseDefinition):
    """Schema for the held-pursuit law's numbers (divergence 2.270): a one-record family like `defaults`, so the values are part of the catalog fingerprint (the run's identity)."""
    redecide_cadence_ticks: int = Field(..., ge=1, strict=True, description="Ticks between the brain wakes of a holder of an entity-tracking move")
    quarry_motion_window_ticks: int = Field(..., ge=1, strict=True, description="The quarry reads as moving if it stepped within this many ticks")
    press_on_base: float = Field(..., ge=0.0, le=1.0, description="Chance to press on when an approach does not close, at bravery 0.5")
    press_on_bravery_weight: float = Field(..., ge=0.0, description="Change of that chance per unit of bravery away from 0.5")
    press_on_min: float = Field(..., ge=0.0, le=1.0, description="Lower bound of the chance to press on")
    press_on_max: float = Field(..., ge=0.0, le=1.0, description="Upper bound of the chance to press on")
    stalemate_no_gain_limit: int = Field(..., ge=1, strict=True, description="A chase breaks off when its count of decisions without a new nearest distance exceeds this")
    stalemate_back_and_forth_weight: int = Field(..., ge=0, strict=True, description="What a decision counts on top of 1 when the subject stepped back onto a tile of its last four")
    hunt_switch_travel_share: float = Field(..., gt=0.0, le=1.0, description="A hunt leaves its quarry only for prey whose way takes less than this share of the way to the quarry")

    @model_validator(mode="after")
    def validate_bounds(self) -> "PursuitSettingsDefinition":
        """Reject a lower bound above the upper one."""
        if self.press_on_min > self.press_on_max:
            raise ValueError("press_on_min must not exceed press_on_max")
        return self


class GoalLandRow(BaseModel):
    """What the land costs one goal kind (`src.engine.land_cost`)."""
    model_config = ConfigDict(extra="forbid")
    priced: bool = Field(..., strict=True, description="False: the goal's score never carries the price of land")
    stay_ticks: int = Field(..., ge=0, strict=True, description="Ticks the goal keeps the body at its target, where the scorer sets none")


class HazardSettingsDefinition(CatalogBaseDefinition):
    """Schema for the pace of the terrain hazard drain: a one-record family like `defaults`, so the value is part of the catalog fingerprint (the run's identity).
    That every goal kind has a row is checked by `src.engine.land_cost`."""
    full_health_ticks: int = Field(..., gt=0, strict=True, description="Ticks in which a level 1.0 region takes a body's whole max_hp, before healing")
    goals: Dict[str, GoalLandRow] = Field(..., description="goal kind -> whether the land's price is taken off it, and its default stay")


class DecisionSettingsDefinition(CatalogBaseDefinition):
    """Schema for the numbers of the scored brain's comparison: a one-record family, so the values are part of the catalog fingerprint.
    The design's cross-checks run in `src.content.decision_settings`, which needs the arithmetic in `src.core.decision_bids`."""
    floor: float = Field(..., ge=0.0)
    danger_cap: float = Field(..., gt=0.0)
    struck_minimum: float = Field(..., ge=0.0)
    near_danger: float = Field(..., ge=0.0)
    harm_weaker: float = Field(..., ge=0.0, le=1.0)
    harm_equal: float = Field(..., ge=0.0, le=1.0)
    harm_one_stronger: float = Field(..., ge=0.0, le=1.0)
    harm_two_stronger: float = Field(..., ge=0.0, le=1.0)
    hurt_share_weight: float = Field(..., ge=0.0)
    engaged_distance_tiles: int = Field(..., ge=1, strict=True)
    caution_base: float = Field(..., gt=0.0)
    caution_safety_weight: float = Field(..., ge=0.0)
    dread_caution_max: float = Field(..., ge=0.0)
    flight_way_tiles: float = Field(..., gt=0.0)
    flight_blow_share: float = Field(..., ge=0.0, le=1.0)
    resolve_bravery_base: float = Field(..., ge=0.0)
    resolve_bravery_weight: float = Field(..., ge=0.0)
    resolve_stamina_base: float = Field(..., ge=0.0)
    resolve_stamina_weight: float = Field(..., ge=0.0)
    win_stronger: float = Field(..., ge=0.0)
    win_equal: float = Field(..., ge=0.0)
    win_one_weaker: float = Field(..., ge=0.0)
    win_two_weaker: float = Field(..., ge=0.0)
    head_start: float = Field(..., ge=0.0)
    grudge_max: float = Field(..., ge=0.0)
    carry_on_cap: float = Field(..., gt=0.0)
    pressing_need: float = Field(..., ge=0.0)
    at_hand_food_line: float = Field(..., ge=0.0)
    engage_motive_base: float = Field(..., ge=0.0)
    engage_motive_bravery_weight: float = Field(..., ge=0.0)
    engage_motive_stamina_weight: float = Field(..., ge=0.0)
    engage_motive_life_stage_factor: LifeStageFactors
    score_scale_goal: float = Field(..., gt=0.0)
    score_scale_adventure: float = Field(..., gt=0.0)
    hunger_need_floor: float = Field(..., ge=0.0)


class DangerSettingsDefinition(CatalogBaseDefinition):
    """Schema for the numbers of the town's answer to an attack: a one-record family like `defaults`, so the values are part of the catalog fingerprint."""
    alarm_hear_radius_tiles: int = Field(..., ge=1, strict=True, description="Outer bound on hearing a cry; not below the sight radius")
    cry_noise_level: str = Field(..., description="Noise a crying body gives off, on the signal ladder")
    danger_reports_max: int = Field(..., ge=1, strict=True, description="Reports one body holds; the oldest last_tick is evicted")
    danger_report_forget_ticks: int = Field(..., ge=1, strict=True, description="A report not refreshed for this many ticks is forgotten")
    report_merge_radius_tiles: int = Field(..., ge=0, strict=True, description="Places within this many tiles merge for a report that names no attacker")
    defend_far_factor: float = Field(..., ge=0.0, le=1.0, description="Closeness factor at the hearing edge")
    relation_factor: Dict[str, float] = Field(..., description="Factor by how the holder stands to the victim: same_faction, trusted, other, hostile; each in [0, 1]")
    cannot_win_factor: float = Field(..., ge=0.0, le=1.0, description="Factor when the attacker is known and judged impossible to overcome")
    life_stage_answer_factor: LifeStageFactors = Field(..., description="Factor on standing for one's side by life stage (the answer to a report, and the motive against a body whose only offence is that it attacked one's side): CHILD, ADULT, ELDER; each in [0, 1]")
    way_danger_tiles: int = Field(..., ge=0, strict=True, description="A known danger is priced when a way or its end comes within this many tiles of it")
    way_share_weaker_foe: float = Field(..., ge=0.0, le=1.0, description="Share of the health weight a weaker foe on the way costs")
    way_share_equal_foe: float = Field(..., ge=0.0, le=1.0, description="The same for an equal foe, and for one whose strength is not known")
    way_share_stronger_foe: float = Field(..., ge=0.0, le=1.0, description="The same for a stronger foe")
    critical_need_goals: Dict[str, Literal["hunger", "sleep_debt"]] = Field(..., description="The goals that meet a need, by goal kind: past the need's own line their way is never priced below the winner floor")

    @model_validator(mode="after")
    def validate_values(self) -> "DangerSettingsDefinition":
        """Keep every factor in [0, 1] (so a reported target never outscores a seen one), the noise level on the ladder and the cry reaching at least as far as sight."""
        if set(self.relation_factor) != {"same_faction", "trusted", "other", "hostile"} or not all(0.0 <= v <= 1.0 for v in self.relation_factor.values()):
            raise ValueError("relation_factor needs exactly same_faction, trusted, other and hostile, each in [0, 1]")
        if self.cry_noise_level not in SIGNAL_LEVELS:
            raise ValueError(f"cry_noise_level must be one of {SIGNAL_LEVELS}")
        if self.alarm_hear_radius_tiles < ENTITY_TARGET_PERCEPTION_RADIUS:
            raise ValueError(f"alarm_hear_radius_tiles must not be below the sight radius {ENTITY_TARGET_PERCEPTION_RADIUS}")
        return self


class PowerSettingsDefinition(CatalogBaseDefinition):
    """Schema for the power judgement's numbers: a one-record family like `defaults`, so the values are part of the catalog fingerprint (the run's identity)."""
    band_cuts: List[float] = Field(..., min_length=3, max_length=3, description="The three true_power cut points between the four power bands, strictly increasing")
    band_step: float = Field(..., gt=1.0, description="Factor per band of difference for posture scaling; above 1")
    basis_confidence: Dict[str, float] = Field(..., description="Confidence of a judgement per basis: observed, fought, kind_belief")
    condition_fraction: float = Field(..., gt=0.0, le=1.0, description="A body under this fraction of its max hp counts one band lower")
    company_radius_tiles: int = Field(..., ge=1, strict=True, description="Manhattan distance to the body whose company it is within which a companion counts: the other for its company, the observer for its own")
    company_enemy_radius_tiles: int = Field(..., ge=1, strict=True, description="Manhattan distance to the body it is judged against within which a companion counts too, on both sides")
    company_min_bodies: int = Field(..., ge=1, strict=True, description="Companions needed to count that side one band higher")
    outmatch_ratio: float = Field(..., gt=0.0, allow_inf_nan=False, description="Summed weight of the near hostiles (band_step to the band difference each) at which the subject counts itself outmatched")
    avoid_ratio: float = Field(..., gt=0.0, allow_inf_nan=False, description="A refused fight reads AVOID when the other's scaled power exceeds the actor's own times this")

    decisive_hp_fraction: float = Field(..., gt=0.0, le=1.0, description="Damage above this fraction of a max hp is decisive: taken from a species (a loss), or dealt to a body that dies (a kill)")

    @field_validator("band_cuts")
    @classmethod
    def validate_cuts(cls, v: List[float]) -> List[float]:
        """Reject cuts that are not finite, positive and strictly increasing."""
        if not all(math.isfinite(c) and c > 0 for c in v) or not all(a < b for a, b in zip(v, v[1:])):
            raise ValueError("band_cuts must be finite, positive and strictly increasing")
        return v

    @field_validator("basis_confidence")
    @classmethod
    def validate_confidence(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Reject a missing or extra basis, or a confidence outside [0, 1]."""
        if set(v) != {"observed", "fought", "kind_belief"} or not all(0.0 <= c <= 1.0 for c in v.values()):
            raise ValueError("basis_confidence needs exactly observed, fought and kind_belief, each in [0, 1]")
        return v


class ItemDefinition(CatalogBaseDefinition):
    """Schema for item definitions under the dynamic content catalog."""
    categories: List[str] = Field(..., description="Category tags (e.g. weapon, melee, material)")
    rarity: str = Field("COMMON", description="Item rarity")
    base_value: float = Field(..., ge=0.0, description="Base value in gold; required (a missing value is a gap, not a default of 0)")
    materials: List[str] = Field(default_factory=list, description="Materials composing this item")
    use_kind: Optional[str] = Field(None, description="Explicit runtime usage kind")
    used_by_action: Optional[str] = Field(None, description="The action row (data/content/actions) that takes this item: it uses one up (a kit) or puts it on (gear)")
    class_fit: List[str] = Field(default_factory=list, description="Explicit class fit tags")
    equipment_slot: Optional[str] = Field(None, description="Explicit equipment slot")
    weapon_type: Optional[str] = Field(None, description="Referenced WeaponTypeDefinition ID; required on an item of category weapon (checked at load)")
    food_class: Optional[str] = Field(None, description="Food class of an edible item: plant, meat or prepared (decision 44); a food item that omits it counts as prepared")
    hunger_recovery: Optional[float] = Field(None, ge=0.0, description="Hunger this item removes when eaten; a food item that omits it removes the default meal")
    quantity_by_size: Optional[Dict[str, int]] = Field(None, description="Units a dead body of each size band yields of this item (only for an item a body model or species yields)")
    rots_with_corpse: bool = Field(False, description="Whether a stack of this item leaves the world with the corpse that holds it (decay or rising) instead of falling to the ground")

    @field_validator("food_class")
    @classmethod
    def validate_food_class(cls, v: Optional[str]) -> Optional[str]:
        """Reject a food class outside the declared vocabulary."""
        if v is not None and v not in FOOD_CLASSES:
            raise ValueError(f"food_class must be one of {FOOD_CLASSES}")
        return v


class RecipeDefinition(CatalogBaseDefinition):
    """Schema for crafting and manufacturing recipes."""
    ingredients: Dict[str, int] = Field(..., description="Input item ingredients required (mapping of item_id to quantity)")
    required_service: Optional[str] = Field(None, description="Referenced ServiceProfileDefinition ID required")
    gold_cost: float = Field(0.0, ge=0.0, description="Required gold fee to craft")
    outputs: Dict[str, int] = Field(..., description="Resulting output items produced (mapping of item_id to quantity)")
    required_level: int = Field(1, ge=1, description="Required crafting skill level")


class RuntimeRegionDefinition(CatalogBaseDefinition):
    """Schema describing adventure progression, danger zones, and threat metadata."""
    danger_level: int = Field(0, ge=0, description="Threat danger index of the region")
    allowed_enemy_ids: List[str] = Field(default_factory=list, description="Referenced EnemyDefinition IDs allowed to spawn")
    resource_bias: Dict[str, float] = Field(default_factory=dict, description="Probability biases for different resource spawns")
    travel_cost: float = Field(0.0, ge=0.0, description="Gold or tick cost to travel to this region")
    biome: Optional[str] = Field(None, description="Primary biome of this runtime region")
    controlling_faction: Optional[str] = Field(None, description="Faction that owns or controls this region")


class BiomeDefinition(CatalogBaseDefinition):
    """Schema describing regional biomes, terrain profiles, and danger defaults."""
    themes: List[str] = Field(default_factory=list)
    terrain_mix: List[str] = Field(default_factory=list)
    common_materials: List[str] = Field(default_factory=list)
    default_factions: List[str] = Field(default_factory=list)
    danger_level: int = Field(0, ge=0)
    fertility: Optional[str] = Field(None, description="Land fertility band of the biome's wild land (low, medium, high); None declares none")
    grazing_cover: Optional[str] = Field(None, description="The resource kind of plant cover this biome's open land carries (a 'regrow' kind of the same fertility band); None: none")

    @field_validator("fertility")
    @classmethod
    def _fertility_is_a_band(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in FERTILITY_BANDS:
            raise ValueError(f"fertility must be one of {FERTILITY_BANDS}, got {v!r}")
        return v


class EcologyDefinition(CatalogBaseDefinition):
    """Schema tying together biomes, factions, populations, and resources into local ecologies."""
    biomes: List[str] = Field(default_factory=list)
    dominant_factions: List[str] = Field(default_factory=list)
    populations: List[str] = Field(default_factory=list)
    resources: List[str] = Field(default_factory=list)
    relationship_models: List[str] = Field(default_factory=list)
    services: List[str] = Field(default_factory=list)
