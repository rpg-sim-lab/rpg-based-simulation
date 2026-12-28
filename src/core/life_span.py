"""Life stages of a body: the declared ages of its kind and what a body starts life with. Pure: the content reader hands the declaration in."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from src.core.state import LifeStage


class LifeStagesError(ValueError):
    """A kind's life stages are missing or out of order; there is no default."""


class LifeOrigin(str, Enum):
    """How a new body came into the world."""

    FOUNDER = "founder"  # also any body generated later as an adult
    NEWBORN = "newborn"
    RISEN = "risen"


@dataclass(frozen=True, slots=True)
class LifeStages:
    """One kind's declared ages, in ticks."""

    adult_ticks: int
    old_ticks: int
    death_ticks: int


@dataclass(frozen=True, slots=True)
class LifeStart:
    """The age, death age and stage a new body is stamped with."""

    age_ticks: int
    max_age_ticks: Optional[int]  # None: this body does not die of age
    life_stage: LifeStage


def stage_for(age_ticks: int, stages: LifeStages) -> LifeStage:
    """The stage a body of this age is in."""
    if age_ticks < stages.adult_ticks:
        return LifeStage.CHILD
    if age_ticks < stages.old_ticks:
        return LifeStage.ADULT
    return LifeStage.ELDER


def start_of_life(stages: Optional[LifeStages], origin: LifeOrigin) -> LifeStart:
    """What a new body starts with. A risen body starts its own life: nothing of the dead body's age passes on."""
    return LifeStart(
        age_ticks=0,
        max_age_ticks=stages.death_ticks if stages is not None else None,
        life_stage=LifeStage.CHILD if origin is LifeOrigin.NEWBORN else LifeStage.ADULT,
    )
