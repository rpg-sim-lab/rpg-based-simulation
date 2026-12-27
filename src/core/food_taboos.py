"""Food taboos: the one table of body relations a kind or a culture may forbid eating (item 6 stage R2, owner #1093 7835337051).

A taboo is a name in a closed vocabulary; the vocabulary IS the keys of ``TABOO_MATCHERS``, so the content validator and the reader cannot drift. Adding a relation
(e.g. ``own_family``) is one table row plus whatever fact it needs on ``BodyFacts``; no call site changes. These are BODY-relation taboos only: item-class food taboos
belong to the item diet check, and burial, looting or combat targeting are other verbs that get their own lists. Pure functions: this module imports nothing from
content, engine or entities (the layers contract).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Optional


@dataclass(frozen=True)
class BodyFacts:
    """What a taboo can ask of a body. A fact that is unknown (a carcass key has no faction; an unknown body has neither) is ``None`` and matches nothing.
    ``tool_user`` is a fact of the kind read by the gather gate (``appraisal.can_gather_item``), by no taboo."""

    species: Optional[str] = None
    faction: Optional[str] = None
    people: Optional[bool] = None
    tool_user: Optional[bool] = None


def _same(a: Optional[str], b: Optional[str]) -> bool:
    """True only when both facts are known and equal: an unknown or empty fact never matches, empty string included."""
    return bool(a) and bool(b) and a == b


TABOO_MATCHERS: Mapping[str, Callable[[BodyFacts, BodyFacts], bool]] = {
    "own_species": lambda eater, body: _same(eater.species, body.species),
    "own_faction": lambda eater, body: _same(eater.faction, body.faction),
    "any_people": lambda eater, body: body.people is True,  # the eater's culture declaring it is the eater-side condition (owner #1093 7859255892)
}

FOOD_TABOOS = tuple(TABOO_MATCHERS)

# The facts each matcher reads, so a caller can resolve a costly fact (a faction) only when a taboo in play needs it. Declared beside the table; a test pins that the keys agree.
TABOO_NEEDS: Mapping[str, frozenset] = {
    "own_species": frozenset({"species"}),
    "own_faction": frozenset({"faction"}),
    "any_people": frozenset({"people"}),
}


def needs_fact(taboos: Iterable[str], fact: str) -> bool:
    """True when any of ``taboos`` reads the named body fact (``species``, ``faction`` or ``people``)."""
    return any(fact in TABOO_NEEDS[t] for t in taboos)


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
