"""Who a building serves or hires (owner decision 43).

Money, wages and trade are people-only rules: a subject takes part only if its species is authored with the ``keeps_coin_and_trades`` trait. A
place also serves or hires a subject only while the faction that controls it is not hostile to the subject: the controlling faction is the owner
of the region at the building's tile (``RegionState.owner_faction_id``, the legacy faction bucket, so "a town does not serve a hostile raider"
is only as fine as that bucket); a region with no owner serves anyone with the trait. One helper for the sale, the shift and the inn route.
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.core.enums import Faction
from src.core.species import species_of
from src.engine.spatial_query import SpatialQueryService

TRADES_TRAIT = "keeps_coin_and_trades"


def keeps_coin(entity: Any) -> bool:
    """True when the entity's species is authored with the coin-and-trade trait."""
    species_id = species_of(entity)
    species = get_faction_semantics_service().repo.get_species(species_id) if species_id else None
    return species is not None and TRADES_TRAIT in species.natural_traits


def controlling_faction(state: Any, position: Any) -> Optional[str]:
    """The faction that owns the region at ``position``; None where no region or no owner is."""
    region = SpatialQueryService.get_region_at(state, position)
    owner = None if region is None else region.owner_faction_id
    if owner is None:
        return None
    try:
        return Faction(owner).name.lower()
    except ValueError:
        return None


def _hostile_holder(subject: Any, holder: Optional[str]) -> bool:
    """The one hostility question about a holder: True when `holder` is a faction hostile to `subject`; nobody (None) is not."""
    return holder is not None and get_faction_semantics_service().is_hostile_compat(get_faction_id_str(subject), holder)


def held_against(state: Any, subject: Any, position: Any) -> bool:
    """True when the faction controlling `position` is hostile to `subject`; a place nobody controls is held against nobody."""
    return _hostile_holder(subject, controlling_faction(state, position))


def sign_held_against(subject: Any, sign: Any) -> bool:
    """`held_against` as a remembered `PlaceSign` answers it: True when the holder the sign recorded is hostile to `subject`; unknown or nobody is not. Reads no world state."""
    return _hostile_holder(subject, sign.holder)


def sign_serves(subject: Any, sign: Any) -> bool:
    """`serves` as a remembered `PlaceSign` answers it: `subject` keeps coin, and the holder the sign recorded is unknown, nobody, or not hostile to it. Reads no world state."""
    return keeps_coin(subject) and not sign_held_against(subject, sign)


def serves(state: Any, subject: Any, building: Any) -> bool:
    """True when `building` serves or hires `subject`: it keeps coin and trades, and the building's controlling faction is not hostile to it."""
    return keeps_coin(subject) and not held_against(state, subject, building.position)


def nearest_serving(state: Any, subject: Any, buildings: Iterable[Any], kind: str, accept: Any = None) -> Optional[Any]:
    """The nearest functional building of `kind` that serves `subject` (and passes `accept`, when given); ties keep the lower id."""
    px, py = subject.navigation.position
    best, best_key = None, None
    for building in buildings:
        if building.kind != kind or not building.functional or (accept is not None and not accept(building)) or not serves(state, subject, building):
            continue
        key = (abs(building.position[0] - px) + abs(building.position[1] - py), building.id)
        if best_key is None or key < best_key:
            best, best_key = building, key
    return best
