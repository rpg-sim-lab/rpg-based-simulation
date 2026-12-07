"""A canonical, seed-excluding dump of an ``AuthoritativeState``: one ``path=value`` leaf per line, hashed, and scanned for copies of the anchor seed.

Rules: dataclass fields are walked by name (fields starting with ``_`` are caches and are skipped); mappings by sorted key; sequences by index; sets by the sorted dump of
their members; an enum by ``Class.NAME``; a float by ``repr``; anything else is recorded by its type name only (no memory address, so a dump is reproducible).
The top-level ``seed`` field is excluded from the hash and the scan (``exclude_top``): it is the one field the perturbation is allowed to change.
"""
from __future__ import annotations

import dataclasses
import enum
import hashlib
from typing import Any, Iterator, Tuple

EXCLUDE_TOP = ("seed",)
_PRIMITIVES = (type(None), bool, int, float, str, bytes)


def _leaf(value: Any) -> str:
    if isinstance(value, enum.Enum):
        return f"{type(value).__name__}.{value.name}"
    return f"{type(value).__name__}:{value!r}"


def leaves(obj: Any, path: str = "", _stack: Tuple[int, ...] = ()) -> Iterator[Tuple[str, Any]]:
    """Yield ``(path, value)`` for every leaf; ``value`` is the raw primitive/enum, or the type name string for an opaque object."""
    if isinstance(obj, (*_PRIMITIVES, enum.Enum)):
        yield path, obj
        return
    if id(obj) in _stack:
        yield path, f"<cycle {type(obj).__name__}>"
        return
    stack = _stack + (id(obj),)
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        for field in dataclasses.fields(obj):
            if field.name.startswith("_"):
                continue
            yield from leaves(getattr(obj, field.name, None), f"{path}.{field.name}" if path else field.name, stack)
    elif isinstance(obj, dict):
        for key in sorted(obj, key=lambda k: (type(k).__name__, str(k))):
            yield from leaves(obj[key], f"{path}[{key!r}]", stack)
    elif isinstance(obj, (list, tuple)):
        for index, item in enumerate(obj):
            yield from leaves(item, f"{path}[{index}]", stack)
    elif isinstance(obj, (set, frozenset)):
        members = sorted(obj, key=lambda item: "\n".join(f"{p}={_leaf(v)}" for p, v in leaves(item, "", stack)))
        for index, item in enumerate(members):
            yield from leaves(item, f"{path}{{{index}}}", stack)
    elif hasattr(obj, "to_canonical_dict"):
        yield from leaves(obj.to_canonical_dict(), path, stack)
    else:
        yield path, f"<{type(obj).__name__}>"


def state_leaves(state: Any, exclude_top: Tuple[str, ...] = EXCLUDE_TOP) -> Iterator[Tuple[str, Any]]:
    for path, value in leaves(state):
        top = path.split(".", 1)[0].split("[", 1)[0]
        if top in exclude_top:
            continue
        yield path, value


def state_hash(state: Any, exclude_top: Tuple[str, ...] = EXCLUDE_TOP) -> str:
    """sha256 of the leaf dump with the top-level ``exclude_top`` fields left out (default: ``seed``)."""
    digest = hashlib.sha256()
    for path, value in state_leaves(state, exclude_top):
        digest.update(f"{path}={_leaf(value)}\n".encode("utf-8"))
    return digest.hexdigest()


def seed_copies(state: Any, anchor: int, exclude_top: Tuple[str, ...] = EXCLUDE_TOP) -> list:
    """Every field path other than the top-level ``seed`` whose value equals ``anchor`` (an int, not a bool). Information only: a count that happens to equal the seed is listed too."""
    return [path for path, value in state_leaves(state, exclude_top) if isinstance(value, int) and not isinstance(value, bool) and value == anchor]
