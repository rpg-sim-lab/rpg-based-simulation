"""R3a: the HERO role grants no movement priority, and the four HERO-legacy occupations are safe to take up.

Rule: ID-02 (a word names no power). Ticket TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF.
"""
from __future__ import annotations

import importlib.util

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState
from src.engine.legality import LegalityServiceV2
from src.engine.occupancy_snapshot import OccupancySnapshot

HERO_LEGACY_OCCUPATIONS = ("hero", "mage", "hunter", "shaman")


def _body(entity_id: int, role: EntityRole, occupation: str, hp: float):
    return (
        V2EntityBuilder(entity_id)
        .kind("ACTOR")
        .location(float(entity_id), 0.0)
        .identity(role=role, occupation=occupation)
        .combat(alive=True, hp=hp, max_hp=100.0)
        .lifecycle(active=True)
        .build()
    )


@pytest.mark.parametrize("occupation", HERO_LEGACY_OCCUPATIONS)
@pytest.mark.parametrize("hp", [100.0, 10.0])
def test_a_hero_legacy_occupation_moves_with_the_priority_of_any_other_body_at_equal_hp(occupation: str, hp: float) -> None:
    holder = _body(1, EntityRole.HERO, occupation, hp)
    other = _body(2, EntityRole.CITIZEN, "worker", hp)
    monster = _body(3, EntityRole.MONSTER, "worker", hp)
    state = AuthoritativeState(tick=1, seed=1, world_time=1, entities={1: holder, 2: other, 3: monster})

    direct = [LegalityServiceV2.get_entity_priority(e, None) for e in (holder, other, monster)]
    snapshot = OccupancySnapshot.from_state(state)
    snapped = [snapshot.priority_by_entity[i] for i in (1, 2, 3)]

    assert len(set(direct)) == 1
    assert direct == snapped
    assert direct[0] == (100 if hp < 30.0 else 0)  # only the low-hp term remains


def test_the_regional_sovereignty_tax_and_debuff_service_is_gone() -> None:
    assert importlib.util.find_spec("src.world.regional_sovereignty") is None
