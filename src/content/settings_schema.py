"""Schemas of one-record settings families, beside ``src.content.schema`` (which is at its module length limit)."""
from __future__ import annotations

from dataclasses import fields
from types import MappingProxyType
from typing import (
    Annotated,
    Any,
    Dict,
    List,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Tuple,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from src.content.schema import PROPERTY_BANDS, SIGNAL_LEVELS, CatalogBaseDefinition
from src.core.cognition import CLASS_BUILDING, CLASS_NODE
from src.core.derived_stats import ATTRIBUTE_USE_TARGETS
from src.core.enums import LevelUpReason
from src.core.skills import SkillCategory, SkillEffect
from src.core.state import AttributeComponent
from src.core.strategic import ErrandAct

ATTRIBUTE_USES_FILE = "data/content/progression/attribute_uses.yaml"
#: The attributes a body has, from its record (the content file of attributes lacks some). The record grows at its end only: a name's place numbers its level-up draws.
ATTRIBUTE_NAMES = tuple(f.name for f in fields(AttributeComponent) if f.init)


class AttributeUsesError(ValueError):
    """The table of what an attribute point gives is missing or wrong; the message names the file and the row."""


def _row_name(index: int, attribute: Any, changes: Any) -> str:
    """How a message names a row of the table: its number from 1 and its pair."""
    return f"row {index + 1} ({attribute} -> {changes})"


class AttributeUseRow(BaseModel):
    """One use of an attribute, of the way ``adds`` or ``quickens``. A way owns its fields and their checks."""
    model_config = ConfigDict(extra="forbid")
    attribute: str
    changes: str
    how: Literal["adds", "quickens"]
    per_point: Optional[float] = Field(None, strict=True, allow_inf_nan=False, description="adds only: added per point above counted_from")
    counted_from: int = Field(..., strict=True, description="points up to here add nothing: 0 or 5")
    most: Optional[float] = Field(None, strict=True, allow_inf_nan=False, description="adds: the most the row may add; quickens: the most the factor may be")
    half_at: Optional[float] = Field(None, gt=0.0, strict=True, allow_inf_nan=False, description="quickens only: the points above counted_from at which half of one whole factor is added")

    @field_validator("attribute")
    @classmethod
    def validate_attribute(cls, value: str) -> str:
        """An attribute of the body."""
        if value not in ATTRIBUTE_NAMES:
            raise ValueError(f"unknown attribute {value!r}; a body has {list(ATTRIBUTE_NAMES)}")
        return value

    @field_validator("changes")
    @classmethod
    def validate_changes(cls, value: str) -> str:
        """A target some code asks for."""
        if value not in ATTRIBUTE_USE_TARGETS:
            raise ValueError(f"unknown target {value!r}; code asks for {list(ATTRIBUTE_USE_TARGETS)}")
        return value

    @field_validator("counted_from")
    @classmethod
    def validate_counted_from(cls, value: int) -> int:
        """From the first point, or from the start value of a body."""
        if value not in (0, 5):
            raise ValueError(f"counted_from is 0 or 5, not {value}")
        return value

    @model_validator(mode="after")
    def validate_way(self) -> "AttributeUseRow":
        """Each way has its own numbers, and quickness is changed by ``quickens`` alone."""
        if (self.how == "quickens") != (self.changes == "quickness"):
            raise ValueError(f"the way {self.how!r} does not change {self.changes!r}: quickness is changed by 'quickens' and nothing else is")
        if self.how == "quickens":
            if self.per_point is not None or self.half_at is None or self.most is None or self.most < 1.0:
                raise ValueError("quickens needs half_at and most (at least 1), and no per_point")
            return self
        if self.per_point is None or self.half_at is not None:
            raise ValueError("adds needs per_point, and no half_at")
        if self.most is not None and self.most * self.per_point < 0:
            raise ValueError(f"most {self.most} has the other sign than per_point {self.per_point}")
        if self.changes == "sense_reach" and self.per_point < 0:
            raise ValueError(f"{self.changes} is never taken away: per_point {self.per_point} is below 0")
        return self


def check_attribute_use_rows(rows: Sequence[Any]) -> None:
    """Across the rows: a pair of attribute and target stands once, and one target is changed one way only."""
    pairs: set = set()
    ways: dict = {}
    for index, row in enumerate(rows):
        name = _row_name(index, row.attribute, row.changes)
        if (row.attribute, row.changes) in pairs:
            raise ValueError(f"{name}: this pair of attribute and target stands twice")
        pairs.add((row.attribute, row.changes))
        if ways.setdefault(row.changes, row.how) != row.how:
            raise ValueError(f"{name}: {row.changes} already has the way {ways[row.changes]!r}, not {row.how!r}")


class AttributeUsesDefinition(CatalogBaseDefinition):
    """Schema for what an attribute point gives: a one-record family, so the amounts are part of the catalog fingerprint."""
    uses: List[AttributeUseRow] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_rows(self) -> "AttributeUsesDefinition":
        """The checks that need more than one row."""
        check_attribute_use_rows(self.uses)
        return self


def attribute_uses_error_text(item: Mapping[str, Any], err: Exception) -> str:
    """The file, and each fault with its row, of a rejected attribute uses record."""
    if not isinstance(err, ValidationError):
        return f"{ATTRIBUTE_USES_FILE}: {err}"
    faults: List[str] = []
    for fault in err.errors():
        loc = fault["loc"]
        where = ".".join(str(part) for part in loc)
        if len(loc) >= 2 and loc[0] == "uses" and isinstance(loc[1], int):
            row = item["uses"][loc[1]]
            row = row if isinstance(row, Mapping) else {}
            field = ".".join(str(part) for part in loc[2:]) or "the row"
            where = f"{_row_name(loc[1], row.get('attribute'), row.get('changes'))}, {field}"
        faults.append(f"{where}: {fault['msg']}" if where else fault["msg"])
    return f"{ATTRIBUTE_USES_FILE}: " + "; ".join(faults)


BLOW_SETTINGS_FILE = "data/content/combat/blow_settings.yaml"


class BlowSettingsError(ValueError):
    """The numbers of a blow are missing or wrong; the message names the file."""


class BlowSettingsDefinition(CatalogBaseDefinition):
    """Schema for the numbers of a blow: a one-record family, so the values are part of the catalog fingerprint."""
    first_magic_attack: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="magic attack before any attribute")
    first_magic_defence: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="magic defence before any attribute")
    full_readiness: float = Field(..., gt=0.0, strict=True, allow_inf_nan=False, description="the readiness a blow takes, and from which a body may act")
    readiness_per_tick: float = Field(..., gt=0.0, strict=True, allow_inf_nan=False, description="readiness gained a tick before quickness")
    blow_stamina_cost: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="stamina a plain blow takes")
    area_blow_stamina_cost: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="stamina an area blow takes")
    stamina_between_blows: Literal["none", "returns"] = Field(..., description="whether stamina returns while the readiness bar, filling, is not full")
    first_graze_chance: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False, description="chance to be only grazed before attributes, gear, skills and traits")
    most_graze_chance: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False, description="the limit of that chance from everything together")
    grazed_damage_share: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False, description="share of a blow's damage a graze does")
    never_grazed: Tuple[str, ...] = Field(..., description="conditions, by the names the code knows (src/engine/graze.py), under which a body is never grazed")
    trait_graze_chances: Dict[str, Annotated[float, Field(strict=True, allow_inf_nan=False)]] = Field(..., description="what a trait, by name, adds to the chance to be only grazed")


