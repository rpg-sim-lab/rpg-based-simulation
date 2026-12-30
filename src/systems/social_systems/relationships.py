# Compliance IDs: SOC-193, SOC-194, SOC-195, SOC-196, SOC-217, SOC-248
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Dict, Optional

from src.content.creature_card_settings import creature_card_settings
from src.core.creature_cards import card_of, keep_strongest
from src.core.models.social import CreatureCard, RelationshipRole
from src.core.state import SocialComponent
from src.core.trust import moved

if TYPE_CHECKING:
    from src.core.updates import SocialBondUpdate, SocialUpdate


class _TouchedCards:
    """The card store of one update: copied at the first write, so an update that names no creature keeps the same store.

    Every card written is stamped with the update's tick; an update that names a creature and brings none is refused."""

    def __init__(self, social: SocialComponent, tick: Optional[int]) -> None:
        self._social = social
        self._tick = tick
        self._copy: Dict[int, CreatureCard] | None = None

    def get(self, other_id: int) -> CreatureCard:
        if self._copy is not None and other_id in self._copy:
            return self._copy[other_id]
        return card_of(self._social, other_id)

    def put(self, card: CreatureCard) -> None:
        if self._tick is None:
            raise ValueError(f"a social update that names creature {card.subject_id} brings no tick_set")
        if self._copy is None:
            self._copy = dict(self._social.cards)
        self._copy[card.subject_id] = replace(card, renewed_tick=self._tick)

    def store(self) -> Dict[int, CreatureCard]:
        """The store after the writes, cut to the limit; the limit is read at the write."""
        if self._copy is None or self._tick is None:
            return self._social.cards
        settings = creature_card_settings()
        if len(self._copy) <= settings.cards_max:
            return self._copy
        return keep_strongest(self._copy.values(), settings, self._tick, newcomers=self._copy.keys() - self._social.cards.keys())


class RelationshipService:
    """
    Authoritative service for what one entity holds about another.
    It is stored in each entity's SocialComponent, one CreatureCard per known creature.
    """

    # Logic ID: SOC-248 (TCK-20260907-SOCIALBOND-ROLE-WRITE-PATH). Mirrors appraisal.py's
    # own real, already-established TOTAL_DISTRUST extreme-sentiment bound (`feeling
    # < -0.8`) rather than inventing an unrelated threshold -- a sustained, extreme sentiment
    # swing in either direction is exactly as significant here as it already is there.
    FRIEND_SENTIMENT_THRESHOLD: float = 0.8
    RIVAL_SENTIMENT_THRESHOLD: float = -0.8

    @staticmethod
    def _role_after(card: CreatureCard, b_upd: SocialBondUpdate, feeling: float) -> RelationshipRole:
        """Logic ID: SOC-248. role_set (explicit) always wins. Otherwise, only a real
        sentiment change (b_upd.sentiment_delta != 0) can promote role -- a
        familiarity-only update must never silently reset an existing role. Promotion is one-way
        per crossing: a sentiment change that doesn't reach either extreme leaves the
        existing role untouched rather than demoting it back to NEUTRAL."""
        if b_upd.role_set is not None:
            return b_upd.role_set
        if b_upd.sentiment_delta != 0:
            if feeling >= RelationshipService.FRIEND_SENTIMENT_THRESHOLD:
                return RelationshipRole.FRIEND
            if feeling <= RelationshipService.RIVAL_SENTIMENT_THRESHOLD:
                return RelationshipRole.RIVAL
        return card.role

    @staticmethod
    def _after_bond_update(card: CreatureCard, b_upd: SocialBondUpdate) -> CreatureCard:
        """``card`` after one bond update; the update always leaves a feeling on it."""
        feeling = max(-1.0, min(1.0, (0.0 if card.feeling is None else card.feeling) + b_upd.sentiment_delta))
        return replace(
            card,
            familiarity=max(0.0, min(1.0, card.familiarity + b_upd.familiarity_delta)),
            feeling=feeling,
            role=RelationshipService._role_after(card, b_upd, feeling),
            family=card.family or b_upd.family_set,
        )

    @staticmethod
    def _cards_after(social: SocialComponent, update: SocialUpdate) -> Dict[int, CreatureCard]:
        """The card store after ``update``."""
        cards = _TouchedCards(social, update.tick_set)
        for eid, delta in update.trust_delta.items():
            # Logic ID: SOC-196 (Trust/sentiment changes through interaction evidence)
            card = cards.get(eid)
            cards.put(replace(card, trust=moved(0.0 if card.trust is None else card.trust, delta)))
        for eid, delta in update.grudge_delta.items():
            card = cards.get(eid)
            cards.put(replace(card, grudge=max(0.0, min(creature_card_settings().grudge_max, card.grudge + delta))))
        for b_upd in update.bond_updates:
            # Logic ID: SOC-195 (Familiarity changes through interaction evidence)
            cards.put(RelationshipService._after_bond_update(cards.get(b_upd.target_id), b_upd))
        for eid in update.nemesis_promotion:
            cards.put(replace(cards.get(eid), sworn_enemy=True))
        for eid, count in update.combat_loss_delta.items():
            card = cards.get(eid)
            cards.put(replace(card, defeats=card.defeats + count))
        for eid, count in update.rejection_increment.items():
            # Logic ID: SOC-280 (a count no update names is kept)
            card = cards.get(eid)
            cards.put(replace(card, refusals=card.refusals + count))
        return cards.store()

    @staticmethod
    def process_update(social: SocialComponent, update: SocialUpdate) -> SocialComponent:
        """
        Authoritatively apply deltas to social histories.
        Logic ID: SOC-217 (Social updates are authoritative / not direct mutation)
        """
        new_regional_rep = dict(social.regional_reputation)
        for rid, delta in update.regional_reputation_delta.items():
            new_regional_rep[rid] = max(0.0, min(2.0, new_regional_rep.get(rid, 0.0) + delta))

        return replace(
            social,
            cards=RelationshipService._cards_after(social, update),
            regional_reputation=new_regional_rep,
            betrayal_count=social.betrayal_count + update.betrayal_increment,
            # Logic ID: SOC-193 (Public reputation and private relationship are separate)
            public_reputation=update.reputation_set if update.reputation_set is not None else (
                max(0.0, min(2.0, social.public_reputation + update.heroism_delta - update.notoriety_delta))
            ),
            heroism_score=social.heroism_score + update.heroism_delta,
            notoriety_score=social.notoriety_score + update.notoriety_delta,
            last_offer_tick=update.last_offer_tick_set if update.last_offer_tick_set is not None else social.last_offer_tick,
        )
