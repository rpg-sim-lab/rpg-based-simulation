"""Schemas of one-record settings families, beside ``src.content.schema`` (which is at its module length limit)."""
from __future__ import annotations

from dataclasses import fields
from types import MappingProxyType
from typing import Annotated, Dict, List, Literal, Mapping, Optional, Tuple

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from src.content.schema import PROPERTY_BANDS, CatalogBaseDefinition
from src.core.cognition import CLASS_BUILDING, CLASS_NODE
from src.core.enums import LevelUpReason
from src.core.state import AttributeComponent
from src.core.strategic import ErrandAct


class UpkeepSettingsDefinition(CatalogBaseDefinition):
    """Schema for the period of a town's debts and building upkeep: a one-record family, so the value is part of the catalog fingerprint."""
    period_ticks: int = Field(..., ge=1, strict=True, description="Ticks of game time between two upkeep passes")


class BodyStateDefinition(CatalogBaseDefinition):
    """Schema for one body state: entered and left by a measure of the body, with its effect on the pace. The rows are part of the catalog fingerprint."""
    measure: Literal["health_share"] = Field(..., description="What is read on the body")
    worse_when: Literal["below", "above"] = Field(..., description="Which side of the thresholds is worse")
    enter: float = Field(..., ge=0.0, le=1.0, description="Held once the measure is strictly worse than this")
    leave: float = Field(..., ge=0.0, le=1.0, description="Left once the measure is this good or better")
    pace: float = Field(..., ge=1.0, description="A step takes this many times as long")

    @model_validator(mode="after")
    def validate_thresholds(self) -> "BodyStateDefinition":
        """Reject a leave threshold on the worse side of the enter threshold."""
        low, high = (self.enter, self.leave) if self.worse_when == "below" else (self.leave, self.enter)
        if low > high:
            raise ValueError("leave must not be worse than enter")
        return self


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


#: The names of the attribute component, in its order. It grows at its end only: a name's place in it numbers its level-up draws.
ATTRIBUTE_NAMES = tuple(f.name for f in fields(AttributeComponent) if f.init)

#: The aptitude field (``AptitudeComponent``) that multiplies the points of each attribute.
APTITUDE_OF: Mapping[str, str] = MappingProxyType({
    "strength": "str_apt", "agility": "agi_apt", "vitality": "vit_apt", "endurance": "end_apt", "intelligence": "int_apt",
    "spirit": "spi_apt", "wisdom": "wis_apt", "perception": "per_apt", "charisma": "cha_apt",
})

#: The reasons that push by one signal of the body times a data row; kind, taste and chance push each attribute by itself.
SIGNAL_REASONS = (LevelUpReason.TEMPERAMENT, LevelUpReason.FIGHTS, LevelUpReason.WOUNDS)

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
    wits: Dict[str, Dict[LevelUpReason, Share]] = Field(..., description="Wits band -> reason -> the multiplier of that reason")
    least_weight: float = Field(..., gt=0.0, le=1.0, strict=True, description="The least 1 + pushes can come to")
    height_ratio: float = Field(..., gt=0.0, strict=True, description="An attribute over this many times the average of the other open ones is slowed")
    fights_full_at: int = Field(..., ge=1, strict=True, description="This many remembered fight outcomes give the fights reason its full strength")
    wounds_full_at: int = Field(..., ge=1, strict=True, description="This many unhealed wounds give the wounds reason its full strength")
    least_reason: float = Field(..., ge=0.0, le=2.0, strict=True, description="The least difference of push for a reason to be named")

    @model_validator(mode="after")
    def validate_rows(self) -> "LevelUpChoiceValues":
        """Push rows cover the signal reasons and exactly the open attributes; the wits rows are the three bands with every reason."""
        opened = set(self.open_attributes)
        if len(opened) != len(self.open_attributes):
            raise ValueError(f"open_attributes repeats a name: {self.open_attributes}")
        if set(self.push) != set(SIGNAL_REASONS) or any(set(row) != opened for row in self.push.values()):
            raise ValueError(f"push needs one row for each of {[r.value for r in SIGNAL_REASONS]}, each covering exactly {sorted(opened)}")
        if set(self.wits) != set(PROPERTY_BANDS) or any(set(row) != set(LevelUpReason) for row in self.wits.values()):
            raise ValueError(f"wits needs the bands {list(PROPERTY_BANDS)}, each with every reason")
        return self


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
    attribute_gain_per_level: Dict[str, int] = Field(..., description="Attribute gain per level, times aptitude: any attribute names, each an integer >= 0; the open ones' sum is placed by choice")
    skill_unlocks: Dict[int, List[str]] = Field(..., description="Level -> the skill ids learned on reaching it")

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
