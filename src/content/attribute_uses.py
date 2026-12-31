"""What an attribute point gives: the reader of the one-record catalog family ``data/content/progression/attribute_uses.yaml`` (``AttributeUsesDefinition``).

The rows are read from the WARMED catalog, so there is no file read at tick time, and are bound once per record object. They are part of the catalog fingerprint. A catalog with no
valid record raises ``AttributeUsesError`` naming the file: there is no amount in code. Core reads no content, so the rows are handed to it as an argument."""
from __future__ import annotations

from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import (
    ATTRIBUTE_USES_FILE,
    AttributeUsesDefinition,
    AttributeUsesError,
)
from src.core.derived_stats import AttributeUse

ATTRIBUTE_USES_ID = "attribute_uses"

_BOUND: Optional[Tuple[AttributeUsesDefinition, Tuple[AttributeUse, ...]]] = None


def attribute_uses(catalog: Optional[Any] = None) -> Tuple[AttributeUse, ...]:
    """The rows of ``catalog`` (default: the warmed catalog), in the file's order."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "attribute_uses", None)
    record = index.get(ATTRIBUTE_USES_ID) if isinstance(index, dict) else None
    if not isinstance(record, AttributeUsesDefinition):
        raise AttributeUsesError(f"{ATTRIBUTE_USES_FILE}: no record with id {ATTRIBUTE_USES_ID!r}; the catalog did not load it or it failed its schema")
    if _BOUND is None or _BOUND[0] is not record:
        rows = tuple(AttributeUse(r.attribute, r.changes, r.how, r.per_point or 0.0, r.counted_from, r.most, r.half_at or 0.0) for r in record.uses)
        _BOUND = (record, rows)
    return _BOUND[1]
