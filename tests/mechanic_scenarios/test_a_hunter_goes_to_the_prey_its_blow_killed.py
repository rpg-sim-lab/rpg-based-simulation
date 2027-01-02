"""A body whose blow killed knows where the body fell (TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED, divergence 2.363), through the real kernel with real swings.

A wolf and a cave spider of the compiled world, on calm land with one prey and nothing else to eat. Control: with the memory of one's own kill taken away the place is unknown at the kill (a hunter that then looks there may still find it)."""
from __future__ import annotations

from dataclasses import replace
from unittest import mock

import pytest

from src.core.state import RegionState
from src.engine import known_places
from src.engine.carcass import CORPSE_ID_BASE
from tests.helpers.scenario import compile_world, run_scenario
from tests.mechanic_scenarios.test_a_territorial_body_moves_its_home import (
    HUNGRY,
    KINDS,
    PREY,
    SEED,
    WORLD,
    _away,
    _bare,
    _of_archetype,
    _of_kind,
    _put,
)

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

HUNT_WINDOW, MEAL_AFTER = 300, 60
REACHES = (1, 4)  # a blow beside the prey, and one from some tiles off: the hunter then has to walk to what it killed
KILLING_ATTACK = 10_000.0  # far above any health: the kill does not hang on how much the prey has left
DEADLY_LEVEL = 12.0


def _deadly_beyond(state, hunter_x, prey_x):
    """Land that drains the prey, from half way to it and on, and calm land on the hunter's side: a death that is certain and nobody's blow."""
    middle = (hunter_x + prey_x) / 2.0
    far, near = (middle - 200.0, middle - 1.0), (middle, middle + 200.0)
    if prey_x > hunter_x:
        far, near = (middle + 1.0, middle + 200.0), (middle - 200.0, middle)
    deadly = RegionState(id="deadly", name="Deadly", bounds=(far[0], -200.0, far[1], 300.0), hazard_level=DEADLY_LEVEL, hazard_kind="ARCANE_CORRUPTION")
    calm = RegionState(id="calm", name="Calm", bounds=(near[0], -200.0, near[1], 300.0), hazard_level=0.0)
    return replace(state, regions={"deadly": deadly, "calm": calm})


def _hunt(kind, reach):
    world = compile_world(WORLD, SEED)
    hunter, prey = _of_kind(world, kind)[0], _of_archetype(world, PREY[kind])
    spot = _away(hunter, world)
    hunter = _put(hunter, spot, hunger=HUNGRY, fed_tick=world.tick)
    hunter = replace(hunter, combat=replace(hunter.combat, range=reach, atk=KILLING_ATTACK, base_atk=KILLING_ATTACK))   # its first blow kills
    prey = replace(prey, navigation=replace(prey.navigation, position=(spot[0] + float(reach), spot[1]), target=None))
    return _bare(world, hunter, prey), hunter.id, prey.id


def _knows(state, hunter_id, prey_id):
    return f"carcass:{CORPSE_ID_BASE + prey_id}" in state.entities[hunter_id].cognition.memory.spatial.known_places


def _swings(body):
    return body.action is not None and body.action.action == "blow"


def _until_the_kill(state, hunter_id, prey_id):
    run = run_scenario(state, ticks=HUNT_WINDOW, seed=SEED, observe=lambda s: s, until=lambda s: not s.entities[prey_id].combat.alive)
    after = run.observed
    assert not after.entities[prey_id].combat.alive, "setup: the hunter kills its prey"
    assert after.entities[prey_id].combat.last_attacker_id == hunter_id, "setup: by its blow"
    return after


def _forgetting():
    return mock.patch.object(known_places, "with_own_kill", lambda striker, victim, update, tick: update)


@pytest.mark.parametrize("kind, reach", [(kind, reach) for kind in KINDS for reach in REACHES])
def test_a_hunter_knows_where_its_blow_killed(kind, reach):
    state, hunter_id, prey_id = _hunt(kind, reach)
    assert _knows(_until_the_kill(state, hunter_id, prey_id), hunter_id, prey_id)
    with _forgetting():
        assert not _knows(_until_the_kill(state, hunter_id, prey_id), hunter_id, prey_id)  # the control: nothing else told it that early


@pytest.mark.parametrize("kind, reach", [(kind, reach) for kind in KINDS for reach in REACHES])
def test_a_hunter_eats_where_its_blow_killed(kind, reach):
    state, hunter_id, prey_id = _hunt(kind, reach)
    killed = _until_the_kill(state, hunter_id, prey_id)
    hunger = killed.entities[hunter_id].biological.hunger
    meal = run_scenario(killed, ticks=MEAL_AFTER, seed=SEED, observe=lambda s: s.entities[hunter_id],
                        until=lambda s: s.entities[hunter_id].biological.hunger < hunger - 5.0)
    assert meal.observed.biological.hunger < hunger - 5.0, "it goes to its kill and eats"


@pytest.mark.parametrize("kind", KINDS)
def test_a_fed_hunter_does_not_go_to_what_it_killed(kind):
    state, hunter_id, prey_id = _hunt(kind, 4)
    swinging = run_scenario(state, ticks=HUNT_WINDOW, seed=SEED, observe=lambda s: s, until=lambda s: _swings(s.entities[hunter_id])).observed
    hunter = swinging.entities[hunter_id]
    assert _swings(hunter), "setup: the hunter begins its blow"
    fed = replace(swinging, entities={**swinging.entities, hunter_id: replace(hunter, biological=replace(hunter.biological, hunger=0.0))})  # fed before the blow lands: it chooses at the kill
    killed = _until_the_kill(fed, hunter_id, prey_id)
    assert _knows(killed, hunter_id, prey_id)
    body = CORPSE_ID_BASE + prey_id
    fallen = run_scenario(killed, ticks=MEAL_AFTER, seed=SEED, observe=lambda s: s, until=lambda s: body in s.corpses).observed
    meat = fallen.corpses[body].items
    later = run_scenario(fallen, ticks=MEAL_AFTER, seed=SEED, observe=lambda s: s).observed
    assert meat and later.corpses[body].items == meat, "its meat is untouched"


@pytest.mark.parametrize("kind", KINDS)
def test_prey_that_dies_out_of_sight_of_a_wound_teaches_the_hunter_nothing(kind):
    state, hunter_id, prey_id = _hunt(kind, 1)
    hunter, prey = state.entities[hunter_id], state.entities[prey_id]
    x, y = hunter.navigation.position
    prey = replace(prey, navigation=replace(prey.navigation, position=(x - 40.0 if x > 88 else x + 40.0, y)),
                   combat=replace(prey.combat, hp=1, last_attacker_id=hunter_id))   # wounded by it, then drained by the land far off
    hunter = replace(hunter, biological=replace(hunter.biological, hunger=0.0))
    state = _deadly_beyond(replace(state, entities={hunter_id: hunter, prey_id: prey}), x, prey.navigation.position[0])
    later = run_scenario(state, ticks=HUNT_WINDOW, seed=SEED, observe=lambda s: s, until=lambda s: not s.entities[prey_id].combat.alive).observed
    assert not later.entities[prey_id].combat.alive, "setup: the prey dies"
    assert not _knows(later, hunter_id, prey_id)
