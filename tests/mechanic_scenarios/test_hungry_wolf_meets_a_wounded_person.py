"""Designer check (decisions 44, 47, 49): a HUNGRY wolf that meets a badly hurt person, with nothing else in reach, attacks.

"Wolves and people avoid each other unless need and advantage meet": the need is a hungry meat-eater, the advantage is a person it believes it
can overcome (here a wounded one: the kinds tie, and the wounds make the person a band weaker). Staged as in LB-S20: a lone wolf and one person,
no building, no food node, through the real kernel. The controls differ in one thing each: a fed wolf, and no wolf at all. Nothing names a wolf or
a person: the relation is derived.

The evidence is the person's own record: it lost health, and the wolf hit it last. The wolf's action is no evidence, because a kill clears it within the tick.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world
from src.core.species import species_of

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

WORLD, SEED, WINDOW = "frontier_living_world", 42, 80
HUNGRY, FED = 85.0, 0.0
WOUNDED_HP = 5


def _losses(*, hunger, with_wolf=True):
    """Every loss of health of the wounded person, as (health lost, whether the wolf dealt it)."""
    state = compile_world(WORLD, SEED)
    wolf = next(e for e in state.entities.values() if species_of(e) == "wolf")
    person = next(e for e in state.entities.values() if species_of(e) == "human")
    x, y = wolf.navigation.position
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=hunger))
    person = replace(person, navigation=replace(person.navigation, position=(x + 3.0, y), target=None), combat=replace(person.combat, hp=WOUNDED_HP),
                     inventory=replace(person.inventory, items=()))
    # The wolf's den drains 20 health a tick from a person: without this the terrain kills the person before the wolf decides anything.
    calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
    entities = {person.id: person, **({wolf.id: wolf} if with_wolf else {})}
    state = replace(state, entities=entities, buildings={}, building_tiles={}, resource_nodes={}, regions=calm)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    losses, health, last_hit_tick = [], person.combat.hp, person.combat.last_hit_tick
    try:
        for _ in range(WINDOW):
            kernel.tick_once()
            now = kernel._state.entities[person.id].combat
            if now.hp < health:
                losses.append((health - now.hp, now.last_attacker_id == wolf.id and now.last_hit_tick != last_hit_tick))
            health, last_hit_tick = now.hp, now.last_hit_tick
    finally:
        kernel.shutdown()
    return losses


def test_a_hungry_wolf_attacks_a_wounded_person_with_nothing_else_in_reach():
    losses = _losses(hunger=HUNGRY)
    assert losses and all(by_wolf for _, by_wolf in losses), f"every loss of health must be the wolf's, not the terrain's: {losses}"


@pytest.mark.parametrize("scene", [{"hunger": FED}, {"hunger": HUNGRY, "with_wolf": False}], ids=["a_fed_wolf", "no_wolf"])
def test_control_the_same_person_loses_no_health(scene):
    assert _losses(**scene) == []
