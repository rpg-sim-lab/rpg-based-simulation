"""A dead body is not a perceived threat (TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT), through the real kernel.

Raider 27 of crowded_frontier seed 45 (the v1 gate's V3 death) at hp 2/70 stands at (54,40), east of an inn at (23,39). A guard and two workers lie (or stand) at
x 44-46 on its walk. When they lie there DEAD the raider must neither flee nor keep away from them. When they stand there ALIVE and idle it backs off while little hungry, and
walks for food past them when very hungry (keeping away and carrying on cross between the two); once one of them, slower than it, is engaged with it, it flees. In the gate run they were corpses and
the raider shuttled between the corpses and the inn until it starved (the neighbour view lists the dead, and the panic gate counted them as threats).
"""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from tests.helpers.chosen_fight import struck_by

pytestmark = pytest.mark.integration

PINNED = {11: (45.0, 41.0), 3: (46.0, 40.0), 2: (44.0, 40.0)}
# The fixture is isolated by a rule, not a list: before every tick every body except the raider and the pins is removed (hp 0, not alive, not
# active), so no other live body (the wild hunters, the caravan escorts that survive bandit_road since its hazard is 0, bandits) can be the
# threat the raider sees (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION, owner #1045 7439011294).
KEPT = {27, *PINNED}
AWAY_REASONS = ("FLEE_THREAT", "KEEP_DISTANCE")  # fled when the townsfolk act on it, kept away from when they only stand


# 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): the finders read the subject's KNOWN places, so the subject here knows the building(s) it was staged beside or walking to, built with S1's own record constructor (the S2a known-inn device). Nothing else about the scene or any assertion changes.
def _knowing(entity, state):
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, with_known_places
    inns = [b for b in state.buildings.values() if b.kind == "inn"]
    inn = min(inns, key=lambda b: abs(b.position[0] - 23.0) + abs(b.position[1] - 39.0))   # the inn at (23, 39) of the docstring
    return with_known_places(entity, [_building_place(state, inn, int(state.tick), perception_settings())], 8)


def _run_raider(run_id, *, alive, hunger, ticks, struck_from_x=None, guard_kind=None, health=(2, 70)):
    """The ticks of a flight or keep-away, the lowest hunger of raider 27 and its trail of (tick, x, task reason) over `ticks` ticks, with the three townsfolk pinned
    alive or dead on its walk. ``struck_from_x``: the first time the raider is at or west of it, the guard has just hit it for 1.
    ``guard_kind``: the guard has the legs of this kind. ``health``: the raider's hp and max_hp."""
    from tools.test_architecture.rpg_gate_run import build_kernel

    kernel = build_kernel("crowded_frontier", 45, run_id)
    away_ticks, lowest_hunger, trail, struck_at = [], hunger, [], None
    try:
        state = kernel.state
        entities = dict(state.entities)
        raider = entities[27]
        entities[27] = replace(raider, navigation=replace(raider.navigation, position=(54.0, 40.0)), combat=replace(raider.combat, hp=health[0], max_hp=health[1]),
                               biological=replace(raider.biological, hunger=hunger, sleep_debt=0.0), inventory=replace(raider.inventory, gold=10))
        entities[27] = _knowing(entities[27], state)
        object.__setattr__(state, "entities", entities)
        for _ in range(ticks):
            held = dict(kernel.state.entities)
            for eid, pos in PINNED.items():
                e = held[eid]
                held[eid] = replace(e, navigation=replace(e.navigation, position=pos), combat=replace(e.combat, hp=e.combat.max_hp if alive else 0, alive=alive))
            if guard_kind is not None:
                held[11] = replace(held[11], kind=guard_kind)
            for eid in [eid for eid in held if eid not in KEPT]:
                e = held[eid]
                held[eid] = replace(e, combat=replace(e.combat, hp=0, alive=False), lifecycle=replace(e.lifecycle, active=False))
            if struck_from_x is not None and struck_at is None and held[27].navigation.position[0] <= struck_from_x:
                struck_at = kernel.state.tick
                held[27] = struck_by(held[27], 11, tick=struck_at - 1)
            object.__setattr__(kernel.state, "entities", held)
            kernel.tick_once()
            raider = kernel.state.entities[27]
            if (raider.task.payload or {}).get("reason") in AWAY_REASONS:
                away_ticks.append(kernel.state.tick)
            lowest_hunger = min(lowest_hunger, raider.biological.hunger)
            trail.append((kernel.state.tick, raider.navigation.position[0], (raider.task.payload or {}).get("reason")))
            if not raider.combat.alive:
                break
        return away_ticks, lowest_hunger, trail
    finally:
        try:
            kernel.shutdown()
        except Exception:
            pass
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)


def test_a_corpse_in_view_gives_no_flight_or_keep_away():
    away_ticks, _, _ = _run_raider("corpse_no_panic", alive=False, hunger=50.0, ticks=60)
    assert away_ticks == []


def test_a_live_hostile_in_view_is_fled_or_kept_away_from():
    away_ticks, _, _ = _run_raider("live_hostile_panics", alive=True, hunger=30.0, ticks=60)
    assert away_ticks, "a hp-2 raider in sight of a live guard and two live workers must still get away from them"


def test_a_hungry_raider_with_the_townsfolk_dead_on_its_walk_reaches_a_meal_and_eats():
    _, lowest, _ = _run_raider("corpse_raider_eats", alive=False, hunger=80.0, ticks=300)
    assert lowest < 70.0, "the raider never ate"


def test_the_same_raider_very_hungry_walks_for_food_past_the_idle_townsfolk():
    away_ticks, _, trail = _run_raider("live_raider_walks", alive=True, hunger=80.0, ticks=5)
    assert away_ticks == [], "nobody has acted on it, and the meal outbids keeping away"
    assert trail[-1][1] < 54.0, f"setup: it walks toward them: {trail}"


def test_the_very_hungry_raider_flees_once_one_of_the_townsfolk_is_engaged_with_it():
    """The guard has a slime's slow legs and the raider is small but unhurt: an injured one would be hardly faster than the guard, and it strikes."""
    away_ticks, _, trail = _run_raider("live_raider_struck", alive=True, hunger=80.0, ticks=40, struck_from_x=48.0, guard_kind="slime", health=(20, 20))
    near = [tick for tick, x, _ in trail if x <= 48.0]
    assert near, f"setup: it walks to within the guard's reach: {trail}"
    assert [t for t in away_ticks if t < near[0]] == [], "it walked until then"
    assert any(reason == "FLEE_THREAT" for _, _, reason in trail), f"an engaged threat is fled: {trail}"
