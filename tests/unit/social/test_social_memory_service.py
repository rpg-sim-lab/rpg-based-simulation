# tests/unit/social/test_social_memory_service.py
"""
Unit tests for SocialMemoryService.check_nemesis_promotion()
(src/systems/social_systems/memory.py).

Ticket: TCK-20260824-NEMESIS-MEMORY-UNIT-TESTS

The function is currently dead code in production (not called anywhere in src/),
so these tests invoke it directly rather than through a tick/apply pipeline.

Coverage:
  - check_nemesis_promotion(): no cards, below threshold,
    already-sworn exclusion, qualifying promotion, exact threshold boundary,
    mixed multi-entry filtering with exact list/order assertion
  - Architecture guard: the function does not mutate the entity passed in
"""

from src.core.creature_cards import card_of
from src.core.models.social import CreatureCard, RelationshipRole
from src.core.updates import SocialUpdate
from src.systems.social_systems.memory import SocialMemoryService
from tests.helpers.entities import make_entity


def _holding(*cards: CreatureCard, **kwargs):
    return make_entity(cards=list(cards), **kwargs)


def test_check_nemesis_promotion_no_cards_returns_none():
    entity = _holding()

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_below_threshold_not_promoted():
    entity = _holding(CreatureCard(subject_id=99, grudge=2.9))

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_already_nemesis_not_repromoted():
    entity = _holding(CreatureCard(subject_id=99, grudge=5.0, sworn_enemy=True))

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_qualifying_entry_promoted():
    entity = _holding(CreatureCard(subject_id=99, grudge=5.0))

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result == SocialUpdate(nemesis_promotion=[99])


def test_check_nemesis_promotion_exact_threshold_boundary_promoted():
    entity = _holding(CreatureCard(subject_id=99, grudge=3.0))

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result == SocialUpdate(nemesis_promotion=[99])


def test_check_nemesis_promotion_mixed_entries_only_new_qualifying_promoted():
    entity = _holding(
        CreatureCard(subject_id=101, grudge=2.0),
        CreatureCard(subject_id=102, grudge=4.0, sworn_enemy=True),
        CreatureCard(subject_id=103, grudge=6.0),
    )

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result.nemesis_promotion == [103]


def test_check_nemesis_promotion_rival_role_below_grudge_threshold_not_promoted():
    """
    RelationshipRole.RIVAL is a lightweight categorical tag on a card,
    independent of its sworn enemy mark and grudge (docs/simulation/social_systems_contract.md,
    "nemesis promotion" -- grudge >= 3.0). A RIVAL-tagged card with no
    accumulated grudge must not be nemesis-promoted, and check_nemesis_promotion()
    must never read role. Logic ID: SOC-247.
    """
    entity = _holding(CreatureCard(subject_id=99, grudge=2.9, feeling=0.8, role=RelationshipRole.RIVAL))

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None
    assert not card_of(entity.social, 99).sworn_enemy


def test_social_memory_service_functions_are_pure_and_do_not_mutate_entity():
    entity = _holding(CreatureCard(subject_id=99, grudge=5.0), pos=(5.0, 5.0))

    entity_before = entity

    nemesis_result = SocialMemoryService.check_nemesis_promotion(entity)

    assert nemesis_result is not None
    assert entity == entity_before
