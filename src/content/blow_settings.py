"""The numbers of a blow: the reader of the one-record catalog family ``data/content/combat/blow_settings.yaml`` (``BlowSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the values are part of the catalog fingerprint. A catalog with no valid record raises ``BlowSettingsError``
naming the file: there is no number in code."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from src.content.attribute_uses import attribute_uses
from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import (
    BLOW_SETTINGS_FILE,
    BlowSettingsDefinition,
    BlowSettingsError,
)
from src.core.derived_stats import quickness_factor, without_float_noise

if TYPE_CHECKING:
    from src.core.state import AttributeComponent

BLOW_SETTINGS_ID = "blow_settings"


def blow_settings(catalog: Optional[Any] = None) -> BlowSettingsDefinition:
    """The record of ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "blow_settings", None)
    record = index.get(BLOW_SETTINGS_ID) if isinstance(index, dict) else None
    if not isinstance(record, BlowSettingsDefinition):
        raise BlowSettingsError(f"{BLOW_SETTINGS_FILE}: no record with id {BLOW_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record


def full_readiness() -> float:
    """The readiness a blow takes, and from which a body may act."""
    return blow_settings().full_readiness


def readiness_gain(attributes: AttributeComponent) -> float:
    """The readiness a body with these attributes gains a tick: the plain gain times its quickness. The one function for every body, however it is made."""
    return without_float_noise(blow_settings().readiness_per_tick * quickness_factor(attribute_uses(), attributes))