class SkillElementError(ValueError):
    """A skill row names an element it may not have; the message names the file and the row."""


def check_skill_elements(skills: Mapping[str, Any], elements: Mapping[str, Any]) -> None:
    """An element stands on a magical row only, and is one the content file of elements declares."""
    for skill_id, row in skills.items():
        if row.element is None:
            continue
        where = f"data/content/progression/skills.yaml: row {skill_id!r}"
        if row.category is not SkillCategory.MAGICAL:
            raise SkillElementError(f"{where}: element {row.element!r} stands on a magical row only")
        if row.element not in elements:
            raise SkillElementError(f"{where}: unknown element {row.element!r}; data/content/foundation/elements.yaml declares {sorted(elements)}")


class UpkeepSettingsDefinition(CatalogBaseDefinition):
    """Schema for the period of a town's debts and building upkeep: a one-record family, so the value is part of the catalog fingerprint."""
    period_ticks: int = Field(..., ge=1, strict=True, description="Ticks of game time between two upkeep passes")


class ItemSortWeightsDefinition(CatalogBaseDefinition):
    """Schema for the weight of one unit of an item that declares none, by its sort: a one-record family, so the values are part of the catalog fingerprint."""
    armor: float = Field(..., ge=0.0, description="Weight of an armour item")
    weapon: float = Field(..., ge=0.0, description="Weight of a weapon item")
    consumable: float = Field(..., ge=0.0, description="Weight of a consumable item")
    currency: float = Field(..., ge=0.0, description="Weight of a unit of currency")
    other: float = Field(..., ge=0.0, description="Weight of every other item")


class WalkingSettingsDefinition(CatalogBaseDefinition):
    """Schema for what a load does to a step: a one-record family, so the values are part of the catalog fingerprint."""
    capacity_base: float = Field(..., gt=0.0, description="What a medium body of the floor strength can carry")
    capacity_per_strength: float = Field(..., ge=0.0, description="Capacity added per point of strength above the floor")
    capacity_strength_floor: int = Field(..., ge=0, strict=True, description="Strength from which capacity grows")
    size_factor: Dict[str, float] = Field(..., description="Capacity factor by body model size: small, medium, large")
    load_free_share: float = Field(..., ge=0.0, description="Share of capacity up to which a load slows nothing")
    load_full_share: float = Field(..., gt=0.0, description="Share of capacity at which the slowing is complete")
    load_full_factor: float = Field(..., ge=1.0, description="A step at a full load takes this many times as long")
    claim_wait_credit_max: int = Field(..., ge=0, strict=True, description="Most ticks of waiting that count towards having started for a contested tile first")
    walk_price: float = Field(..., ge=0.0, description="Stamina a walked tile costs, and each body of a swap of places")
    run_price: float = Field(..., gt=0.0, description="Stamina a running tile costs")
    run_factor: float = Field(..., gt=0.0, le=1.0, description="A running tile takes this many times the walking ticks, never under one tick")
    breath_weight: float = Field(..., gt=0.0, description="How much spent breath weighs against the haste of a move when a body chooses to run a tile")

    @model_validator(mode="after")
    def validate_values(self) -> "WalkingSettingsDefinition":
        """Reject a size table that misses or adds a size, a factor that is not positive, and a free share that is not below the full one."""
        if set(self.size_factor) != set(PROPERTY_BANDS) or not all(v > 0 for v in self.size_factor.values()):
            raise ValueError("size_factor needs exactly small, medium and large, each above 0")
        if self.load_free_share >= self.load_full_share:
            raise ValueError("load_free_share must be below load_full_share")
        return self


