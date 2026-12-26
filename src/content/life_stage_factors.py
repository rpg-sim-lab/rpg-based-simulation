"""The shared shape of a settings row that holds one factor per life stage."""
from __future__ import annotations

from typing import Annotated, Dict

from pydantic import AfterValidator, ValidationInfo


def _check_life_stage_factors(value: Dict[str, float], info: ValidationInfo) -> Dict[str, float]:
    if set(value) != {"CHILD", "ADULT", "ELDER"} or not all(0.0 <= v <= 1.0 for v in value.values()):
        raise ValueError(f"{info.field_name} needs exactly CHILD, ADULT and ELDER, each in [0, 1]")
    return value


LifeStageFactors = Annotated[Dict[str, float], AfterValidator(_check_life_stage_factors)]
