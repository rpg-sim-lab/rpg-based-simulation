"""One digest per ``AuthoritativeState`` field, so two hash seeds of one cell can be compared field by field (the nightly batch's hash-seed check).

``CanonicalStateHasher`` leaves several fields out, so this walks every dataclass field. Sets and dict keys are sorted; list order is kept, because a
list filled in set order is what the check is there to find. A value it cannot walk raises: a repr would carry addresses and differ on every run.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from collections import deque
from enum import Enum
from typing import Any, Dict, Mapping

from src.core.state import AuthoritativeState, EntityState

# Left out by name (every ``_`` field of every dataclass is left out too). ``timeline`` is observability only; no decision reads it.
LEFT_OUT: Dict[type, frozenset] = {
    AuthoritativeState: frozenset({"occupancy_snapshot", "movement_cache", "route_plans", "world_indexes", "semantic_entity_indexes", "transient_claims"}),
    EntityState: frozenset({"timeline"}),
}


def _dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _fields(value: Any) -> Dict[str, Any]:
    left_out = LEFT_OUT.get(type(value), frozenset())
    return {f.name: getattr(value, f.name) for f in dataclasses.fields(value) if not f.name.startswith("_") and f.name not in left_out}


def _container(value: Any) -> Any:
    if isinstance(value, Mapping):
        return sorted(([plain(k), plain(v)] for k, v in value.items()), key=lambda pair: _dumps(pair[0]))
    if isinstance(value, (set, frozenset)):
        return sorted((plain(item) for item in value), key=_dumps)
    return [plain(item) for item in value]


def plain(value: Any) -> Any:
    """``value`` as JSON data with one spelling for one content."""
    if isinstance(value, Enum):
        return plain(value.value)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if dataclasses.is_dataclass(value):
        return {name: plain(item) for name, item in _fields(value).items()}
    if isinstance(value, (Mapping, set, frozenset, list, tuple, deque)):
        return _container(value)
    if hasattr(value, "__dict__"):
        public = {name: plain(item) for name, item in vars(value).items() if not name.startswith("_")}
        if public or not vars(value):
            return public
    raise TypeError(f"the state walk cannot read a {type(value).__name__}")


def field_digests(state: AuthoritativeState) -> Dict[str, str]:
    return {name: hashlib.sha256(_dumps(plain(value)).encode("utf-8")).hexdigest() for name, value in _fields(state).items()}
