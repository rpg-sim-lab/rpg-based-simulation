"""When a body starts to recover, how strongly it bids and when it is recovered: the stamina lines and bid weights (``data/content/strategy/recover_settings.yaml``, ``RecoverSettingsDefinition``) and the health lines, which are
the injured state's ``enter`` and ``leave`` (``src.content.body_states``), not a copy.

It is a catalog family like ``defaults.yaml`` so the values are part of the catalog fingerprint. They are read from the WARMED catalog, so there is no file read at tick time and no module-level
state here. A catalog with no such record raises ``RecoverSettingsError`` naming the file and the keys: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from src.content.body_states import recovered_health_share, wounded_health_share
from src.content.common_knowledge_seed import warmed_catalog
from src.core.state import EntityState

RECOVER_SETTINGS_FILE = "data/content/strategy/recover_settings.yaml"
RECOVER_SETTINGS_ID = "recover_settings"


class RecoverSettingsError(ValueError):
    """The catalog has no valid recover settings record; the message names the file and the keys."""


@dataclass(frozen=True, slots=True)
class RecoverSettings:
    """``stamina_start``: below this stamina share a body starts to recover. ``stamina_end``: it is not recovered below this share. ``health_weight`` and ``stamina_weight``: the bid per missing share."""
    stamina_start: float
    stamina_end: float
    health_weight: float
    stamina_weight: float


def recover_settings(catalog: Optional[Any] = None) -> RecoverSettings:
    """The recover settings from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "recover_settings", {}).get(RECOVER_SETTINGS_ID)
    if record is None:
        raise RecoverSettingsError(f"{RECOVER_SETTINGS_FILE}: no record with id {RECOVER_SETTINGS_ID!r} (keys 'stamina_start', 'stamina_end', 'health_weight', 'stamina_weight'); the catalog did not load it or it failed its schema")
    return RecoverSettings(float(record.stamina_start), float(record.stamina_end), float(record.health_weight), float(record.stamina_weight))


def health_share(entity: EntityState) -> float:
    """The body's health as a share of its maximum."""
    return float(entity.combat.hp / max(1, entity.combat.max_hp))


def stamina_share(entity: EntityState) -> float:
    """A body with no stamina pool counts as full."""
    stamina = entity.stamina
    return float(stamina.current / stamina.max_stamina) if stamina.max_stamina > 0 else 1.0


def recovery_starts(entity: EntityState) -> bool:
    """True when a body that is not recovering starts to: health below the injured line, or stamina below its start line."""
    return health_share(entity) < wounded_health_share() or stamina_share(entity) < recover_settings().stamina_start


def is_recovered(entity: EntityState) -> bool:
    """True when a recovering body is done: health at the line that ends "injured" or above, and stamina at its end line or above."""
    return health_share(entity) >= recovered_health_share() and stamina_share(entity) >= recover_settings().stamina_end
