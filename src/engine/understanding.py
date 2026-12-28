"""Whether two bodies can understand each other (SOC-06, rpg-designer 2026-12-23): both have language, whatever their kinds, or both are of one kind that is declared to cooperate. It makes speech
possible, never welcome: hostility is the caller's own test. Read from the body's own cognition profile, else its species'; no kind or role is named. Read-only."""
from __future__ import annotations

from typing import Any

from src.core.species import species_of
from src.engine.behavior_consumers import (
    get_cognition_profile_definition,
    get_kind_properties,
)

_NO_LANGUAGE = "none"
_COOPERATES_WITHIN_ITS_KIND = "pack_basic"


def _cognition(body: Any) -> Any:
    """The profile the body or its species names, or None when it has no species or names none; a named id that does not resolve raises."""
    profile_id = body.identity.properties.get("cognition_profile_id")
    if not profile_id:
        species, _ = get_kind_properties(species_of(body))
        profile_id = None if species is None else species.cognition_profile
    if not profile_id:
        return None
    profile = get_cognition_profile_definition(profile_id)
    if profile is None:
        raise ValueError(f"body {body.id} (kind {species_of(body)!r}): no cognition profile resolves (id {profile_id!r})")
    return profile


def can_understand(a: Any, b: Any) -> bool:
    """Symmetric. A body with no profile understands no one; raises for a named profile that does not resolve."""
    first, second = _cognition(a), _cognition(b)
    if first is None or second is None:
        return False
    if all(p.language_capacity not in (None, _NO_LANGUAGE) for p in (first, second)):
        return True
    return species_of(a) == species_of(b) and all(p.social_reasoning == _COOPERATES_WITHIN_ITS_KIND for p in (first, second))
