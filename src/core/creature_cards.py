"""What a body holds about another creature, as one ``CreatureCard``.

``card_of`` and ``cards_of`` build the card from the separate records of ``SocialComponent``. ``records_from_cards`` is the other direction, for the builder."""
from __future__ import annotations

from typing import Any, Dict, Iterable, Iterator

from src.core.models.social import (
    CreatureCard,
    RelationshipRole,
    SocialBond,
    SocialComponent,
)


def card_of(social: SocialComponent, other_id: int) -> CreatureCard:
    """The card ``social`` holds about ``other_id``; a stranger gives an empty card."""
    bond = social.bonds.get(other_id)
    return CreatureCard(
        subject_id=other_id,
        trust=social.trust_history.get(other_id),
        feeling=None if bond is None else bond.sentiment,
        familiarity=0.0 if bond is None else bond.familiarity,
        grudge=social.grudge_history.get(other_id, 0.0),
        defeats=social.combat_loss_counts.get(other_id, 0),
        refusals=social.rejection_count.get(other_id, 0),
        role=RelationshipRole.NEUTRAL if bond is None else bond.role,
        sworn_enemy=other_id in social.nemesis_ids,
        renewed_tick=0 if bond is None else bond.last_interaction_tick,
    )


def cards_of(social: SocialComponent) -> Iterator[CreatureCard]:
    """Every card ``social`` holds: the creatures with a bond first, in that record's order, then the others."""
    ids = dict.fromkeys(social.bonds)
    for record in (social.trust_history, social.grudge_history, social.combat_loss_counts, social.rejection_count):
        ids.update(dict.fromkeys(record))
    ids.update(dict.fromkeys(sorted(social.nemesis_ids)))
    for other_id in ids:
        yield card_of(social, other_id)


def _refuse_unholdable(card: CreatureCard) -> None:
    """Raise for a card the separate records cannot hold."""
    if card.family:
        raise ValueError(f"card {card.subject_id}: the social records hold no family mark")
    if card.feeling is None and (card.familiarity or card.renewed_tick or card.role != RelationshipRole.NEUTRAL):
        raise ValueError(f"card {card.subject_id}: familiarity, role and tick need a feeling")


def records_from_cards(cards: Iterable[CreatureCard]) -> Dict[str, Any]:
    """The ``SocialComponent`` records that hold ``cards``, by field name. A card the records cannot hold is refused."""
    held: Dict[int, CreatureCard] = {}
    for card in cards:
        if card.subject_id in held:
            raise ValueError(f"two cards for creature {card.subject_id}")
        _refuse_unholdable(card)
        held[card.subject_id] = card
    return {
        "trust_history": {i: c.trust for i, c in held.items() if c.trust is not None},
        "bonds": {
            i: SocialBond(target_id=i, familiarity=c.familiarity, sentiment=c.feeling, last_interaction_tick=c.renewed_tick, role=c.role)
            for i, c in held.items() if c.feeling is not None
        },
        "grudge_history": {i: c.grudge for i, c in held.items() if c.grudge},
        "combat_loss_counts": {i: c.defeats for i, c in held.items() if c.defeats},
        "rejection_count": {i: c.refusals for i, c in held.items() if c.refusals},
        "nemesis_ids": {i for i, c in held.items() if c.sworn_enemy},
    }
