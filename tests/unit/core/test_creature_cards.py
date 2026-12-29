"""A creature card read from a body's card store, the builder keyword that writes it, and which cards stay above the limit."""
from dataclasses import dataclass, replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.creature_cards import card_of, cards_of, keep_strongest
from src.core.models.social import CreatureCard, RelationshipRole
from src.core.trust import known_ids, regard_in


def _body(*cards: CreatureCard):
    return V2EntityBuilder(1).social(cards=cards).build()


def test_a_stranger_gives_an_empty_card_and_the_store_is_unchanged() -> None:
    body = _body()
    assert card_of(body.social, 7) == CreatureCard(subject_id=7)
    assert list(cards_of(body.social)) == []


def test_every_value_of_a_card_is_read_back() -> None:
    card = CreatureCard(
        subject_id=2, trust=0.25, feeling=-0.5, familiarity=0.75, grudge=1.5, defeats=2, refusals=1,
        role=RelationshipRole.RIVAL, sworn_enemy=True, renewed_tick=40,
    )
    body = _body(card)
    assert card_of(body.social, 2) == card
    assert list(cards_of(body.social)) == [card]


@pytest.mark.parametrize(
    "card",
    [
        CreatureCard(subject_id=2, grudge=1.0),
        CreatureCard(subject_id=2, defeats=1),
        CreatureCard(subject_id=2, refusals=1),
        CreatureCard(subject_id=2, feeling=0.5),
        CreatureCard(subject_id=2, sworn_enemy=True),
    ],
    ids=["grudge", "defeat", "refusal", "feeling", "sworn"],
)
def test_a_card_with_no_trust_value_is_not_a_known_id(card: CreatureCard) -> None:
    body = _body(card)
    assert list(known_ids(body)) == []
    assert [c.subject_id for c in cards_of(body.social)] == [2]


def test_a_trust_of_zero_is_a_known_id() -> None:
    assert list(known_ids(_body(CreatureCard(subject_id=2, trust=0.0)))) == [2]


def test_regard_takes_the_feeling_when_there_is_one_else_the_trust() -> None:
    assert regard_in(_body(CreatureCard(subject_id=2, trust=0.5, feeling=0.0)), 2) == 0.0
    assert regard_in(_body(CreatureCard(subject_id=2, trust=0.5)), 2) == 0.5
    assert regard_in(_body(), 2) == 0.0


@dataclass(frozen=True)
class _Limits:
    cards_max: int = 3
    protected_max: int = 2
    fresh_ticks: int = 10
    grudge_max: float = 5.0


NOW = 100


def _card(other: int, trust: float = 0.5, tick: int = 0, **values) -> CreatureCard:
    return CreatureCard(subject_id=other, trust=trust, renewed_tick=tick, **values)


def _stay(*cards: CreatureCard, **limits) -> list:
    return list(keep_strongest(cards, _Limits(**limits), NOW))


def test_at_the_limit_nothing_goes_and_one_above_the_weakest_goes() -> None:
    held = [_card(1, 0.9), _card(2, 0.1), _card(3, -0.4)]
    assert _stay(*held) == [1, 2, 3]
    assert _stay(*held, _card(4, 0.3)) == [1, 3, 4]


def test_the_strength_is_the_largest_of_trust_feeling_and_the_share_of_the_grudge() -> None:
    held = [_card(1, 0.0, grudge=4.0), _card(2, 0.0, feeling=-0.7), _card(3, -0.6), _card(4, 0.5)]
    assert _stay(*held) == [1, 2, 3]


def test_a_fresh_weak_stranger_enters_and_one_changed_longer_ago_does_not() -> None:
    old = [_card(1, 0.9), _card(2, 0.8), _card(3, 0.7)]
    assert _stay(*old, _card(4, 0.1, tick=NOW - 10)) == [1, 2, 4]
    assert _stay(*old, _card(4, 0.1, tick=NOW - 11)) == [1, 2, 3]


@pytest.mark.parametrize("mark", [{"family": True}, {"sworn_enemy": True}], ids=["family", "sworn"])
def test_a_protected_card_stays_against_stronger_fresh_strangers(mark) -> None:
    strangers = [_card(other, 0.9, tick=NOW) for other in (1, 2, 3)]
    assert 4 in _stay(*strangers, _card(4, 0.0, **mark))


def test_above_the_protected_places_the_weaker_family_ranks_as_any_other_card() -> None:
    children = [_card(1, 0.8, family=True), _card(2, 0.7, family=True), _card(3, 0.6, family=True)]
    strangers = [_card(4, 0.1, tick=NOW), _card(5, 0.1, tick=NOW)]
    assert _stay(*children, *strangers, cards_max=4) == [1, 2, 4, 5]


def test_a_child_within_the_protected_places_is_never_lost_to_a_stranger() -> None:
    children = [_card(1, 0.1, family=True), _card(2, 0.1, family=True)]
    strangers = [_card(other, 1.0, tick=NOW) for other in range(3, 9)]
    assert _stay(*children, *strangers)[:2] == [1, 2]


def test_more_family_than_cards_still_leaves_a_card_for_an_attacker() -> None:
    children = [_card(other, 0.8, family=True) for other in range(1, 6)]
    assert 9 in _stay(*children, CreatureCard(subject_id=9, grudge=0.2, renewed_tick=NOW))


def test_two_attackers_that_strike_in_turn_both_keep_a_growing_grudge() -> None:
    held = {card.subject_id: card for card in (_card(1, 0.9), _card(2, 0.9))}
    for tick, attacker in enumerate((7, 8, 7, 8), start=NOW):
        before = held.get(attacker, CreatureCard(subject_id=attacker))
        held[attacker] = replace(before, grudge=before.grudge + 0.25, renewed_tick=tick)
        held = keep_strongest(held.values(), _Limits(), tick)
    assert (held[7].grudge, held[8].grudge) == (0.5, 0.5)


def test_of_more_equal_attackers_than_places_the_first_ones_stay_and_grow() -> None:
    held = {card.subject_id: card for card in (_card(1, 0.9, family=True), _card(2, 0.9, family=True))}
    for tick, attacker in enumerate((7, 8, 9) * 2, start=NOW):
        before = held.get(attacker, CreatureCard(subject_id=attacker))
        newcomers = {attacker} - held.keys()
        held[attacker] = replace(before, grudge=before.grudge + 0.25, renewed_tick=tick)
        held = keep_strongest(held.values(), _Limits(cards_max=4), tick, newcomers)
    assert {other: card.grudge for other, card in held.items() if other > 2} == {7: 0.5, 8: 0.5}


def test_a_tie_goes_by_the_older_change_then_by_the_higher_id_whatever_the_order() -> None:
    held = [_card(1, tick=4), _card(2, tick=5), _card(3, tick=5), _card(4, tick=5)]
    assert sorted(_stay(*held)) == [2, 3, 4]
    assert sorted(_stay(*reversed(held), cards_max=2)) == [2, 3]


def test_the_builder_refuses_two_cards_for_one_creature() -> None:
    with pytest.raises(ValueError):
        _body(CreatureCard(subject_id=2), CreatureCard(subject_id=2, grudge=1.0))
