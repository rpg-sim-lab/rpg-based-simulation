"""A dead body is not a perceived threat (TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT), through the real kernel.

Raider 27 of crowded_frontier seed 45 (the v1 gate's V3 death) at hp 2/70 stands at (54,40), east of an inn at (23,39). A guard and two workers lie (or stand) at
x 44-46 on its walk. When they lie there DEAD the raider must not panic from them; when they stand there ALIVE it still does. In the gate run they were corpses and
the raider shuttled between the corpses and the inn until it starved (the neighbour view lists the dead, and the panic gate counted them as threats).
"""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

PINNED = {11: (45.0, 41.0), 3: (46.0, 40.0), 2: (44.0, 40.0)}
# The fixture is isolated by a rule, not a list: before every tick every body except the raider and the pins is removed (hp 0, not alive, not
# active), so no other live body (the wild hunters, the caravan escorts that survive bandit_road since its hazard is 0, bandits) can be the
# threat the raider sees (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION, owner #1045 7439011294).
KEPT = {27, *PINNED}


# 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): the finders read the subject's KNOWN places, so the subject here knows the building(s) it was staged beside or walking to, built with S1's own record constructor (the S2a known-inn device). Nothing else about the scene or any assertion changes.
def _knowing(entity, state):
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, with_known_places
    inns = [b for b in state.buildings.values() if b.kind == "inn"]
    inn = min(inns, key=lambda b: abs(b.position[0] - 23.0) + abs(b.position[1] - 39.0))   # the inn at (23, 39) of the docstring
    return with_known_places(entity, [_building_place(inn, int(state.tick), perception_settings())], 8)


def _run_raider(run_id, *, alive, hunger, ticks):
    """Panic ticks and the lowest hunger of raider 27 over `ticks` ticks, with the three townsfolk pinned alive or dead on its walk."""
    from tools.test_architecture.rpg_gate_run import build_kernel

    kernel = build_kernel("crowded_frontier", 45, run_id)
    panic_ticks, lowest_hunger = [], hunger
    try:
        state = kernel.state
        entities = dict(state.entities)
        raider = entities[27]
        entities[27] = replace(raider, navigation=replace(raider.navigation, position=(54.0, 40.0)), combat=replace(raider.combat, hp=2, max_hp=70),
                               biological=replace(raider.biological, hunger=hunger, sleep_debt=0.0), inventory=replace(raider.inventory, gold=10))
        entities[27] = _knowing(entities[27], state)
        object.__setattr__(state, "entities", entities)
        for _ in range(ticks):
            held = dict(kernel.state.entities)
            for eid, pos in PINNED.items():
                e = held[eid]
                held[eid] = replace(e, navigation=replace(e.navigation, position=pos), combat=replace(e.combat, hp=e.combat.max_hp if alive else 0, alive=alive))
            for eid in [eid for eid in held if eid not in KEPT]:
                e = held[eid]
                held[eid] = replace(e, combat=replace(e.combat, hp=0, alive=False), lifecycle=replace(e.lifecycle, active=False))
            object.__setattr__(kernel.state, "entities", held)
            kernel.tick_once()
            raider = kernel.state.entities[27]
            if (raider.task.payload or {}).get("reason") == "PANIC_RETREAT":
                panic_ticks.append(kernel.state.tick)
            lowest_hunger = min(lowest_hunger, raider.biological.hunger)
            if not raider.combat.alive:
                break
        return panic_ticks, lowest_hunger
    finally:
        try:
            kernel.shutdown()
        except Exception:
            pass
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)


def test_a_corpse_in_view_gives_no_panic_retreat():
    panic_ticks, _ = _run_raider("corpse_no_panic", alive=False, hunger=50.0, ticks=60)
    assert panic_ticks == []


def test_a_live_hostile_in_view_still_panics():
    panic_ticks, _ = _run_raider("live_hostile_panics", alive=True, hunger=50.0, ticks=60)
    assert panic_ticks, "a hp-2 raider in sight of a live guard and two live workers must still flee"


def test_a_hungry_raider_with_the_townsfolk_dead_on_its_walk_reaches_a_meal_and_eats():
    panic_ticks, lowest = _run_raider("corpse_raider_eats", alive=False, hunger=80.0, ticks=300)
    assert lowest < 70.0, "the raider never ate"
