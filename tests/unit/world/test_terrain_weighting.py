from dataclasses import replace

import pytest
from src.core.state import (
    AuthoritativeState, EntityState, CombatComponent, NavigationComponent, StatusEffectState,
)
from src.engine.movement import MovementSystem
from src.core.enums import ReasonCode
from src.core.movement_modes import MovementMode

def test_a_step_asks_nothing_of_the_readiness_bar():
    """The bar is for blows and skills only: a body with an empty bar steps, onto a mountain too; a stunned one does not. How long the step takes is the walking clock."""
    from src.core.builder import V2EntityBuilder

    def _step(*effects):
        entity = (V2EntityBuilder(1).kind("hero").location(1, 0).combat(readiness=0.0, alive=True).navigation(movement_mode=MovementMode.WANDER).build())
        entity = replace(entity, combat=replace(entity.combat, status_effects=list(effects)))
        # Block sidesteps with WALLS to force the checked move
        state = AuthoritativeState(tick=1, seed=42, entities={1: entity}, terrain={(1, 1): "mountain"},
                                   blocked_tiles={(2, 0), (0, 0), (1, -1)})
        return MovementSystem.resolve_move(state, entity, (1, 1))[1]

    allowed = _step()
    assert allowed.moved_this_tick is True and allowed.new_position == (1, 1)

    refused = _step(StatusEffectState("stunned", expires_tick=5))
    assert refused.moved_this_tick is False and refused.new_position is None
    assert refused.navigation.failure_reason == ReasonCode.ATTACKER_STATUS_BLOCKED

def test_terrain_readiness_success():
    """
    Test that movement into high-cost terrain succeeds if readiness is sufficient.

    TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-DECOUPLE (docs/guidelines/
    intentional_divergences.md Section 2.38): a successful move no longer costs readiness at
    all -- readiness is a pure attack-eligibility gate, stamina is the sole movement-fatigue
    resource.
    """
    terrain = {(1, 1): "mountain"}
    from src.core.builder import V2EntityBuilder
    entity = (V2EntityBuilder(1)
        .kind("hero")
        .location(1, 0)
        .combat(readiness=100.0)
        .combat(move_cost=10.0, alive=True)
        .navigation(movement_mode=MovementMode.WANDER)
        .build())
    
    state = AuthoritativeState(
        tick=1,
        seed=42,
        entities={1: entity},
        terrain=terrain
    )
    
    target_pos = (1, 1)
    updates = MovementSystem.resolve_move(state, entity, target_pos)
    
    ent_upd = updates[1]
    assert ent_upd.moved_this_tick is True
    assert ent_upd.new_position == (1, 1)
    assert ent_upd.readiness_delta == 0.0