class BodyStateDefinition(CatalogBaseDefinition):
    """Schema for one body state: entered and left by a measure of the body, with its effect on the pace. The rows are part of the catalog fingerprint."""
    measure: Literal["health_share", "stamina_points"] = Field(..., description="What is read on the body")
    worse_when: Literal["below", "above"] = Field(..., description="Which side of the thresholds is worse")
    enter: float = Field(..., ge=0.0, description="Held once the measure is strictly worse than this")
    leave: float = Field(..., ge=0.0, description="Left once the measure is this good or better")
    pace: float = Field(..., ge=1.0, description="A step takes this many times as long")
    bars_skills: bool = Field(False, description="A body holding the state is offered no skill and may use none")

    @model_validator(mode="after")
    def validate_thresholds(self) -> "BodyStateDefinition":
        """Reject a share above 1, and a leave threshold on the worse side of the enter threshold."""
        if self.measure == "health_share" and max(self.enter, self.leave) > 1.0:
            raise ValueError("a share threshold must be at most 1")
        low, high = (self.enter, self.leave) if self.worse_when == "below" else (self.leave, self.enter)
        if low > high:
            raise ValueError("leave must not be worse than enter")
        return self


WOUND_KINDS_FILE = "data/content/combat/wound_kinds.yaml"


class WoundKindsError(ValueError):
    """The kinds of wound are missing or wrong; the message names the file."""


class WoundWeakening(BaseModel):
    """What a wound takes from the body, each number times the blow's share of full health."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    attack: float = Field(..., ge=0.0, allow_inf_nan=False)
    defence: float = Field(..., ge=0.0, allow_inf_nan=False)
    largest_health: float = Field(..., ge=0.0, allow_inf_nan=False)


class WoundKindRow(BaseModel):
    """One kind of wound (see the data file for what each field means)."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(..., min_length=1)
    display_name: str = Field(..., min_length=1)
    made_by: Tuple[str, ...] = Field(..., min_length=1)
    from_share: float = Field(..., gt=0.0, le=1.0, strict=True, allow_inf_nan=False)
    heal_ticks: int = Field(..., ge=1, strict=True)
    weakens: WoundWeakening
    scar_share: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False)
    default: bool = False


class WoundKindsDefinition(CatalogBaseDefinition):
    """Schema for the kinds of wound and the numbers of the wound rule: a one-record family, so the values are part of the catalog fingerprint."""
    rest_factor: int = Field(..., ge=1, strict=True, description="How many times as fast a wound heals asleep or resting")
    most_scars: int = Field(..., ge=0, strict=True, description="The most scars a body holds")
    cover_health_share: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False, description="Health share below which a body seeks cover from a ranged foe")
    cover_wound_severity: float = Field(..., gt=0.0, strict=True, allow_inf_nan=False, description="Summed severity of wounds from which a body seeks cover from a ranged foe")
    guard_wound_severity: float = Field(..., gt=0.0, strict=True, allow_inf_nan=False, description="Summed severity of wounds from which a protector guards an ally")
    kinds: Tuple[WoundKindRow, ...] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_kinds(self) -> "WoundKindsDefinition":
        """One row of an id, one default, and the default starts at the smallest from_share."""
        ids = [row.id for row in self.kinds]
        if len(set(ids)) != len(ids):
            raise ValueError(f"a wound kind stands twice: {ids}")
        defaults = [row for row in self.kinds if row.default]
        if len(defaults) != 1:
            raise ValueError(f"exactly one wound kind is the default, not {[row.id for row in defaults]}")
        if defaults[0].from_share != min(row.from_share for row in self.kinds):
            raise ValueError(f"the default row {defaults[0].id!r} must start at the smallest from_share")
        return self


