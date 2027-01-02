"""What a body holds about another creature, as one ``CreatureCard``.

``card_of`` and ``cards_of`` read the store ``SocialComponent.cards``. ``cards_by_id`` builds that store, for the builder.
``keep_strongest`` says which cards stay when a body knows more creatures than the limit."""
from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Collection,
    Dict,
    Iterable,
    Iterator,
    List,
    Protocol,
    Tuple,
)

from src.core.models.social import CreatureCard, SocialComponent

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


class CardLimits(Protocol):
    """The numbers ``keep_strongest`` ranks by; the writer passes them in from data."""

    @property
    def cards_max(self) -> int:
        """The cards one body keeps."""
        ...

    @property
    def protected_max(self) -> int:
        """The places held for family and sworn enemies."""
        ...

    @property
    def fresh_ticks(self) -> int:
        """A card changed within this many ticks goes after the older ones."""
        ...

    @property
    def grudge_max(self) -> float:
        """The largest grudge a card holds."""
        ...


def keep_strongest(cards: Iterable[CreatureCard], limits: CardLimits, tick: int, newcomers: Collection[int] = ()) -> Dict[int, CreatureCard]:
    """At most ``limits.cards_max`` of ``cards``, in the order given.

    Family and sworn enemies go first, the strongest ``protected_max`` of them. All others, the rest of those among them, rank by: changed within
    ``fresh_ticks``, then strength, then not among the ``newcomers`` (creatures first met in this change), then the later change, then the lower id.
    A newcomer loses a tie, so of many equal attackers that strike in turn some stay and their cards grow."""

    def strength(card: CreatureCard) -> float:
        return max(abs(card.trust or 0.0), abs(card.feeling or 0.0), card.grudge / limits.grudge_max)

    def protected_rank(card: CreatureCard) -> Tuple[float, int, int]:
        return (strength(card), card.renewed_tick, -card.subject_id)

    def rank(card: CreatureCard) -> Tuple[bool, float, bool, int, int]:
        value, renewed, by_id = protected_rank(card)
        return (tick - card.renewed_tick <= limits.fresh_ticks, value, card.subject_id not in newcomers, renewed, by_id)

    held = list(cards)
    close = sorted((card for card in held if card.family or card.sworn_enemy), key=protected_rank, reverse=True)
    kept = {card.subject_id for card in close[:limits.protected_max]}
    others = sorted((card for card in held if card.subject_id not in kept), key=rank, reverse=True)
    kept.update(card.subject_id for card in others[:limits.cards_max - len(kept)])
    return {card.subject_id: card for card in held if card.subject_id in kept}


def card_of(social: SocialComponent, other_id: int) -> CreatureCard:
    """The card ``social`` holds about ``other_id``; a stranger gives an empty card."""
    card = social.cards.get(other_id)
    return CreatureCard(subject_id=other_id) if card is None else card


def cards_of(social: SocialComponent) -> Iterator[CreatureCard]:
    """Every card ``social`` holds, in the store's order."""
    yield from social.cards.values()


def people_to_ask(entity: "EntityState", state: "AuthoritativeState") -> List[int]:
    """The ids, in order, of the bodies this body could ask: it holds a creature card of each, and each is a registered information provider, alive and active. Walks the body's own cards, never the registry."""
    if not state.information_providers:
        return []
    return sorted(
        other_id for other_id in (card.subject_id for card in cards_of(entity.social))
        if other_id != entity.id and other_id in state.information_providers
        and (other := state.entities.get(other_id)) is not None and other.combat.alive and other.lifecycle.active
    )


def cards_by_id(cards: Iterable[CreatureCard]) -> Dict[int, CreatureCard]:
    """``cards`` as the store keeps them, by subject id; two cards for one creature are refused."""
    held: Dict[int, CreatureCard] = {}
    for card in cards:
        if card.subject_id in held:
            raise ValueError(f"two cards for creature {card.subject_id}")
        held[card.subject_id] = card
    return held
