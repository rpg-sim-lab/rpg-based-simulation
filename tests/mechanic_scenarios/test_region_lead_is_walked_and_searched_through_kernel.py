"""A body that needs a material and holds only a region lead walks to that region and searches it, through the real kernel
(TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES; KNOW-05; divergence 2.275).

World: one compiled body of ``frontier_extended`` (seed 42), alone, by day, needs zeroed and inventory empty, given at t0 (setup only, nothing is forced per tick) an unresolved
``iron_ore`` material blocker and one VAGUE lead naming a region it does not stand in. The blocker is injected because no producer in a normal run files one for an item
(only the blacksmith does, for a ``craft_target`` that nothing sets), so no gate world reaches this path.

Two cases: a region that holds an iron vein (the body comes to know the vein and takes it as its destination) and a region that holds none (the look ends and the region is
marked searched).
"""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.cognition import SearchIntentKind, area_search_key
from src.core.strategic import BlockerState, LeadCertainty, LeadState
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.lead_search import is_inside, known_node_of
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories

WORLD_ID = "frontier_extended"
SEED = 42
ORE = "iron_ore"
MAX_TICKS = 1500  # a walk across the map plus the 200-tick look, with room to spare


def _setup(with_vein: bool):
    """The one-body world, the region the lead names, and the body id."""
    state = compile_world(WORLD_ID, SEED)
    veins = [n for n in state.resource_nodes.values() if n.yields_item == ORE and n.remaining_charges > 0]
    vein_regions = {rid for rid in state.regions for n in veins if is_inside(state, n.position, rid)}
    wanted = sorted(vein_regions if with_vein else set(state.regions) - vein_regions)
    assert wanted, f"no region {'with' if with_vein else 'without'} an iron vein in {WORLD_ID}"
    body_id = min(i for i, e in state.entities.items() if e.kind == "human" and e.combat.alive and e.navigation.lodged_in is None)
    body = state.entities[body_id]
    outside = [r for r in wanted if not is_inside(state, body.navigation.position, r)]
    assert outside, f"the body already stands in every candidate region: {wanted}"
    here = body.navigation.position
    region_id = min(outside, key=lambda r: (abs(state.regions[r].center[0] - here[0]) + abs(state.regions[r].center[1] - here[1]), r))
    lead = LeadState(id="told", kind="location", subject=ORE, certainty=LeadCertainty.VAGUE, area_region_id=region_id)
    body = replace(
        body,
        biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0),
        strategic=replace(body.strategic, leads={"told": lead}, blockers={"need_ore": BlockerState(id="need_ore", kind="material", subject=ORE, severity=1.0)}),
    )
    state = empty_inventories(replace(state, entities={body_id: body}))
    return replace(state, world_time=DAY_WORLD_TIME), region_id, body_id


def _run_until(state, body_id, region_id, done):
    """Tick until ``done(state, body, record)``; return what was seen on the way."""
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    seen = {"entered": False, "record": None, "done": False, "trail": []}
    try:
        for tick in range(MAX_TICKS):
            kernel.tick_once()
            now = kernel._state
            body = now.entities[body_id]
            record = body.cognition.memory.spatial.area_searches.get(area_search_key(SearchIntentKind.MATERIAL, ORE, region_id))
            seen["entered"] |= is_inside(now, body.navigation.position, region_id)
            seen["record"] = record or seen["record"]
            if tick % 50 == 0:
                seen["trail"].append((now.tick, body.navigation.position, body.navigation.target, body.task.work_kind, record, sorted(body.strategic.blockers)))
            if done(now, body, record):
                seen["done"] = True
                break
    finally:
        kernel.shutdown()
    return seen


@pytest.mark.slow
def test_a_region_with_a_vein_is_walked_to_and_the_vein_is_found():
    state, region_id, body_id = _setup(with_vein=True)

    def found(now, body, _record):
        node = known_node_of(now, body, ORE)
        return node is not None and is_inside(now, node, region_id) and body.navigation.target == node

    seen = _run_until(state, body_id, region_id, found)
    assert seen["record"] is not None, f"no walk or look was ever opened for {region_id}: {seen['trail']}"
    assert seen["done"], f"the vein in {region_id} was never known and taken as destination (entered={seen['entered']}): {seen['trail']}"


@pytest.mark.slow
def test_a_region_without_a_vein_is_walked_to_searched_and_marked():
    state, region_id, body_id = _setup(with_vein=False)
    seen = _run_until(state, body_id, region_id, lambda _now, _body, record: record is not None and record.expires_tick is not None)
    assert seen["record"] is not None, f"no walk or look was ever opened for {region_id}: {seen['trail']}"
    assert seen["entered"], f"never entered {region_id}: {seen['trail']}"
    assert seen["done"], f"{region_id} was never marked searched: {seen['trail']}"
    assert seen["record"].gave_up_tick is None, f"{region_id} was given up, not searched: {seen['record']}"