class BodyRequirement(BaseModel):
    """One thing required of a body, one of four words: a natural trait or body part, a least attribute, an earlier skill, or a wits band (that band or a higher one). Read by ``src.content.requirements``."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    trait: Optional[str] = Field(None, min_length=1)
    attribute: Optional[str] = Field(None, min_length=1)
    at_least: Optional[int] = Field(None, ge=1, strict=True, description="Least value; with attribute only")
    skill: Optional[str] = Field(None, min_length=1)
    wits: Optional[str] = Field(None, min_length=1)

    @model_validator(mode="after")
    def validate_one_word(self) -> "BodyRequirement":
        """Exactly one word, at_least exactly with an attribute, and a wits band of the coarse vocabulary."""
        words = [w for w in (self.trait, self.attribute, self.skill, self.wits) if w is not None]
        if len(words) != 1:
            raise ValueError(f"a requirement is exactly one of trait, attribute, skill, wits; got {len(words)}")
        if (self.attribute is None) != (self.at_least is None):
            raise ValueError("at_least goes with an attribute, and only with one")
        if self.wits is not None and self.wits not in PROPERTY_BANDS:
            raise ValueError(f"wits must be one of {list(PROPERTY_BANDS)}; got {self.wits!r}")
        return self


class SkillDefinition(CatalogBaseDefinition):
    """Schema for one skill (data/content/progression/skills.yaml says what each field means). Every field is written out; the rows are part of the catalog fingerprint."""
    display_name: str = Field(..., min_length=1, description="Shown name")
    description: str = Field(..., min_length=1, description="Shown text, without numbers")
    effect: SkillEffect = Field(..., description="What the skill does")
    category: SkillCategory = Field(..., description="Physical or magical")
    element: Optional[str] = Field(None, min_length=1, description="An element of the content file of elements, on a magical row only")
    power: float = Field(..., gt=0.0, description="Factor of a blow, or the evasion added")
    cost: int = Field(..., ge=0, strict=True, description="Stamina one use takes")
    cooldown: int = Field(..., ge=0, strict=True, description="Ticks before the next use")
    range: int = Field(..., ge=1, strict=True, description="Tiles the blow reaches")
    swing_share: Optional[float] = Field(None, gt=0.0, lt=1.0, strict=True, allow_inf_nan=False, description="This skill's own share of the time between two blows that its swing takes")
    requires: Tuple[BodyRequirement, ...] = Field(..., description="What a body must have to learn it; every entry must hold")


class AskSettingsDefinition(CatalogBaseDefinition):
    """Schema for the values of asking somebody for help: a one-record family like `blocker_settings`."""
    wait_days: int = Field(..., ge=1, strict=True, description="Days of game time before the same body is asked again")
    max_entries: int = Field(..., ge=1, strict=True, description="Safety cap on one asker's ask memory; a drop is counted")
    helpers_per_task: int = Field(..., ge=1, strict=True, description="Live agreements for one task at which the asker stops asking for it")
    help_bid_base: float = Field(..., ge=0.0, strict=True, description="A helper's score for the walk to the told place before trust")
    help_bid_per_trust: float = Field(..., ge=0.0, strict=True, description="Added to that score at full trust in the asker")


# The known-place classes an errand may go to: keys of ``core.cognition.PLACE_ID_PREFIX``.
ERRAND_PLACE_CLASSES = (CLASS_BUILDING, CLASS_NODE)


class CuriosityOptionRow(BaseModel):
    """One thing the curiosity goal may go to a known place for."""
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., min_length=1)
    drive: str = Field(..., min_length=1, description="the drive profile word that pulls the body to it")
    act: ErrandAct = Field(..., description="what is done there")
    places: List[str] = Field(..., min_length=1, description="the known-place classes it may go to (explore: looks for)")
    stale_ticks: int = Field(..., ge=1, strict=True, description="a place seen this long ago or longer is worth going to")
    reach_base: float = Field(0.0, ge=0.0, description="visit only: tiles the body will go before the drive")
    reach_per_drive: float = Field(0.0, ge=0.0, description="visit only: tiles added per unit of drive")
    nearby_tiles: float = Field(..., ge=0.0, description="the reach of 'how little is new nearby'")
    fear_tiles: float = Field(0.0, ge=0.0, description="visit only: a held danger report this near a place makes it cost more")
    fear_cost: float = Field(0.0, ge=0.0, description="visit only: tiles added to the cost of a feared place")
    give_up_ticks: int = Field(0, ge=0, strict=True, description="explore and ask: ticks the errand may take before it is spent")
    talk_tiles: int = Field(0, ge=0, strict=True, description="ask only: how near the asker must be to hear")
    bid_per_bravery: float = Field(0.0, ge=0.0, description="added to the bid per unit of bravery above neutral_bravery, taken off below it")

    @model_validator(mode="after")
    def validate_act_fields(self) -> "CuriosityOptionRow":
        """A visit must give its reach and fear numbers, an explore its time, an ask its time and talking distance."""
        timed = {ErrandAct.EXPLORE: ("give_up_ticks",), ErrandAct.ASK: ("give_up_ticks", "talk_tiles")}
        if self.act in timed:
            needed: Tuple[str, ...] = timed[self.act]
        else:
            needed = ("reach_base", "reach_per_drive", "fear_tiles", "fear_cost")
        missing = [name for name in needed if name not in self.model_fields_set]
        if missing:
            raise ValueError(f"errand option {self.id!r}: act {self.act.value!r} needs {', '.join(missing)}")
        short = [name for name in timed.get(self.act, ()) if getattr(self, name) < 1]
        if short:
            raise ValueError(f"errand option {self.id!r}: {', '.join(short)} must be at least 1")
        return self

    @field_validator("places")
    @classmethod
    def validate_places(cls, places: List[str], info: ValidationInfo) -> List[str]:
        """Reject a class an errand cannot go to, naming the row and the class."""
        for place_class in places:
            if place_class not in ERRAND_PLACE_CLASSES:
                raise ValueError(f"errand option {info.data.get('id')!r}: unknown place class {place_class!r} (known: {', '.join(ERRAND_PLACE_CLASSES)})")
        return places


class ErrandSettingsDefinition(CatalogBaseDefinition):
    """Schema for the errand step's numbers: a one-record family, so the values are part of the catalog fingerprint."""
    look_ticks: int = Field(..., ge=1, strict=True, description="ticks a body stands at a place before a look is done")
    rest_ticks: int = Field(..., ge=1, strict=True, description="ticks an ended errand's place is left alone")


