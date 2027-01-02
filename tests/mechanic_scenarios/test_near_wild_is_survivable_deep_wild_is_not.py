"""SPC-S16 (docs/world_rules/scenarios/space-environment-batch-04.md): the near wild is survivable, the deep wild is not.

Rules invoked: ENV-08 (decision 30: settled land and the near edge of the wild are survivable for the people who live beside them,
lethal ambient danger belongs to deep or cursed land), ENV-02 (endurance unchanged), SURV-06 with decision 29 (wild food in wild
land outside settlements).

A human worker (its species takes half of NATURAL_TERRAIN's damage) at full HP walks a FORCED route (a staged move task, then a staged
move home), so the scenario measures the land and not the decision. No hostiles, calamity 0. The arms differ only in the route:
the MAIN arm goes to the wild-food node in `near_forest`, across the second town (`trading_hometown`), and home; the CONTROL arm goes
into `deep_forest` and stays; the VISIT arm goes to the same tile and straight home. Deep land kills by staying in it, not on contact. The world is `frontier_extended`, which compiles the home town, the second town, `near_forest` with a thicket,
and `deep_forest`. Everything is read from authoritative state, per tick, through the real kernel.
The test keeps ordering this walk; a move with no arrival rule is no longer held for ever (divergence 2.274): the move is
reissued after each tick where the arm's goal is unmet.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import List, Tuple

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.land_hazard import hazard_tolerance_of
from src.core.arrival import has_arrived
from src.core.enums import EntityRole
from src.core.items import food_hunger_recovery
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.kernel import Kernel
from src.engine.legality import LegalityServiceV2
from src.engine.natural_healing import HEALING
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world
from src.core.species import species_of
from src.world.environment import hazard_full_health_ticks

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("scenario")]

WORLD = "frontier_extended"
SEED = 42
HOME = (35.0, 25.0)  # inside hometown
DEEP_FOREST_TILE = (2.0, 71.0)  # inside deep_forest, outside every other region's box
WINDOW = 1600  # a human dies of staying in the deep forest in about 1370 ticks
STAGED_HUNGER = 40.0  # low enough that starvation does not act during a there-and-back walk
STAYING_HUNGER = 10.0  # the same for the whole window (hunger grows 5 in 100 ticks)
FOOD_KIND = "berry_thicket"


@dataclass
class Walk:
    ticks: List[Tuple[int, int, str, int]] = field(default_factory=list)  # (tick, hp, region id, carried)
    died_in: str | None = None
    death_reason: str | None = None
    reached_node: bool = False
    returned_home: bool = False
    level: float = 0.0  # deep_forest's hazard level, as far as the worker's species takes it


def _region_id(state: AuthoritativeState, position) -> str | None:
    region = LegalityServiceV2.get_region_for_position(position, state)
    return region.id if region else None


def _carried(entity) -> int:
    return sum(s.quantity for s in entity.inventory.items if food_hunger_recovery(s.item_id) > 0.0)


def _move_to(entity, destination):
    return replace(entity, navigation=replace(entity.navigation, target=destination, target_purpose=purpose_of(entity, None, MovementMode.WANDER), target_gated=True),  # the #996 rework: the held move carries its stored purpose
                   task=TaskComponent(work_kind="ENTITY_ACT", payload={}))  # a stored target on an idle body, walked to the exact point


def _walk(destination_kind: str, turn_round: bool = False, hunger: float = STAGED_HUNGER) -> Walk:
    state = compile_world(WORLD, SEED)
    node = next(n for n in state.resource_nodes.values()
                if n.kind == FOOD_KIND and _region_id(state, n.position) == "near_forest")
    destination = node.position if destination_kind == "near_forest" else DEEP_FOREST_TILE
    worker = next(e for e in state.entities.values()
                  if e.identity.role == EntityRole.WORKER and species_of(e) == "human")
    assert (worker.identity.properties or {}).get("faction_id") == "town_council"
    worker = replace(worker, biological=replace(worker.biological, hunger=hunger),
                     inventory=replace(worker.inventory, gold=0, items=[]),
                     navigation=replace(worker.navigation, position=HOME), combat=replace(worker.combat, hp=worker.combat.max_hp))
    worker = _move_to(worker, destination)
    staged = replace(state, entities={worker.id: worker},
                     regions={i: replace(r, calamity_intensity=0.0) for i, r in state.regions.items()})
    deep = staged.regions["deep_forest"]
    walk = Walk(level=deep.hazard_level * hazard_tolerance_of(worker, deep.hazard_kind))
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=staged, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True}, governor=PinnedNormalGovernor())
    try:
        for _ in range(WINDOW):
            kernel.tick_once()
            now = kernel._state
            entity = now.entities[worker.id]
            region = _region_id(now, entity.navigation.position)
            walk.ticks.append((now.tick, entity.combat.hp, region, _carried(entity)))
            if not entity.combat.alive:
                walk.died_in, walk.death_reason = region, str(entity.lifecycle.death_reason)
                break
            if destination_kind == "near_forest":
                if not walk.reached_node and _carried(entity) >= 1:
                    walk.reached_node = True  # it gathered at the node: turn it round
                elif walk.reached_node and entity.navigation.position == HOME:
                    walk.returned_home = True
                    break
            elif turn_round:
                if entity.navigation.position == DEEP_FOREST_TILE:
                    walk.reached_node = True  # it stood on the tile: turn it round
                elif walk.reached_node and entity.navigation.position == HOME:
                    walk.returned_home = True
                    break
            order = HOME if walk.reached_node else destination
            now = kernel._state
            held = _move_to(now.entities[worker.id], order)
            if destination_kind == "near_forest" and not walk.reached_node and has_arrived(held.navigation.position, node.position):
                held = replace(held, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": node.id}))  # a node is gathered only by held work
            kernel._state = replace(now, entities={**now.entities, worker.id: held})
    finally:
        kernel.shutdown()
    return walk


@pytest.fixture(scope="module")
def main_arm() -> Walk:
    return _walk("near_forest")


@pytest.fixture(scope="module")
def control_arm() -> Walk:
    return _walk("deep_forest", hunger=STAYING_HUNGER)


@pytest.fixture(scope="module")
def visit_arm() -> Walk:
    return _walk("deep_forest", turn_round=True)


def test_main_arm_the_worker_crosses_the_second_town_gathers_in_the_near_forest_and_walks_home_alive(main_arm):
    regions = {row[2] for row in main_arm.ticks}
    assert {"hometown", "trading_hometown", "near_forest"} <= regions  # the route really crossed the second town into the near forest
    assert main_arm.reached_node  # it gathered at least 1 (set once it carries one); it may eat it on the way home
    assert main_arm.returned_home and main_arm.died_in is None


def test_main_arm_no_health_is_lost_to_the_land_on_any_tick(main_arm):
    hps = [row[1] for row in main_arm.ticks]
    assert hps[0] == hps[-1] == max(hps)  # full HP throughout: hazard_damage is 0 in the towns and in the near forest


def test_control_arm_the_worker_that_stays_in_the_deep_forest_dies_of_it_within_the_computed_time(control_arm):
    assert control_arm.died_in == "deep_forest" and control_arm.death_reason == "HAZARD"
    assert control_arm.ticks[-1][1] == 0
    inside_before = [row[1] for row in control_arm.ticks if row[2] != "deep_forest"]
    assert inside_before and all(hp == inside_before[0] for hp in inside_before)  # the loss starts only inside deep_forest
    inside = sum(1 for row in control_arm.ticks if row[2] == "deep_forest")
    computed = 1.0 / (control_arm.level / hazard_full_health_ticks() - 1.0 / HEALING.awake_ticks)
    assert inside == pytest.approx(computed, rel=0.05)


def test_visit_arm_a_there_and_back_visit_costs_health_and_does_not_kill(visit_arm):
    assert visit_arm.reached_node and visit_arm.returned_home and visit_arm.died_in is None
    assert 0 < min(row[1] for row in visit_arm.ticks) < visit_arm.ticks[0][1]


def test_no_settled_region_carries_a_standing_ambient_hazard_at_compile():
    from pathlib import Path
    settled_kinds = {"TOWN", "SETTLEMENT"}
    for resolved in sorted(Path("data/worlds").glob("*/resolved")):
        for region in compile_world(resolved.parent.name, SEED).regions.values():
            if region.kind in settled_kinds or region.id == "survivor_outpost":
                assert region.hazard_level == 0.0, (resolved.parent.name, region.id, region.hazard_level)
