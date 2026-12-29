"""A creature card read from a body's social records, and the builder keyword that writes them."""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.creature_cards import card_of, cards_of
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


@pytest.mark.parametrize(
    "card",
    [
        CreatureCard(subject_id=2, familiarity=0.5),
        CreatureCard(subject_id=2, role=RelationshipRole.FRIEND),
        CreatureCard(subject_id=2, family=True, feeling=0.5),
    ],
    ids=["familiarity_without_feeling", "role_without_feeling", "family"],
)
def test_the_builder_refuses_a_card_the_records_cannot_hold(card: CreatureCard) -> None:
    with pytest.raises(ValueError):
        _body(card)


def test_the_builder_refuses_cards_beside_a_card_record() -> None:
    with pytest.raises(ValueError):
        V2EntityBuilder(1).social(cards=[], trust_history={2: 0.5})
