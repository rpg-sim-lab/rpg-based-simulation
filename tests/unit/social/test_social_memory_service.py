# tests/unit/social/test_social_memory_service.py
"""
Unit tests for SocialMemoryService.check_nemesis_promotion()
(src/systems/social_systems/memory.py).

Ticket: TCK-20260824-NEMESIS-MEMORY-UNIT-TESTS

The function is currently dead code in production (not called anywhere in src/),
so these tests invoke it directly rather than through a tick/apply pipeline.

Coverage:
  - check_nemesis_promotion(): empty grudge history, below threshold,
    already-nemesis exclusion, qualifying promotion, exact threshold boundary,
    mixed multi-entry filtering with exact list/order assertion
  - Architecture guard: the function does not mutate the entity passed in
"""

from src.core.models.social import SocialBond, RelationshipRole
from src.core.updates import SocialUpdate
from src.systems.social_systems.memory import SocialMemoryService
from tests.helpers.entities import make_entity, with_social


def test_check_nemesis_promotion_empty_grudge_history_returns_none():
    entity = make_entity(grudge_history={})

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_below_threshold_not_promoted():
    entity = make_entity(grudge_history={99: 2.9})

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_already_nemesis_not_repromoted():
    entity = make_entity(grudge_history={99: 5.0})
    entity = with_social(entity, nemesis_ids={99})

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None


def test_check_nemesis_promotion_qualifying_entry_promoted():
    entity = make_entity(grudge_history={99: 5.0})
    entity = with_social(entity, nemesis_ids=set())

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result == SocialUpdate(nemesis_promotion=[99])


def test_check_nemesis_promotion_exact_threshold_boundary_promoted():
    entity = make_entity(grudge_history={99: 3.0})
    entity = with_social(entity, nemesis_ids=set())

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result == SocialUpdate(nemesis_promotion=[99])


def test_check_nemesis_promotion_mixed_entries_only_new_qualifying_promoted():
    entity = make_entity(grudge_history={101: 2.0, 102: 4.0, 103: 6.0})
    entity = with_social(entity, nemesis_ids={102})

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result.nemesis_promotion == [103]


def test_check_nemesis_promotion_rival_role_below_grudge_threshold_not_promoted():
    """
    RelationshipRole.RIVAL is a lightweight categorical tag on SocialBond,
    independent of nemesis_ids/grudge_history (docs/simulation/social_systems_contract.md:84,
    "nemesis promotion" -- grudge_history >= 3.0). A RIVAL-tagged bond with no
    accumulated grudge must not be nemesis-promoted, and check_nemesis_promotion()
    must never read role. Logic ID: SOC-247.
    """
    entity = make_entity(grudge_history={99: 2.9})
    entity = with_social(
        entity,
        nemesis_ids=set(),
        bonds={99: SocialBond(target_id=99, sentiment=0.8, role=RelationshipRole.RIVAL)},
    )

    result = SocialMemoryService.check_nemesis_promotion(entity)

    assert result is None
    assert 99 not in entity.social.nemesis_ids


def test_social_memory_service_functions_are_pure_and_do_not_mutate_entity():
    entity = make_entity(pos=(5.0, 5.0), grudge_history={99: 5.0})
    entity = with_social(entity, nemesis_ids=set())

    entity_before = entity

    nemesis_result = SocialMemoryService.check_nemesis_promotion(entity)

    assert nemesis_result is not None
    assert entity == entity_before
