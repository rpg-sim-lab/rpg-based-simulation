"""The limits on a body's creature cards:the one-record catalog family ``data/content/social/creature_card_settings.yaml`` (``CreatureCardSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record raises
``CreatureCardSettingsError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog

CREATURE_CARD_SETTINGS_FILE = "data/content/social/creature_card_settings.yaml"
CREATURE_CARD_SETTINGS_ID = "creature_card_settings"


class CreatureCardSettingsError(ValueError):
    """The catalog has no valid creature card settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class CreatureCardSettings:
    """See the data file for what each number means."""

    cards_max: int
    protected_max: int
    fresh_ticks: int
    grudge_max: float
    heir_feeling_min: float


_BOUND: Optional[Tuple[object, CreatureCardSettings]] = None


def creature_card_settings(catalog: Optional[Any] = None) -> CreatureCardSettings:
    """The creature card settings from ``catalog`` (default: the warmed catalog)."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "creature_card_settings", {}).get(CREATURE_CARD_SETTINGS_ID)
        if record is None:
            raise CreatureCardSettingsError(
                f"{CREATURE_CARD_SETTINGS_FILE}: no record with id {CREATURE_CARD_SETTINGS_ID!r}; the catalog did not load it or it failed its schema"
            )
        _BOUND = (cat, CreatureCardSettings(
            cards_max=record.cards_max, protected_max=record.protected_max, fresh_ticks=record.fresh_ticks, grudge_max=record.grudge_max,
            heir_feeling_min=record.heir_feeling_min,
        ))
    return _BOUND[1]
