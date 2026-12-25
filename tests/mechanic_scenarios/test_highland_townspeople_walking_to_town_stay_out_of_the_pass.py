"""A walk "to town" heads for the world's town centre, which is derived from a region of type "town".

highland_traverse with the real kernel and default flags. Every human carries a full bag, so the town-return goal names the town centre in both arms. The control compiles the same world with its hometown typed "settlement", as the content had it: there is then no town centre, and the walk heads for the map's corner through the mountain pass.
"""
from __future__ import annotations

import copy
from dataclasses import replace

import pytest

from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("world_dynamics"), pytest.mark.level("mechanic_scenario")]

SEED = 42
PASS_REGION = "mountain_pass_zone"


def _world(hometown_type: str = "town") -> AuthoritativeState:
    spec, context = WorldRepository("data/worlds").load_world_with_context("highland_traverse")
    if hometown_type != "town":
        spec = spec.model_copy(update={"regions": [r.model_copy(update={"type": hometown_type}) if r.id == "hometown" else r for r in spec.regions]})
        context = copy.copy(context)
        context.region_ownership = {}
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def _with_full_bags(state: AuthoritativeState) -> AuthoritativeState:
    """Only a goal walks a body to town: a bag filled past half is what the town-return goal reads."""
    entities = dict(state.entities)
    for entity_id, body in state.entities.items():
        if body.kind == "human":
            slots = max(body.inventory.max_slots, 1)
            items = [ItemStack(item_id="wood", quantity=1) for _ in range(slots)]
            entities[entity_id] = replace(body, inventory=replace(body.inventory, max_slots=slots, items=items))
    return replace(state, entities=entities)


def _in_the_pass(state: AuthoritativeState) -> frozenset:
    return frozenset(e.id for e in state.entities.values() if e.kind == "human" and e.combat.alive and e.navigation.region_id == PASS_REGION)


def test_a_town_of_type_town_keeps_the_walk_to_town_out_of_the_mountain_pass():
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert state.town_center == ((190.0, 100.0) if arm == "treatment" else (0.0, 0.0))
        assert not _in_the_pass(state)
        return True

    result = run_with_control(lambda: _with_full_bags(_world()), ticks=150, seed=SEED, observe=_in_the_pass, trace=_in_the_pass,
                              stage_treatment=lambda state: state, stage_control=lambda _state: _with_full_bags(_world("settlement")), check_setup=check_setup)

    assert not frozenset().union(*result.treatment.trace)
    assert frozenset().union(*result.control.trace), "the control must show the walk into the pass, or the treatment proves nothing"


def test_the_compiled_hometown_is_an_owned_town():
    state = _world()
    hometown = state.regions["hometown"]
    assert (hometown.kind, hometown.influence, hometown.owner_faction_id) == ("TOWN", 100.0, 2)
    min_x, min_y, max_x, max_y = hometown.bounds
    assert {(min_x, min_y), ((min_x + max_x) // 2, (min_y + max_y) // 2)} <= set(state.town_tiles)
