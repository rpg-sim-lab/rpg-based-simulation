"""The services a building sells: the catalog family ``data/content/world/service_rows.yaml`` (``ServiceRowDefinition``).

Read from the warmed catalog; a catalog with no such row raises ``ServiceRowError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import ServiceRowDefinition

SERVICE_ROWS_FILE = "data/content/world/service_rows.yaml"
INN_MEAL_ID = "inn_meal"


class ServiceRowError(ValueError):
    """The catalog has no valid row for a service; the message names the file and the row."""


def inn_meal(catalog: Optional[Any] = None) -> ServiceRowDefinition:
    """The inn meal's price and relief from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    row: Optional[ServiceRowDefinition] = getattr(cat, "service_rows", {}).get(INN_MEAL_ID)
    if row is None:
        raise ServiceRowError(f"{SERVICE_ROWS_FILE}: no row with id {INN_MEAL_ID!r}; the catalog did not load it or it failed its schema")
    return row
