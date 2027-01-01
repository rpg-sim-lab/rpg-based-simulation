"""TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE, slice 1, in the real kernel: a placed body struck by an
equal in a fight it chose leaves it sooner with its profile ids than the same body without them.

Blows land at once. With a real swing both bodies stand for it and leave later: within 12 ticks the body with its ids has not left, and within 18 the one without them has
left too, so "leaves" against "stands" would hang on a window of a few ticks."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.species import species_of
from src.core.state import RegionState
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

WORLD, SEED, TICKS, AT = "frontier_living_world", 42, 12, (90.0, 50.0)
HERO_WORLD = "hero_guild_routing"  # it places a `town_hero`; WORLD places none
BRAVERY = 0.4  # between the two cautions, against an equal that is as fast (two blows on the way): it stands without the id and leaves with it


def _left_the_fight(picks, *, with_ids: bool, world_id: str = WORLD) -> bool:
    world = compile_world(world_id, SEED)
    matches = [e for e in world.entities.values() if picks(e)]
    assert matches, f"no body matches in {world_id}"
    body = min(matches, key=lambda e: e.id)
    properties = body.identity.properties if with_ids else {k: v for k, v in body.identity.properties.items() if k not in ("need_profile_id", "drive_profile_id")}
    body = replace(body, navigation=replace(body.navigation, position=AT, target=None),
                   identity=replace(body.identity, properties=properties, personality=replace(body.identity.personality, bravery=BRAVERY)))
    enemy_id = body.id + 10_000
    enemy = replace(body, id=enemy_id, navigation=replace(body.navigation, position=(AT[0] + 1.0, AT[1])),
                    identity=replace(body.identity, faction=Faction.MONSTER_HORDE, properties={**properties, "faction_id": "goblin_tribe"}))
    body = struck_by(choosing(body, enemy_id), enemy_id, tick=world.tick)
    enemy = choosing(enemy, body.id)
    land = RegionState(id="land", name="Land", bounds=(40, 0, 140, 100))  # a way out
    state = replace(world, entities={body.id: body, enemy_id: enemy}, regions={land.id: land}, world_time=DAY_WORLD_TIME)
    trace = run_scenario(state, ticks=TICKS, seed=SEED, observe=lambda s: None,
                         trace=lambda s: s.entities[body.id].navigation.movement_mode).trace
    return MovementMode.RETREAT in trace


@pytest.mark.parametrize("species", ["human", "goblin"])
def test_with_its_profile_it_leaves_and_without_it_stands(species):
    def picks(e):
        return species_of(e) == species and e.identity.properties.get("drive_profile_id")

    assert _left_the_fight(picks, with_ids=True)
    assert not _left_the_fight(picks, with_ids=False)  # control


def test_a_label_only_hero_leaves_with_its_rows_ids_and_stands_without_them():
    """TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE: `town_hero` is named by a label-only recipe."""
    def picks(e):
        return e.identity.properties.get("archetype_id") == "town_hero"

    assert _left_the_fight(picks, with_ids=True, world_id=HERO_WORLD)
    assert not _left_the_fight(picks, with_ids=False, world_id=HERO_WORLD)  # control
