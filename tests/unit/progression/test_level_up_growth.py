"""
TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

A level gives every body the same points and reads no role for them: a body of medium wits or more splits strength and vitality by its
bravery. Levels are granted in one place, and the level_up event carries what was granted.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

from src.content.progression_settings import progression_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState, PersonalityComponent
from src.core.updates import EntityUpdate, IdentityUpdate, LevelGrowth, RewardUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.evolution import EvolutionSystem
from src.engine.level_up_choice import choose_level_up_growth
from src.observability.event_shapers import ProgressionShaper
from src.progression.leveling import LevelingService


def _body(kind: str, bravery: float, role: EntityRole = EntityRole.MONSTER):
    return (V2EntityBuilder(1).kind(kind).location(0.0, 0.0)
            .identity(role=role, evolution_level=1, personality=PersonalityComponent(bravery=bravery))
            .aptitude(vit_apt=1.0, str_apt=1.0, end_apt=1.0)
            .lifecycle(active=True).build())


def _level_up(body, levels: int = 1) -> EntityUpdate:
    xp = sum(LevelingService.get_xp_required(level) for level in range(1, 1 + levels))
    state = AuthoritativeState(tick=1, seed=1, entities={1: body})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate(evolution_points_delta=xp))})
    return EvolutionSystem.evaluate(state, update).entity_updates[1]


def _points(update) -> tuple[int, int, int]:
    return update.attributes.strength_delta, update.attributes.vitality_delta, update.attributes.endurance_delta


@pytest.mark.parametrize("bravery,strength,vitality", [(0.0, 2, 8), (0.1, 3, 7), (0.5, 5, 5), (0.9, 7, 3), (1.0, 8, 2)])
def test_a_medium_wits_body_splits_by_bravery(bravery, strength, vitality):
    body = _body("human", bravery)
    growth = choose_level_up_growth(body, progression_settings())
    assert growth == LevelGrowth(strength=strength, vitality=vitality, endurance=2, bravery=bravery, chose=True)
    assert body.identity.personality.bravery == bravery


@pytest.mark.parametrize("kind", ["wolf", "no_such_kind"])
def test_small_wits_and_an_undeclared_species_grow_as_written(kind):
    growth = choose_level_up_growth(_body(kind, 0.9), progression_settings())
    assert (growth.strength, growth.vitality, growth.endurance, growth.chose) == (5, 5, 2, False)


def test_control_todays_split_at_1001_braveries():
    """The formula on main before the choice read a body's life: round half up(5 x (1 + 0.6 x (2b - 1))) strength, the rest vitality."""
    settings = progression_settings()
    for i in range(1001):
        bravery = i / 1000
        strength = math.floor(5 * (1 + 0.6 * (2 * bravery - 1)) + 0.5)
        growth = choose_level_up_growth(_body("human", bravery), settings)
        assert (growth.strength, growth.vitality) == (strength, 10 - strength), bravery


def test_the_role_changes_the_skills_and_not_the_points():
    hero = _level_up(_body("human", 0.9, EntityRole.HERO))
    other = _level_up(_body("human", 0.9, EntityRole.GUARD))
    assert _points(hero) == _points(other) == (7, 3, 2)
    assert hero.identity.unspent_ap_delta == other.identity.unspent_ap_delta == 0
    assert hero.identity.learned_skills == ["power_strike"] and other.identity.learned_skills == []


def test_three_levels_at_once_give_three_times_the_split():
    assert _points(_level_up(_body("human", 0.9), levels=3)) == (21, 9, 6)


def test_the_growth_survives_a_merge():
    growth = LevelGrowth(strength=7, vitality=3, endurance=2, bravery=0.9, chose=True)
    assert IdentityUpdate(level_growth=growth).merge(IdentityUpdate(evolution_points_delta=1)).level_growth == growth
    assert IdentityUpdate(evolution_points_delta=1).merge(IdentityUpdate(level_growth=growth, evolution_level_set=2)).level_growth == growth


def test_the_level_up_event_carries_the_split_and_the_bravery():
    body = _body("human", 0.9)
    update = StateUpdate(entity_updates={1: _level_up(body)})
    events = ProgressionShaper().shape(AuthoritativeState(tick=1, seed=1, entities={1: body}), update, 1)
    payload = next(e.payload for e in events if e.event_type == "level_up")
    assert payload == {"new_level": 2, "strength": 7, "vitality": 3, "endurance": 2, "bravery": 0.9, "chose": True}


def test_the_leveling_service_counts_xp_and_grants_no_level():
    update = LevelingService.process_progression(_body("human", 0.5).identity, 10_000)
    assert update == IdentityUpdate(evolution_points_delta=10_000)


def test_an_inactive_body_keeps_its_points_and_levels_at_its_next_update_once_active():
    body = _body("human", 0.5)
    asleep = replace(body, lifecycle=replace(body.lifecycle, active=False))
    xp = LevelingService.get_xp_required(1)
    reward = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, reward=RewardUpdate(xp_gain=xp))})
    skipped = EvolutionSystem.evaluate(AuthoritativeState(tick=1, seed=1, entities={1: asleep}), reward)
    kept = ApplyPath._apply_entity_update(asleep, skipped.entity_updates[1])
    assert (kept.identity.evolution_level, kept.identity.evolution_points) == (1, xp)

    awake = replace(kept, lifecycle=replace(kept.lifecycle, active=True))
    nothing_new = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate())})
    levelled = EvolutionSystem.evaluate(AuthoritativeState(tick=2, seed=1, entities={1: awake}), nothing_new)
    after = ApplyPath._apply_entity_update(awake, levelled.entity_updates[1])
    assert (after.identity.evolution_level, after.identity.evolution_points) == (2, 0)