class RecoverSettingsDefinition(CatalogBaseDefinition):
    """Schema for the recover goal's stamina lines and bid weights: a one-record family like `defaults`, so the values are part of the catalog fingerprint (the run's identity). The health lines are the injured body state's."""
    stamina_start: float = Field(..., ge=0.0, le=1.0, description="Below this stamina share a body starts to recover")
    stamina_end: float = Field(..., ge=0.0, le=1.0, description="A recovering body is not done below this stamina share")
    health_weight: float = Field(..., ge=0.0, description="The recover bid's weight of the missing health share")
    stamina_weight: float = Field(..., ge=0.0, description="The recover bid's weight of the missing stamina share")


class CuriositySettingsDefinition(CatalogBaseDefinition):
    """Schema for what the curiosity goal bids and goes for: a one-record family, so the values are part of the catalog fingerprint."""
    bid_base: float = Field(..., ge=0.0, description="the curiosity bid before the pull")
    bid_per_pull: float = Field(..., ge=0.0, description="added per unit of drive times dullness")
    bid_cap: float = Field(..., ge=0.0, description="the most the curiosity goal bids")
    neutral_bravery: float = Field(..., ge=0.0, le=1.0, description="the bravery that neither raises nor lowers a bid")
    options: List[CuriosityOptionRow] = Field(..., min_length=1)


class CoinSettingsDefinition(CatalogBaseDefinition):
    """Schema for the coin a body keeps back, how much it wants coin and the shops' price spread: a one-record family."""
    coin_reserve_meals: int = Field(..., ge=0, strict=True, description="coin a body wants to hold, in inn meals")
    coin_want_base: float = Field(..., ge=0.0, description="share of the shortfall wanted with no wealth drive")
    coin_want_per_drive: float = Field(..., ge=0.0, description="added per unit of wealth drive")
    shop_buy_price_factor: float = Field(..., gt=0.0, description="what a shop asks for a unit, as a share of its value")
    shop_sell_price_factor: float = Field(..., gt=0.0, description="what a shop pays for a unit, as a share of its value")


class GearOptionRow(BaseModel):
    """One way the gear goal may get better gear."""
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., min_length=1)
    act: ErrandAct = Field(..., description="what is done at the place")
    places: List[str] = Field(..., min_length=1, description="the building kinds the way goes to")
    serves: Optional[str] = Field(None, min_length=1, description="the action the place's sign must show")
    bid_base: float = Field(..., ge=0.0, description="the bid before the gain")
    bid_per_gain: float = Field(..., ge=0.0, description="added per point of gear gain")
    bid_cap: float = Field(..., ge=0.0, description="the most this way bids")


class GearSettingsDefinition(CatalogBaseDefinition):
    """Schema for the gear goal's ways: a one-record family, so the values are part of the catalog fingerprint."""
    options: List[GearOptionRow] = Field(..., min_length=1)


class StrengthOptionRow(BaseModel):
    """One way the strength goal may make a body stronger."""
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., min_length=1)
    act: ErrandAct = Field(..., description="what is done")
    drives: List[str] = Field(..., min_length=1, description="the drives that pull a body this way; the largest counts")
    bid_base: float = Field(..., ge=0.0, description="the bid before the gain")
    bid_per_gain: float = Field(..., ge=0.0, description="added per level of gain beyond the first")
    bid_cap: float = Field(..., ge=0.0, description="the most this way bids")
    give_up_ticks: int = Field(..., ge=1, strict=True, description="ticks the errand may take before it is spent")


#: Mirrors of ``engine.evolution.xp_multiplier`` for a rested body (a code constant) and of the first level's step (``progression_settings.xp_curve_base``). A schema validator sees only its
#: own record and may not import the engine, so they are repeated here; ``tests/unit/content/test_strength_settings.py`` holds them to the real ones.
RESTED_XP_MULTIPLIER = 1.5
FIRST_LEVEL_STEP = 100


class LessonValues(BaseModel):
    """What one lesson costs and gives."""
    model_config = ConfigDict(extra="forbid")
    price: int = Field(..., ge=0, strict=True, description="coin the student pays the teacher")
    xp: int = Field(..., ge=1, strict=True, description="the most experience one lesson gives, before the rested multiplier")
    talk_tiles: int = Field(..., ge=1, strict=True, description="how near the student must be to the teacher")

    @model_validator(mode="after")
    def validate_xp(self) -> "LessonValues":
        """A rested lesson must stay under the first level's step, so one lesson is never a whole level."""
        if self.xp * RESTED_XP_MULTIPLIER >= FIRST_LEVEL_STEP:
            raise ValueError(f"lesson xp x {RESTED_XP_MULTIPLIER} must be under {FIRST_LEVEL_STEP}")
        return self


