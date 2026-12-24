"""How much a body wants a fight it picks: the scored brain's one engage motive, read live. No decision calls this yet."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.decision_settings import decision_settings
from src.core.decision_bids import motive_for_engaging

if TYPE_CHECKING:
    from src.core.state import EntityState


def stamina_share(entity: "EntityState") -> float:
    """The share of its stamina the body has left (0 for a body with no stamina pool)."""
    return entity.stamina.current / entity.stamina.max_stamina if entity.stamina.max_stamina > 0 else 0.0


def engage_motive(entity: "EntityState") -> float:
    """The motive of a chosen engagement, from the body's bravery and stamina."""
    return motive_for_engaging(entity.identity.personality.bravery, stamina_share(entity), decision_settings())
