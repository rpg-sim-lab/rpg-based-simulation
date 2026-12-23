import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.strategic import ProjectKind, ProjectState
from src.systems.routine import RoutineService


@pytest.mark.parametrize("role", [EntityRole.HERO, EntityRole.SHOPKEEPER, EntityRole.GUARD])
def test_no_routine_boost_for_hero_shopkeeper_or_guard(role):
    entity = V2EntityBuilder(1).kind("CITIZEN").location(0.0, 0.0).identity(role=role).build()
    projects = [ProjectState(id=k, kind=k, score=10.0) for k in ("SHOPKEEPING", ProjectKind.QUEST, "PATROLLING")]

    biased = RoutineService.apply_role_based_biasing(entity, projects, 1200)

    assert [p.score for p in biased] == [10.0, 10.0, 10.0]