class StrengthActValues(BaseModel):
    """The numbers of each act of the strength goal."""
    model_config = ConfigDict(extra="forbid")
    lesson: LessonValues


class StrengthSettingsDefinition(CatalogBaseDefinition):
    """Schema for the strength goal's ways and acts: a one-record family, so the values are part of the catalog fingerprint."""
    options: List[StrengthOptionRow] = Field(..., min_length=1)
    acts: StrengthActValues


#: The aptitude field (``AptitudeComponent``) that multiplies the points of each attribute.
APTITUDE_OF: Mapping[str, str] = MappingProxyType({
    "strength": "str_apt", "agility": "agi_apt", "vitality": "vit_apt", "endurance": "end_apt", "intelligence": "int_apt",
    "spirit": "spi_apt", "wisdom": "wis_apt", "perception": "per_apt", "charisma": "cha_apt",
})

#: The reasons that push by one signal of the body times a data row; kind, taste and chance push each attribute by itself.
SIGNAL_REASONS = (LevelUpReason.TEMPERAMENT, LevelUpReason.FIGHTS, LevelUpReason.FLIGHTS, LevelUpReason.WOUNDS)

Share = Annotated[float, Field(ge=0.0, le=1.0, strict=True)]
Push = Annotated[float, Field(ge=-1.0, le=1.0, strict=True)]


class LevelUpChoiceValues(BaseModel):
    """The numbers of a body's choice of where its level-up points go (src/engine/level_up_choice.py)."""
    model_config = ConfigDict(extra="forbid")
    open_attributes: List[str] = Field(..., min_length=1, description="The attributes open to choice, in the order that breaks a tie")
    push: Dict[LevelUpReason, Dict[str, Push]] = Field(..., description="Signal reason -> how far it moves each open attribute at full strength")
    taste: Share = Field(..., description="The most the inborn taste pushes either way, for each attribute by itself")
    chance: Share = Field(..., description="The most chance pushes either way, for each attribute by itself")
    kind_push: Dict[str, Push] = Field(..., description="A species' attribute tendency word -> its push")
    kind_word: Dict[str, str] = Field(default_factory=dict, description="Open attribute -> the name a species' attribute_tendencies uses for it, when that is not the attribute's own")
    wits: Dict[str, Dict[LevelUpReason, Share]] = Field(..., description="Wits band -> reason -> the multiplier of that reason")
    least_weight: float = Field(..., gt=0.0, le=1.0, strict=True, description="The least 1 + pushes can come to")
    height_ratio: float = Field(..., gt=0.0, strict=True, description="An attribute over this many times the average of the other open ones is slowed")
    fights_full_at: int = Field(..., ge=1, strict=True, description="This many remembered fight outcomes give the fights reason its full strength")
    wounds_full_at: int = Field(..., ge=1, strict=True, description="This many unhealed wounds give the wounds reason its full strength")
    least_reason: float = Field(..., ge=0.0, le=2.0, strict=True, description="The least difference of push for a reason to be named")
    rounding_step: float = Field(..., gt=0.0, lt=1.0, strict=True, description="How far the number that rounds a level's points moves from one level to the next")
    rounding_least: float = Field(..., gt=0.0, lt=1.0, strict=True, description="The least that number can come to")

    @model_validator(mode="after")
    def validate_rows(self) -> "LevelUpChoiceValues":
        """Push rows cover the signal reasons and exactly the open attributes; the wits rows are the three bands with every reason."""
        opened = set(self.open_attributes)
        if len(opened) != len(self.open_attributes):
            raise ValueError(f"open_attributes repeats a name: {self.open_attributes}")
        if set(self.kind_word) - opened:
            raise ValueError(f"kind_word names attributes that are not open: {sorted(set(self.kind_word) - opened)}")
        if set(self.push) != set(SIGNAL_REASONS) or any(set(row) != opened for row in self.push.values()):
            raise ValueError(f"push needs one row for each of {[r.value for r in SIGNAL_REASONS]}, each covering exactly {sorted(opened)}")
        if set(self.wits) != set(PROPERTY_BANDS) or any(set(row) != set(LevelUpReason) for row in self.wits.values()):
            raise ValueError(f"wits needs the bands {list(PROPERTY_BANDS)}, each with every reason")
        if set(self.kind_push) != set(SIGNAL_LEVELS):
            raise ValueError(f"kind_push needs a push for each of {list(SIGNAL_LEVELS)}, and no other word")
        return self


class BirthRankValues(BaseModel):
    """One rank of talent a body can be born with."""
    model_config = ConfigDict(extra="forbid")
    name: str = Field(..., min_length=1, description="The rank's name, as a saved body and the birth event carry it")
    odds: int = Field(..., ge=0, strict=True, description="This rank's weight in a body's own roll")
    extra_points: int = Field(..., ge=0, strict=True, description="Attribute points it adds to every level")


