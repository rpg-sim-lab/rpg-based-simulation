"""A body of high perception senses farther (TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES; Bible ch01).

Real kernel, default flags. A hostile that cannot act stands seven tiles from an idle body: inside the night sight of a person of perception 25
(8.1 tiles), outside that of its twin at 5 (6.5). Two kinds without night vision. Control: by day both see it and end alike.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, RegionState
from tests.helpers.clock import DAY_WORLD_TIME, NIGHT_WORLD_TIME
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

BODY, ENEMY = 1, 2
AT, ENEMY_AT = (10.0, 15.0), (17.0, 15.0)
TICKS = 12  # one ordinary brain turn of the body at least


def _person(eid: int, kind: str, pos, faction: Faction, readiness: float, perception: int = 5):
    body = (V2EntityBuilder(eid).kind(kind).location(*pos).identity(faction=faction, properties={"species_id": kind})
            .combat(hp=100, max_hp=100, alive=True, readiness=readiness).lifecycle(active=True).build())
    return replace(body, attributes=replace(body.attributes, perception=perception))


#: kind -> (its own side, the side of the human enemy): each body is put on the side hostile to the human it sees.
SIDES = {"human": (Faction.HERO_GUILD, Faction.MONSTER_HORDE), "orc": (Faction.MONSTER_HORDE, Faction.HERO_GUILD)}


def _scene(kind: str, perception: int, world_time: int) -> AuthoritativeState:
    own, other = SIDES[kind]
    bodies = [_person(BODY, kind, AT, own, 100.0, perception),
              _person(ENEMY, "human", ENEMY_AT, other, -1_000_000.0)]
    return AuthoritativeState(tick=1, seed=1, world_time=world_time, entities={b.id: b for b in bodies},
                              regions={"r1": RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)},
                              next_entity_id=ENEMY + 1, next_node_id=1000, terrain={(x, y): "plain" for x in range(30) for y in range(30)})


def _names_the_enemy(state: AuthoritativeState) -> bool:
    held = state.entities[BODY].task.held_intent
    return held is not None and ENEMY in held.subject.ids


def _end(kind: str, perception: int, world_time: int):
    """(where the body ends, whether it ever held an intent about the enemy)."""
    run = run_scenario(_scene(kind, perception, world_time), ticks=TICKS, seed=1, observe=lambda s: s.entities[BODY].navigation.position,
                       trace=_names_the_enemy)
    return run.observed, any(run.trace)


@pytest.mark.parametrize("kind", ["human", "orc"])
def test_at_night_the_keen_body_acts_on_an_enemy_its_twin_does_not_notice(kind: str):
    keen, twin = _end(kind, 25, NIGHT_WORLD_TIME), _end(kind, 5, NIGHT_WORLD_TIME)
    print(f"{kind} by night: keen {keen}; twin {twin}")
    assert keen[1] and not twin[1], (keen, twin)
    assert keen[0] != twin[0], (keen, twin)


@pytest.mark.parametrize("kind", ["human", "orc"])
def test_by_day_both_notice_it_and_end_alike(kind: str):
    keen, plain = _end(kind, 25, DAY_WORLD_TIME), _end(kind, 5, DAY_WORLD_TIME)
    print(f"{kind} by day: keen {keen}; plain {plain}")
    assert keen[1] and keen == plain, (keen, plain)
