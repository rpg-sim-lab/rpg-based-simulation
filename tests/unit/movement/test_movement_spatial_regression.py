import pytest
from dataclasses import replace
from src.core.builder import V2EntityBuilder
from src.core.state import (
    AuthoritativeState, EntityState, IdentityComponent,
    CombatComponent, InventoryComponent, StrategicComponent,
    BiologicalComponent, SocialComponent, NavigationComponent,
    LifecycleComponent
)
from src.core.enums import EntityRole, ReasonCode, Faction
from src.core.movement_modes import MovementMode
from src.engine.movement import MovementSystem
from src.core.updates import StateUpdate, EntityUpdate

def create_mock_entity(e_id, pos, faction=Faction.HERO_GUILD, role=EntityRole.MONSTER, mode=MovementMode.WANDER, hp=100):
    return (V2EntityBuilder(e_id)
        .kind("actor")
        .location(pos[0], pos[1])
        .identity(role=role, faction=faction)
        .combat(hp=hp, max_hp=100, alive=True, readiness=100.0)
        .navigation(movement_mode=mode)
        .combat(alive=True)
        .build())

def test_sidestep_recovery():
    """Verify that if forward move is blocked, actor tries sidestepping."""
    # Actor at (1,1) tries to move to (2,1). (2,1) is blocked.
    actor = create_mock_entity(1, (1.0, 1.0))
    blocker = create_mock_entity(2, (2.0, 1.0))

    # Grid:
    # (1,0) [ ]
    # (1,1) [A] -> (2,1) [B]
    # (1,2) [ ]
    # Sidesteps: (1,0), (1,2)

    state = AuthoritativeState(tick=1, seed=42, entities={1: actor, 2: blocker})

    updates = MovementSystem.resolve_move(state, actor, (2.0, 1.0))

    # Should have sidestepped to (1,0) or (1,2)
    new_pos = updates[1].new_position
    assert new_pos in [(1.0, 0.0), (1.0, 2.0)]
    assert updates[1].moved_this_tick is True

def test_yielding_recovery():
    """Verify that a body under 30% hp can force a healthier one to yield."""
    mover = create_mock_entity(1, (1.0, 1.0), hp=20)
    occupant = create_mock_entity(2, (2.0, 1.0))

    state = AuthoritativeState(tick=1, seed=42, entities={1: mover, 2: occupant})

    # The mover tries to move to the occupant's tile. Block sidesteps (1,0) and (1,2)
    s1 = create_mock_entity(3, (1.0, 0.0))
    s2 = create_mock_entity(4, (1.0, 2.0))
    state = AuthoritativeState(tick=1, seed=42, entities={1: mover, 2: occupant, 3: s1, 4: s2})

    updates = MovementSystem.resolve_move(state, mover, (2.0, 1.0))

    # The mover should succeed
    assert updates[1].new_position == (2.0, 1.0)
    # The occupant should have yielded
    assert 2 in updates
    assert updates[2].new_position != (2.0, 1.0)
    assert updates[2].navigation.failure_reason is None and updates[2].navigation.failure_reason_clear is True  # a yield is a move: the clear, no code (2.214)

def test_hold_mode_refusal():
    """Verify that HOLD mode prevents yielding."""
    hero = create_mock_entity(1, (1.0, 1.0), role=EntityRole.HERO)
    monster = create_mock_entity(2, (2.0, 1.0), role=EntityRole.MONSTER, mode=MovementMode.HOLD)

    state = AuthoritativeState(tick=1, seed=42, entities={1: hero, 2: monster})

    # Hero tries to move to monster's tile
    updates = MovementSystem.resolve_move(state, hero, (2.0, 1.0))

    # Hero should fail (because monster won't yield and no sidesteps possible? wait, hero might sidestep)
    # To ensure hero fails, we block sidesteps
    wall_1_0 = create_mock_entity(3, (1.0, 0.0))
    wall_1_2 = create_mock_entity(4, (1.0, 2.0))
    state = AuthoritativeState(tick=1, seed=42, entities={1: hero, 2: monster, 3: wall_1_0, 4: wall_1_2})

    updates = MovementSystem.resolve_move(state, hero, (2.0, 1.0))

    assert updates[1].new_position is None
    assert updates[1].navigation.failure_reason == ReasonCode.OCCUPANCY_VIOLATION


@pytest.mark.parametrize("mode, style", [(MovementMode.RETREAT, 2), (MovementMode.RETREAT, 0), (MovementMode.WANDER, 0)])
def test_a_step_away_from_a_hostile_draws_no_blow_and_notes_no_escape(mode, style):
    """The step is ordinary for every mode and action style; an escape is written by the brain when a held flight ends, never by the step."""
    hero = create_mock_entity(1, (1.0, 1.0), role=EntityRole.HERO, mode=mode)
    hero = replace(hero, combat=replace(hero.combat, action_style=style))
    monster = create_mock_entity(2, (2.0, 1.0), faction=Faction.MONSTER_HORDE)
    state = AuthoritativeState(tick=1, seed=42, entities={1: hero, 2: monster}, feature_flags={"ENABLE_COMBAT_ENGAGEMENT": "ON"})

    updates = MovementSystem.resolve_move(state, hero, (0.0, 1.0), mode=mode)

    assert updates[1].new_position == (0.0, 1.0)
    assert updates[1].combat is None
    assert "combat_escape" not in updates[1].property_updates and updates[1].cognition_bundle_set is None
