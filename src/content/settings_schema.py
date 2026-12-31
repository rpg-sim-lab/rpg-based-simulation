"""Schemas of one-record settings families, beside ``src.content.schema`` (which is at its module length limit)."""
from __future__ import annotations

from dataclasses import fields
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

from src.content.schema import PROPERTY_BANDS, CatalogBaseDefinition
from src.core.cognition import CLASS_BUILDING, CLASS_NODE
from src.core.derived_stats import ATTRIBUTE_USE_TARGETS
from src.core.skills import SkillCategory, SkillEffect
from src.core.state import AttributeComponent
from src.core.strategic import ErrandAct

ATTRIBUTE_USES_FILE = "data/content/progression/attribute_uses.yaml"
#: The attributes a body has, from its record (the content file of attributes lacks some).
_BODY_ATTRIBUTES = tuple(f.name for f in fields(AttributeComponent) if f.init)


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
        if value not in _BODY_ATTRIBUTES:
            raise ValueError(f"unknown attribute {value!r}; a body has {list(_BODY_ATTRIBUTES)}")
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


class CreatureCardSettingsDefinition(CatalogBaseDefinition):
    """Schema for the limit on a body's creature cards: a one-record family, so the values are part of the catalog fingerprint."""
    cards_max: int = Field(..., ge=1, strict=True, description="cards one body keeps")
    protected_max: int = Field(..., ge=0, strict=True, description="places held for family and sworn enemies")
    fresh_ticks: int = Field(..., ge=0, strict=True, description="a card changed within this many ticks goes after the older ones")
    grudge_max: float = Field(..., gt=0, description="the largest grudge a card holds")

    @model_validator(mode="after")
    def validate_protected(self) -> "CreatureCardSettingsDefinition":
        """The protected places are part of the cards."""
        if self.protected_max > self.cards_max:
            raise ValueError("protected_max must not be above cards_max")
        return self
