"""
Regional trauma can accrue in `generated_frontier_3_42`'s `moon_cave` region, the corpus's only LAIR-kind Place
(`moon_cave_lair`, data/content/world_modules/moon_cult_ruins.yaml): a body that dies in a fight there raises
`trauma_score`, and the same fight outside the cave does not (`regional_trauma`,
TCK-20260914-LAIR-REGION-TRAUMA-NEVER-ACCUMULATES, still open).

This replaces a 5000-tick run that asserted `moon_cave` trauma stays 0.0 because nobody can die there. That claim
is disproved: bodies can die there. The old run also depended on machine speed: without audit_mode the governor
changed mode 310 times in one 5000-tick run on the dev host, so which bodies went where differed by host. A hazard
death adds no trauma (only a violent cause counts, src/core/violent_cause.py), and trauma decays.

Which causes count is pinned by tests/unit/core/test_violent_cause.py; this test covers the compiled world only.
The fight is staged as the attacker's own task: whether a body chooses to walk to the cave is not tested here.
It checks that a death there counts, not that bodies get there on their own.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.faction import get_faction_id_str
from src.core.state import TaskComponent
from src.engine.kernel import Kernel
from src.engine.spatial_query import SpatialQueryService
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

# A blow lands at once: the question is which death counts, and the ground of the cave would kill a body of 1 health before a swing ends.
pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("blows_land_at_once")]

_WORLD_ID = "generated_frontier_3_42"
_SEED = 42
_TICKS = 10
_IN_CAVE = (115.0, 90.0)
_OUTSIDE_CAVE = (145.0, 90.0)


def _first_of(state, faction_id):
    ids = [eid for eid, body in sorted(state.entities.items()) if get_faction_id_str(body) == faction_id and body.combat.alive]
    assert ids, f"{_WORLD_ID} no longer composes a living {faction_id} body"
    return ids[0]


def _placed(body, pos, **combat):
    return replace(body, navigation=replace(body.navigation, position=pos, target=None), combat=replace(body.combat, **combat))


@pytest.mark.parametrize("pos, in_cave", [(_IN_CAVE, True), (_OUTSIDE_CAVE, False)], ids=["in_cave", "outside_cave"])
def test_a_violent_death_raises_moon_cave_trauma_only_when_it_happens_in_the_cave(pos, in_cave):
    state, _report = WorldCompiler.compile(WorldRepository("data/worlds").load_world(_WORLD_ID), _SEED)
    attacker_id, victim_id = _first_of(state, "town_council"), _first_of(state, "orc_clan")

    attacker = _placed(state.entities[attacker_id], pos, hp=100000, max_hp=100000, readiness=100.0)
    attacker = replace(attacker, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": victim_id}))
    victim = _placed(state.entities[victim_id], (pos[0] + 1.0, pos[1]), hp=1, readiness=0.0)
    state = replace(state, entities={**state.entities, attacker_id: attacker, victim_id: victim})

    for spot in (attacker.navigation.position, victim.navigation.position):
        region = SpatialQueryService.get_region_at(state, spot)
        assert (region is not None and region.id == "moon_cave") is in_cave, f"staging defect: {spot} is in {region and region.id}"
    assert state.regions["moon_cave"].trauma_score == 0.0

    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(_SEED), flags={"audit_mode": True, "no_frame_pacing": True})
    trauma, death_index = [], None
    try:
        for index in range(_TICKS):
            kernel.tick_once()
            trauma.append(kernel.state.regions["moon_cave"].trauma_score)
            body = kernel.state.entities.get(victim_id)
            if death_index is None and (body is None or not body.combat.alive):
                death_index = index
            if death_index is not None and index > death_index:
                break
    finally:
        kernel.shutdown()

    assert death_index is not None, f"the staged attack killed nobody in {_TICKS} ticks"
    if in_cave:
        assert max(trauma[death_index:]) > 0.0, f"a violent death in moon_cave added no trauma: {trauma}"
    else:
        assert max(trauma) == 0.0, f"a fight outside moon_cave raised its trauma: {trauma}"
