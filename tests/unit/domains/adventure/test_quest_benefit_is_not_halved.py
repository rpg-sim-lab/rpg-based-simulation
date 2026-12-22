"""A quest route keeps its own expected benefit for a body that is not a HERO: no occupation halves it."""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.domains.adventure.schema import AdventureRouteOption, RouteFamily
from src.domains.adventure.scoring import AdventureRouteScorer


def _score(role, family):
    entity = V2EntityBuilder(1).kind("CITIZEN").location(0.0, 0.0).identity(role=role).build()
    route = AdventureRouteOption(family=family, score=0.0, confidence=1.0, expected_benefit=0.8, expected_risk=0.0)
    return AdventureRouteScorer.score(entity, route).score


@pytest.mark.parametrize("role", [EntityRole.CITIZEN, EntityRole.SHOPKEEPER, EntityRole.WORKER, EntityRole.GUARD])
def test_a_non_hero_quest_route_scores_like_the_same_route_without_capability_matching(role):
    hero_without_a_match = _score(EntityRole.HERO, RouteFamily.QUEST_OPPORTUNITY)

    # The HERO-only x1.10 (inventory row R3-10) stays until item 8; strip it to compare the benefit alone.
    assert _score(role, RouteFamily.QUEST_OPPORTUNITY) == pytest.approx(hero_without_a_match / 1.10)
