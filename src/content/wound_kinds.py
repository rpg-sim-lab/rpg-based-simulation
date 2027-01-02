"""The kinds of wound: the reader of the one-record catalog family ``data/content/combat/wound_kinds.yaml`` (``WoundKindsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the values are part of the catalog fingerprint. A catalog with no valid record raises ``WoundKindsError``
naming the file: there is no number in code."""
from __future__ import annotations

from typing import Any, Iterable, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import (
    WOUND_KINDS_FILE,
    WoundKindRow,
    WoundKindsDefinition,
    WoundKindsError,
)
from src.content.wound_kind_checks import fitting_rows

WOUND_KINDS_ID = "wound_kinds"


def wound_kinds(catalog: Optional[Any] = None) -> WoundKindsDefinition:
    """The record of ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "wound_kinds", None)
    record = index.get(WOUND_KINDS_ID) if isinstance(index, dict) else None
    if not isinstance(record, WoundKindsDefinition):
        raise WoundKindsError(f"{WOUND_KINDS_FILE}: no record with id {WOUND_KINDS_ID!r}; the catalog did not load it or it failed its schema")
    return record


def kind_for(tags: Iterable[str], share: float, catalog: Optional[Any] = None) -> Optional[WoundKindRow]:
    """The row of the wound a blow leaves that carries ``tags`` and takes ``share`` of full health; None below the smallest ``from_share``."""
    rows = wound_kinds(catalog).kinds
    if share < min(row.from_share for row in rows):
        return None
    fit = fitting_rows(rows, tags, share)
    return fit[0] if fit else default_row(catalog)


def default_row(catalog: Optional[Any] = None) -> WoundKindRow:
    """The row for a blow no other row fits."""
    return next(row for row in wound_kinds(catalog).kinds if row.default)


def row_of(kind_id: str, catalog: Optional[Any] = None) -> WoundKindRow:
    """The row of a wound's kind; a kind the data no longer has reads as the default row."""
    return next((row for row in wound_kinds(catalog).kinds if row.id == kind_id), None) or default_row(catalog)
