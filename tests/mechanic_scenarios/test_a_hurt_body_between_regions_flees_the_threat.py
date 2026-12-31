"""TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE: a hurt body on ground in no region still gets away from what hurts it,
when that foe is slower. From a foe as fast on its heels a body this badly hurt does not run: it strikes.

frontier_living_world with the real kernel and default flags. Both arms print (-s) the tile, walk target and distance to the foe per tick. The control is the same body inside a region."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

from src.core.held_intent import HeldAction
from src.core.models.inventory import ItemStack
from src.core.standable_tile import static_obstruction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.tactical_destinations import containing_region
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs
from tests.mechanic_scenarios.test_entity_target_navigation_tracks_live_position_through_kernel import (
    FULL_LOAD,
)

pytestmark = [pytest.mark.domain("tactical"), pytest.mark.level("mechanic_scenario")]

SEED = 42
TICKS = 30
FOE_OF = {"human": "goblin", "wolf": "human"}


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    return compile_world("frontier_living_world", SEED)


def _open(state: AuthoritativeState, x: int, y: int) -> bool:
    return static_obstruction((x, y), state) is None


def _spot(state: AuthoritativeState, in_region: bool):
    """The first tile (by x, then y) with open ground 12 tiles west of it and the foe's tile east of it, all inside a region or all in none."""
    for x in range(20, 140):
        for y in range(5, 140):
            tiles = [(x + dx, y) for dx in range(-12, 2)]
            if all(_open(state, *t) for t in tiles) and all((containing_region(state, (float(t[0]), float(t[1]))) is not None) is in_region for t in tiles):
                return float(x), float(y)
    raise LookupError(f"no spot with in_region={in_region}")


def _arrange(species: str, in_region: bool):
    state = _compiled()
    body_id = pick_body(state, species=species)
    foe_id = pick_body(state, species=FOE_OF[species])
    spot = _spot(state, in_region)
    beside = (spot[0] + 1.0, spot[1])

    def alone(world: AuthoritativeState) -> AuthoritativeState:
        body, foe = world.entities[body_id], world.entities[foe_id]
        hp, max_hp = max(1, body.combat.max_hp // 5), body.combat.max_hp
        # The foe has a slime's slow legs, which the body can see, and a full load, so it falls behind.
        foe = replace(foe, kind="slime", inventory=replace(foe.inventory, items=[ItemStack("iron_ore", FULL_LOAD)]))
        if species == "wolf":  # more health than a blow, at the same low share
            hp, max_hp = 30, 150  # and no more than that: a wolf of 1000 health is a match for any human it meets, even hurt, and stays to fight
            foe = replace(foe, combat=replace(foe.combat, hp=1000, max_hp=1000))  # strong enough to follow the wolf
        else:  # timid: one blow is still expected from a foe on its heels, and a bolder one would strike
            body = replace(body, identity=replace(body.identity, personality=replace(body.identity.personality, bravery=0.0)))
        body = replace(body, combat=replace(body.combat, hp=hp, max_hp=max_hp, last_attacker_id=foe_id, last_hit_attackers=(foe_id,),
                                            last_hit_tick=world.tick),
                       strategic=replace(body.strategic, home_region_id=None))
        foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": body_id}))
        return replace(world, entities={body_id: body, foe_id: foe})

    world = stage(alone, at(body_id, spot), at(foe_id, beside), with_needs(body_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME))(state)
    return world, body_id, foe_id, spot


@pytest.mark.parametrize("in_region", [False, True], ids=["in_no_region", "control_in_a_region"])
@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_hurt_body_gets_farther_from_the_foe_beside_it(species, in_region):
    world, body_id, foe_id, spot = _arrange(species, in_region)
    assert (containing_region(world, spot) is not None) is in_region and world.entities[body_id].strategic.home_region_id is None

    def read(state: AuthoritativeState):
        body, foe = state.entities[body_id], state.entities[foe_id]
        here, there = body.navigation.position, foe.navigation.position
        row = (state.tick, here, body.navigation.target, abs(here[0] - there[0]) + abs(here[1] - there[1]), body.combat.hp,
               body.task.held_intent is not None and body.task.held_intent.action in (HeldAction.FLEE, HeldAction.KEEP_AWAY))
        print(species, "in_region" if in_region else "no_region", row)
        return row

    rows = run_scenario(world, ticks=TICKS, seed=SEED, observe=lambda s: None, trace=read).trace

    assert any(row[5] for row in rows), "it never chose to leave"
    assert max(row[3] for row in rows) >= 5, f"it never got away: {rows[-1]}"
