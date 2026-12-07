"""A kind's home range (Item 6 stage R1, slice 0): which kinds keep a home, read from the species catalog.

Slice 0 has no reader of the range itself: a body of a kind whose `species.home_range` is not `none` is given a home position at placement (the tile it is
placed on), and `leash_radius` stays 0, so no decision reader moves (every reader of `home_position` needs `leash_radius > 0`). The tiles table and the
readers are stage R1."""
from __future__ import annotations

from typing import Optional

from src.content.common_knowledge_seed import warmed_catalog


def default_leash(species_id: Optional[str]) -> Optional[float]:
    """The leash a kind of body gets by default, from data. NO data declares one today (the home-range tiles table is item 6 R1), so this answers None for every kind and a newborn inherits its
    mother's leash (``newborn_home``). Item 6 reads its values from the catalog here; callers need no change."""
    return None


def keeps_a_home(species_id: Optional[str]) -> bool:
    """True when the warmed catalog declares this species a home range other than none. An unknown species, or one that declares nothing, keeps none."""
    species = warmed_catalog().species.get(species_id) if species_id else None
    declared = getattr(species, "home_range", None)
    return declared is not None and declared != "none"
