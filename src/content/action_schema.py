"""Schemas of the content family of actions (``data/content/actions/``): one row per action and one record of the values the rows share.

A wrong name or an impossible number stops the load with a message that names the file and the row. A row holds numbers and names, no formula."""
from __future__ import annotations

from dataclasses import fields
from typing import Any, Literal, Mapping, Optional, Union

from pydantic import Field, ValidationError, field_validator, model_validator

from src.content.schema import CatalogBaseDefinition
from src.core.state import AttributeComponent

ACTION_ROWS_FILE = "data/content/actions/action_rows.yaml"
ACTION_SETTINGS_FILE = "data/content/actions/action_settings.yaml"
#: ``ticks`` of a row whose length the worked thing's own row gives.
FROM_TARGET = "from_target"
#: The rows the code names itself (picking up, the loot of a corpse or a chest, a paid shift) and the sort it expects of each. None of them has a thing that says its length.
ROWS_THE_CODE_NAMES = {"pick_up": "take", "loot": "take", "paid_shift": "work"}
_BODY_ATTRIBUTES = tuple(f.name for f in fields(AttributeComponent) if f.init)


class ActionContentError(ValueError):
    """An action row or the shared record is missing or wrong; the message names the file and the row."""


class ActionSettingsDefinition(CatalogBaseDefinition):
    """The values every action row shares unless it names its own: a one-record family."""
    per_point: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="share of the length a point of the quickening attribute saves")
    most: float = Field(..., ge=0.0, le=1.0, strict=True, allow_inf_nan=False, description="the largest share of the length saved")
    head_start: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False, description="how much better something else must be to stop a running action")
    counted_from: int = Field(..., ge=0, strict=True, description="the attribute value up to which a point shortens nothing")
    default_harvest_action: str = Field(..., description="the row for gathering a node whose kind names none")


class ActionRowDefinition(CatalogBaseDefinition):
    """One action. The sorts are the ones the code carries out: a new sort needs code."""
    sort: Literal["take", "work"]
    ticks: Union[int, Literal["from_target"]] = Field(..., union_mode="left_to_right", description="length in ticks, or from_target")
    quicker_with: Optional[str] = None
    per_point: Optional[float] = Field(None, ge=0.0, strict=True, allow_inf_nan=False)
    most: Optional[float] = Field(None, ge=0.0, le=1.0, strict=True, allow_inf_nan=False)
    stamina_per_tick: float = Field(..., ge=0.0, strict=True, allow_inf_nan=False)
    bar: Literal["waits", "fills"]
    hit_share: Optional[float] = Field(None, gt=0.0, le=1.0, strict=True, allow_inf_nan=False)
    hit_points: Optional[float] = Field(None, gt=0.0, strict=True, allow_inf_nan=False)
    serves_need: Optional[Literal["hunger", "fatigue"]] = None
    when_stopped: Literal["lost", "part"]
    part_worth: Optional[float] = Field(None, gt=0.0, le=1.0, strict=True, allow_inf_nan=False)
    head_start: Optional[float] = Field(None, ge=0.0, strict=True, allow_inf_nan=False)

    @field_validator("ticks", mode="before")
    @classmethod
    def validate_ticks(cls, value: Any) -> Any:
        """A whole number of at least 1, or from_target."""
        if value != FROM_TARGET and (type(value) is not int or value < 1):
            raise ValueError(f"ticks is a whole number of at least 1, or {FROM_TARGET!r}; got {value!r}")
        return value

    @field_validator("quicker_with")
    @classmethod
    def validate_attribute(cls, value: Optional[str]) -> Optional[str]:
        """An attribute of the body."""
        if value is not None and value not in _BODY_ATTRIBUTES:
            raise ValueError(f"unknown attribute {value!r}; a body has {list(_BODY_ATTRIBUTES)}")
        return value

    @model_validator(mode="after")
    def validate_dependent_fields(self) -> "ActionRowDefinition":
        """A field that only means something beside another is refused alone."""
        if self.part_worth is not None and self.when_stopped != "part":
            raise ValueError("part_worth needs when_stopped: part")
        if self.when_stopped == "part" and self.sort != "work":
            raise ValueError("when_stopped: part needs sort: work (a chest or a node would lose the rest)")
        if self.ticks == FROM_TARGET and self.sort != "take":
            raise ValueError(f"ticks: {FROM_TARGET} needs sort: take (only a node says its length)")
        if self.quicker_with is None and (self.per_point is not None or self.most is not None):
            raise ValueError("per_point and most need quicker_with")
        return self


def action_error_text(path: str, item: Mapping[str, Any], err: Exception) -> str:
    """The message that stops the load: the file, the row and what is wrong with it."""
    where = f"row {item.get('id')!r}"
    if not isinstance(err, ValidationError):
        return f"{path}: {where}: {err}"
    faults = [f"{'.'.join(str(part) for part in fault['loc'])}: {fault['msg']}".lstrip(": ") for fault in err.errors()]
    return f"{path}: {where}: " + "; ".join(faults)