class BirthTalentValues(BaseModel):
    """The ranks of talent and the family rule (src/content_semantics/birth_talent.py)."""
    model_config = ConfigDict(extra="forbid")
    ranks: List[BirthRankValues] = Field(..., min_length=1, description="The ranks, lowest first")
    takes_after_better: Share = Field(..., description="The chance that a child takes after its better parent, else the other one")
    keeps_rank: Share = Field(..., description="The chance that the child gets the rank that parent hands on, else one rank less")
    highest_handed_on: str = Field(..., description="The highest rank a parent hands on")

    @model_validator(mode="after")
    def validate_ranks(self) -> "BirthTalentValues":
        """One name a row, the first row adds nothing, extra points rise, some rank can be rolled, the highest handed on is a row."""
        names = [row.name for row in self.ranks]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f"ranks has two rows of one name: {repeated}")
        first = self.ranks[0]
        if first.extra_points:
            raise ValueError(f"the first rank {first.name!r} has extra_points {first.extra_points}; a body without a gift reads as it, so it adds nothing")
        for lower, higher in zip(self.ranks, self.ranks[1:]):
            if higher.extra_points <= lower.extra_points:
                raise ValueError(f"rank {higher.name!r} has extra_points {higher.extra_points}, not above the {lower.extra_points} of {lower.name!r} before it")
        if not any(row.odds for row in self.ranks):
            raise ValueError(f"no rank has odds above 0: {names}")
        if self.highest_handed_on not in names:
            raise ValueError(f"highest_handed_on {self.highest_handed_on!r} is none of the ranks {names}")
        return self


class BirthTraitValues(BaseModel):
    """One trait a body can be born with (src/content_semantics/birth_talent.py)."""
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., min_length=1, description="The trait's id, as a saved body and the birth event carry it")
    stat: Literal["physical_attack", "physical_defence", "largest_health"] = Field(..., description="The stat it changes, named as the attribute table names its targets")
    share: float = Field(..., gt=-1.0, allow_inf_nan=False, description="The part of the stat it adds (below 0: takes away)")
    score: int = Field(..., strict=True, description="What it adds to the potential")
    appears: Share = Field(..., description="The chance that a body is born with it by itself")
    handed_on: Share = Field(..., description="The chance that one parent who has it hands it on")
    kinds: List[str] = Field(..., description="The species it is for; empty = all")
    draw: int = Field(..., ge=7, le=84, strict=True, description="Its own draw number, never given to another trait")


#: The one record of the progression settings family.
PROGRESSION_SETTINGS_ID = "progression_settings"


class ProgressionSettingsError(ValueError):
    """The catalog has no valid progression settings record, or a species row does not fit it; the message names the file."""


