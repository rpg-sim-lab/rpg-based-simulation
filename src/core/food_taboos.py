"""Food taboos: the one table of body relations a kind or a culture may forbid eating (item 6 stage R2, owner #1093 7835337051).

A taboo is a name in a closed vocabulary; the vocabulary IS the keys of ``TABOO_MATCHERS``, so the content validator and the reader cannot drift. Adding a relation
(e.g. ``own_family``) is one table row plus whatever fact it needs on ``BodyFacts``; no call site changes. These are BODY-relation taboos only: item-class food taboos
belong to the item diet check, and burial, looting or combat targeting are other verbs that get their own lists. Pure functions: this module imports nothing from
content, engine or entities (the layers contract).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Mapping, Optional, Iterable


@dataclass(frozen=True)
class BodyFacts:
    """What a taboo can ask of a body. A fact that is unknown (a carcass key has no faction; an unknown body has neither) is ``None`` and matches nothing."""

    species: Optional[str] = None
    faction: Optional[str] = None


def _same(a: Optional[str], b: Optional[str]) -> bool:
    """True only when both facts are known and equal: an unknown or empty fact never matches, empty string included."""
    return bool(a) and bool(b) and a == b


TABOO_MATCHERS: Mapping[str, Callable[[BodyFacts, BodyFacts], bool]] = {
    "own_species": lambda eater, body: _same(eater.species, body.species),
    "own_faction": lambda eater, body: _same(eater.faction, body.faction),
}

FOOD_TABOOS = tuple(TABOO_MATCHERS)


def refuses(taboos: Iterable[str], eater: BodyFacts, body: BodyFacts) -> bool:
    """True when any of the eater's ``taboos`` matches the relation between ``eater`` and ``body``."""
    return any(TABOO_MATCHERS[t](eater, body) for t in taboos)


def validate_taboos(values: Iterable[str]) -> tuple:
    """The values as a tuple, each in the closed vocabulary; raises ``ValueError`` on an unknown name."""
    out = tuple(values)
    unknown = [v for v in out if v not in TABOO_MATCHERS]
    if unknown:
        raise ValueError(f"food_taboos must be from {FOOD_TABOOS}, got {unknown}")
    return out
