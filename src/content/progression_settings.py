"""The levelling values (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA, levelling step 1; the combat XP keys since step 2,
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; owner #1045 7367991071): the one-record catalog family
``data/content/progression/progression_settings.yaml`` (``ProgressionSettingsDefinition``).

It is a catalog family like ``perception_settings.yaml``, so its values are part of the catalog fingerprint, the run's identity. The values are read from the WARMED catalog (loaded once,
shape-validated by the schema), so there is no file read at tick time and no module-level state here. A catalog with no such record raises ``ProgressionSettingsError`` naming the file: there is
no code default (a value that moves a run belongs in data). A record that is not a ``ProgressionSettingsDefinition`` (a mock catalog) raises too, so no reader takes a stand-in value.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import (
    PROGRESSION_SETTINGS_ID,
    ProgressionSettingsDefinition,
    ProgressionSettingsError,
)
from src.core.enums import LevelUpReason

PROGRESSION_SETTINGS_FILE = "data/content/progression/progression_settings.yaml"


@dataclass(frozen=True, slots=True)
class LevelUpChoice:
    """The numbers of a body's choice of where its level-up points go (``level_up_choice``)."""
    open_attributes: Tuple[str, ...]
    push: Mapping[LevelUpReason, Mapping[str, float]]
    taste: float
    chance: float
    kind_push: Mapping[str, float]
    kind_word: Mapping[str, str]
    wits: Mapping[str, Mapping[LevelUpReason, float]]
    least_weight: float
    height_ratio: float
    fights_full_at: int
    wounds_full_at: int
    least_reason: float
    rounding_step: float
    rounding_least: float


@dataclass(frozen=True, slots=True)
class BirthRank:
    """One rank of talent (``birth_talent.ranks``)."""
    name: str
    odds: int
    extra_points: int


@dataclass(frozen=True, slots=True)
class BirthTalent:
    """The ranks of talent, lowest first, and the family rule's numbers (``birth_talent``)."""
    ranks: Tuple[BirthRank, ...]
    takes_after_better: float
    keeps_rank: float
    highest_handed_on: str


@dataclass(frozen=True, slots=True)
class BirthTrait:
    """One trait a body can be born with (``birth_traits``); ``kinds`` empty is every kind, ``draw`` is its own draw number."""
    id: str
    stat: str
    share: float
    score: int
    appears: float
    handed_on: float
    kinds: Tuple[str, ...]
    draw: int


def _read_only_rows(rows: Mapping[Any, Mapping[Any, float]]) -> Mapping[Any, Mapping[Any, float]]:
    return MappingProxyType({key: MappingProxyType(dict(row)) for key, row in rows.items()})


@dataclass(frozen=True, slots=True)
class ProgressionSettings:
    """The levelling values (data/content/progression/progression_settings.yaml)."""
    xp_curve_base: int
    xp_curve_exponent: float
    xp_required_at_level_zero: int
    fight_xp_base: int
    fight_quiet_ticks: int
    fight_xp_max_opponents: int
    kill_xp_bonus: int
    fight_xp_max_factor_sum: Optional[float]
    level_factor_min: float
    level_factor_max: float
    band_weight: Mapping[str, float]
    band_factor_min: float
    band_factor_max: float
    level_up_choice: LevelUpChoice
    birth_talent: BirthTalent
    birth_traits: Tuple[BirthTrait, ...]
    most_traits: int
    attribute_gain_per_level: Mapping[str, int]
    skill_unlocks: Mapping[int, Tuple[str, ...]]
    largest_stamina_base: float
    largest_stamina_per_endurance: float
    largest_stamina_counted_from: int


def _choice(record: ProgressionSettingsDefinition) -> LevelUpChoice:
    values = record.level_up_choice
    return LevelUpChoice(
        open_attributes=tuple(values.open_attributes),
        push=_read_only_rows(values.push),
        taste=values.taste,
        chance=values.chance,
        kind_push=MappingProxyType(dict(values.kind_push)),
        kind_word=MappingProxyType(dict(values.kind_word)),
        wits=_read_only_rows(values.wits),
        least_weight=values.least_weight,
        height_ratio=values.height_ratio,
        fights_full_at=values.fights_full_at,
        wounds_full_at=values.wounds_full_at,
        least_reason=values.least_reason,
        rounding_step=values.rounding_step,
        rounding_least=values.rounding_least,
    )


def _talent(record: ProgressionSettingsDefinition) -> BirthTalent:
    values = record.birth_talent
    return BirthTalent(
        ranks=tuple(BirthRank(name=row.name, odds=row.odds, extra_points=row.extra_points) for row in values.ranks),
        takes_after_better=values.takes_after_better,
        keeps_rank=values.keeps_rank,
        highest_handed_on=values.highest_handed_on,
    )


def _traits(record: ProgressionSettingsDefinition) -> Tuple[BirthTrait, ...]:
    return tuple(
        BirthTrait(id=row.id, stat=row.stat, share=row.share, score=row.score, appears=row.appears, handed_on=row.handed_on, kinds=tuple(row.kinds), draw=row.draw)
        for row in record.birth_traits
    )


def progression_settings(catalog: Optional[Any] = None) -> ProgressionSettings:
    """The levelling values from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "progression_settings", None)
    record = index.get(PROGRESSION_SETTINGS_ID) if isinstance(index, dict) else None
    if not isinstance(record, ProgressionSettingsDefinition):
        raise ProgressionSettingsError(f"{PROGRESSION_SETTINGS_FILE}: no record with id {PROGRESSION_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return ProgressionSettings(
        xp_curve_base=record.xp_curve_base,
        xp_curve_exponent=record.xp_curve_exponent,
        xp_required_at_level_zero=record.xp_required_at_level_zero,
        fight_xp_base=record.fight_xp_base,
        fight_quiet_ticks=record.fight_quiet_ticks,
        fight_xp_max_opponents=record.fight_xp_max_opponents,
        kill_xp_bonus=record.kill_xp_bonus,
        fight_xp_max_factor_sum=record.fight_xp_max_factor_sum,
        level_factor_min=record.level_factor_min,
        level_factor_max=record.level_factor_max,
        band_weight=MappingProxyType(dict(record.band_weight)),
        band_factor_min=record.band_factor_min,
        band_factor_max=record.band_factor_max,
        level_up_choice=_choice(record),
        largest_stamina_base=record.largest_stamina_base,
        largest_stamina_per_endurance=record.largest_stamina_per_endurance,
        largest_stamina_counted_from=record.largest_stamina_counted_from,
        birth_talent=_talent(record),
        birth_traits=_traits(record),
        most_traits=record.most_traits,
        attribute_gain_per_level=MappingProxyType(dict(record.attribute_gain_per_level)),
        skill_unlocks=MappingProxyType({level: tuple(skills) for level, skills in record.skill_unlocks.items()}),
    )


def largest_stamina(endurance: int, settings: Optional[ProgressionSettings] = None) -> float:
    """The largest stamina of a body acting with ``endurance`` (data: ``largest_stamina_*``)."""
    s = progression_settings() if settings is None else settings
    return float(s.largest_stamina_base + s.largest_stamina_per_endurance * max(0, endurance - s.largest_stamina_counted_from))