class ProgressionSettingsDefinition(CatalogBaseDefinition):
    """Schema for the levelling values (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA; owner #1045 7367991071): the XP curve, the combat XP grants (step 2: fight XP and the kill bonus) and the level-up gains.
    A one-record family like `perception_settings`, so the values are part of the catalog fingerprint (the run's identity). Read through the warmed catalog by `src.content.progression_settings`."""
    xp_curve_base: int = Field(..., ge=1, strict=True, description="XP to reach the next level = int(xp_curve_base * level ** xp_curve_exponent)")
    xp_curve_exponent: float = Field(..., gt=0.0, strict=True, description="The curve's exponent")
    xp_required_at_level_zero: int = Field(..., ge=1, strict=True, description="XP needed when the level is 0 or below")
    # Combat XP (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): read by src/progression/combat_xp.py.
    fight_xp_base: int = Field(..., ge=0, strict=True, description="Fight XP per counted opponent at factor 1, to a body alive when its fight ends")
    fight_quiet_ticks: int = Field(..., ge=1, strict=True, description="A fight ends for a body after this many ticks with no blow (or once every opponent is gone)")
    fight_xp_max_opponents: int = Field(..., ge=1, strict=True, description="At most this many opponents, in first-blow order, count toward one fight grant")
    kill_xp_bonus: int = Field(..., ge=0, strict=True, description="The killer's bonus at factor 1, on top of its fight XP (the KILL_REWARD transfer)")
    # TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL: one fight's factor sum is capped (required key; null = no cap, the exact revert).
    fight_xp_max_factor_sum: Optional[float] = Field(..., gt=0.0, strict=True, description="Cap on one fight grant's sum of opponent factors: fight XP = fight_xp_base x min(sum, cap); null = no cap")
    level_factor_min: float = Field(..., gt=0.0, strict=True, description="Lower clamp of opp_level / own_level")
    level_factor_max: float = Field(..., gt=0.0, strict=True, description="Upper clamp of opp_level / own_level")
    band_weight: Dict[str, float] = Field(..., description="Weight of each species power band (small, medium, large); each > 0")
    band_factor_min: float = Field(..., gt=0.0, strict=True, description="Lower clamp of band_weight[opp] / band_weight[own]")
    band_factor_max: float = Field(..., gt=0.0, strict=True, description="Upper clamp of band_weight[opp] / band_weight[own]")
    level_up_choice: LevelUpChoiceValues = Field(..., description="How a body places the points of its open attributes")
    birth_talent: BirthTalentValues = Field(..., description="The ranks of talent a body is born with and how a child takes after a parent")
    birth_traits: List[BirthTraitValues] = Field(..., description="The traits a body can be born with")
    most_traits: int = Field(..., ge=0, strict=True, description="The most traits one body has")
    attribute_gain_per_level: Dict[str, int] = Field(..., description="Attribute gain per level, times aptitude: any attribute names, each an integer >= 0; their sum is the points a level of a kind without its own points_a_level")
    skill_unlocks: Dict[int, List[str]] = Field(..., description="Level -> the skill ids offered from that level on")
    largest_stamina_base: float = Field(..., gt=0.0, strict=True, description="The largest stamina of a body with no endurance above the counted-from point")
    largest_stamina_per_endurance: float = Field(..., ge=0.0, strict=True, description="Largest stamina per endurance point above the counted-from point")
    largest_stamina_counted_from: int = Field(..., ge=0, strict=True, description="Endurance above this counts")

    @field_validator("band_weight")
    @classmethod
    def validate_band_weight(cls, value: Dict[str, float]) -> Dict[str, float]:
        """Exactly the power bands (PROPERTY_BANDS), each a number > 0."""
        if set(value) != set(PROPERTY_BANDS):
            raise ValueError(f"band_weight keys must be exactly {list(PROPERTY_BANDS)}; got {sorted(value)}")
        bad = {k: v for k, v in value.items() if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0}
        if bad:
            raise ValueError(f"band_weight values must be numbers > 0; got {bad}")
        return {k: float(v) for k, v in value.items()}

    @model_validator(mode="after")
    def validate_clamps(self) -> "ProgressionSettingsDefinition":
        """Each clamp's min is at most its max."""
        if self.level_factor_min > self.level_factor_max:
            raise ValueError(f"level_factor_min {self.level_factor_min} > level_factor_max {self.level_factor_max}")
        if self.band_factor_min > self.band_factor_max:
            raise ValueError(f"band_factor_min {self.band_factor_min} > band_factor_max {self.band_factor_max}")
        return self

    @model_validator(mode="after")
    def validate_birth_traits(self) -> "ProgressionSettingsDefinition":
        """One row a trait id and one a draw number. A trait's kinds are checked against the species at catalog load."""
        for column, values in (("id", [row.id for row in self.birth_traits]), ("draw", [row.draw for row in self.birth_traits])):
            repeated = sorted({value for value in values if values.count(value) > 1})
            if repeated:
                named = [row.id for row in self.birth_traits if getattr(row, column) in repeated]
                raise ValueError(f"birth_traits has two rows of one {column}: {repeated}, on the rows {named}")
        return self

    @field_validator("attribute_gain_per_level")
    @classmethod
    def validate_attribute_gain(cls, value: Dict[str, int]) -> Dict[str, int]:
        """Names of the attribute component, each an integer >= 0."""
        unknown = sorted(set(value) - set(ATTRIBUTE_NAMES))
        if unknown:
            raise ValueError(f"attribute_gain_per_level names no such attribute: {unknown}")
        bad = {k: v for k, v in value.items() if type(v) is not int or v < 0}
        if bad:
            raise ValueError(f"attribute_gain_per_level values must be integers >= 0; got {bad}")
        return value

    @model_validator(mode="after")
    def validate_open_attributes(self) -> "ProgressionSettingsDefinition":
        """An open attribute's gain is its base weight, so it must be written."""
        missing = [a for a in self.level_up_choice.open_attributes if a not in self.attribute_gain_per_level]
        if missing:
            raise ValueError(f"open_attributes without a gain in attribute_gain_per_level: {missing}")
        return self

    @field_validator("skill_unlocks")
    @classmethod
    def validate_skill_unlocks(cls, value: Dict[int, List[str]]) -> Dict[int, List[str]]:
        """Levels >= 1, each with a list of non-empty skill ids."""
        bad = {k: v for k, v in value.items() if k < 1 or not all(isinstance(s, str) and s for s in v)}
        if bad:
            raise ValueError(f"skill_unlocks needs levels >= 1 and non-empty skill ids; got {bad}")
        return value


class CreatureCardSettingsDefinition(CatalogBaseDefinition):
    """Schema for the limit on a body's creature cards: a one-record family, so the values are part of the catalog fingerprint."""
    cards_max: int = Field(..., ge=1, strict=True, description="cards one body keeps")
    protected_max: int = Field(..., ge=0, strict=True, description="places held for family and sworn enemies")
    fresh_ticks: int = Field(..., ge=0, strict=True, description="a card changed within this many ticks goes after the older ones")
    grudge_max: float = Field(..., gt=0, description="the largest grudge a card holds")
    heir_feeling_min: float = Field(..., ge=-1.0, le=1.0, description="a creature the dead held a feeling below this about does not inherit")

    @model_validator(mode="after")
    def validate_protected(self) -> "CreatureCardSettingsDefinition":
        """The protected places are part of the cards."""
        if self.protected_max > self.cards_max:
            raise ValueError("protected_max must not be above cards_max")
        return self
