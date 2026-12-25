"""The body states' rows: the catalog family ``data/content/combat/body_states.yaml`` (``BodyStateDefinition``).

Read from the WARMED catalog like the pursuit settings, so there is no file read at tick time; the rows are bound once per catalog object. A catalog with no rows raises
``BodyStatesError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog

BODY_STATES_FILE = "data/content/combat/body_states.yaml"
INJURED_STATE_ID = "injured"


class BodyStatesError(ValueError):
    """The catalog has no valid body state row; the message names the file."""


@dataclass(frozen=True, slots=True)
class BodyStateRow:
    """See the data file for what each field means."""
    id: str
    measure: str
    worse_when: str
    enter: float
    leave: float
    pace: float


_BOUND: Optional[Tuple[object, Tuple[BodyStateRow, ...]]] = None


def body_state_rows(catalog: Optional[Any] = None) -> Tuple[BodyStateRow, ...]:
    """The body state rows from ``catalog`` (default: the warmed catalog), in id order."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        records = getattr(cat, "body_states", {})
        if not records:
            raise BodyStatesError(f"{BODY_STATES_FILE}: no body state row; the catalog did not load it or it failed its schema")
        _BOUND = (cat, tuple(BodyStateRow(**{name: getattr(records[key], name) for name in BodyStateRow.__dataclass_fields__}) for key in sorted(records)))
    return _BOUND[1]


def wounded_health_share(catalog: Optional[Any] = None) -> float:
    """The health share below which a body is judged wounded, and at which it becomes injured: the injured row's ``enter``."""
    for row in body_state_rows(catalog):
        if row.id == INJURED_STATE_ID:
            return row.enter
    raise BodyStatesError(f"{BODY_STATES_FILE}: no row with id {INJURED_STATE_ID!r}")
