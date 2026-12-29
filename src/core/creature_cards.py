"""What a body holds about another creature, as one ``CreatureCard``.

``card_of`` and ``cards_of`` read the store ``SocialComponent.cards``. ``cards_by_id`` builds that store, for the builder."""
from __future__ import annotations

from typing import Dict, Iterable, Iterator

from src.core.models.social import CreatureCard, SocialComponent


def card_of(social: SocialComponent, other_id: int) -> CreatureCard:
    """The card ``social`` holds about ``other_id``; a stranger gives an empty card."""
    card = social.cards.get(other_id)
    return CreatureCard(subject_id=other_id) if card is None else card


def cards_of(social: SocialComponent) -> Iterator[CreatureCard]:
    """Every card ``social`` holds, in the store's order."""
    yield from social.cards.values()


def cards_by_id(cards: Iterable[CreatureCard]) -> Dict[int, CreatureCard]:
    """``cards`` as the store keeps them, by subject id; two cards for one creature are refused."""
    held: Dict[int, CreatureCard] = {}
    for card in cards:
        if card.subject_id in held:
            raise ValueError(f"two cards for creature {card.subject_id}")
        held[card.subject_id] = card
    return held
