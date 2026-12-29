"""How much a body wants a fight it picks: the scored brain's one engage motive, read live."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.decision_settings import decision_settings
from src.core.decision_bids import motive_for_engaging
from src.engine.body_verdicts import own_side_help_weight
from src.engine.hostility import side_is_only_reason

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def stamina_share(entity: "EntityState") -> float:
    """The share of its stamina the body has left (0 for a body with no stamina pool)."""
    return entity.stamina.current / entity.stamina.max_stamina if entity.stamina.max_stamina > 0 else 0.0


def fight_wish(entity: "EntityState") -> float:
    """The wish for a fight from the body's bravery and stamina alone: what an answer to a report starts from, as it has its own life-stage factor."""
    return motive_for_engaging(entity.identity.personality.bravery, stamina_share(entity), decision_settings())


def engage_motive(entity: "EntityState") -> float:
    """The motive of a chosen engagement: the fight wish, turned down by the body's life stage."""
    return fight_wish(entity) * decision_settings().engage_motive_life_stage_factor[entity.identity.life_stage]


def engage_motive_against(entity: "EntityState", other: "EntityState", state: "AuthoritativeState") -> float:
    """The motive of engaging ``other``. When its only offence is that it attacked the body's own side, it is the smaller of ``engage_motive`` and the
    wish scaled by how strongly the body stands for its side (``own_side_help_weight``: the ``defend_weight`` of its archetype, a row of
    ``data/content/entities/entity_archetypes.yaml``, times its life stage's answer factor): the rule only turns the wish down, so no body is keener on such a
    fight than on any other. Any other body keeps ``engage_motive``."""
    if side_is_only_reason(entity, other, state):
        return min(engage_motive(entity), fight_wish(entity) * own_side_help_weight(entity))
    return engage_motive(entity)
