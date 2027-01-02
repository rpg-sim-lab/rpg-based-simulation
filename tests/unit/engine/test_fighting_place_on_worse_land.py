"""The four places a body does not need (bracketing, intercept, cover, regroup) are not taken up on land that harms it more than the ground it stands on (Bible ch04,
"The Price Of Land")."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, EntityState, GroupRecord, RegionState
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("unit")]

SUBJECT, ALLY, FOE, GROUP = 1, 2, 3, 100


def _body(eid: int, at: tuple, kind: str, group_id: int | None = None, **combat: object) -> EntityState:
    """A brave body of the hero side; the foe (id ``FOE``) is of the monster side."""
    role, faction = (EntityRole.MONSTER, Faction.MONSTER_HORDE) if eid == FOE else (EntityRole.HERO, Faction.HERO_GUILD)
    stats = {"hp": 100, "max_hp": 100, "atk": 30.0, "alive": True, "readiness": 100.0, "attack_range": 1, "tactical_role": "VANGUARD", **combat}
    body = V2EntityBuilder(eid).kind(kind).location(*at).identity(role=role, faction=faction, group_id=group_id).combat(**stats).lifecycle(active=True).build()
    brave = replace(body.identity.personality, bravery=1.0)
    return replace(body, identity=replace(body.identity, properties={"species_id": kind}, personality=brave))


def _foe(at: tuple, **combat: object) -> EntityState:
    return _body(FOE, at, "goblin", **{"hp": 60, "max_hp": 60, "atk": 1.0, **combat})


def _bracketing(kind: str) -> tuple:
    subject = choosing(_body(SUBJECT, (20.0, 31.0), kind, group_id=GROUP), FOE)
    ally = _body(ALLY, (19.0, 30.0), "human", group_id=GROUP)
    ally = replace(ally, task=replace(ally.task, payload={"action": "ATTACK", "target_id": FOE}))
    group = GroupRecord(id=GROUP, leader_id=ALLY, member_ids={SUBJECT, ALLY}, anchor=(19.0, 30.0), roles={SUBJECT: "VANGUARD"})
    return (subject, ally, _foe((20.0, 30.0))), {GROUP: group}, {}, (21.0, 30.0)


def _intercepting(kind: str) -> tuple:
    subject = choosing(_body(SUBJECT, (20.0, 35.0), kind), FOE)
    foe = _foe((20.0, 30.0))
    foe = replace(foe, navigation=replace(foe.navigation, target=(30.0, 30.0)))
    return (subject, foe), {}, {}, (22.0, 30.0)


def _cover(kind: str) -> tuple:
    subject = choosing(_body(SUBJECT, (21.0, 30.0), kind, tactical_role="SKIRMISHER"), FOE)
    return (subject, _foe((21.0, 33.0), attack_range=3)), {}, {(21, 31): "WALL"}, (20.0, 30.0)


def _regroup(kind: str) -> tuple:
    subject = _body(SUBJECT, (20.0, 30.0), kind, group_id=GROUP)
    group = GroupRecord(id=GROUP, leader_id=SUBJECT, member_ids={SUBJECT}, anchor=(40.0, 30.0))
    return (subject,), {GROUP: group}, {}, (40.0, 30.0)


# reason, scene, the columns of the harmful land when only the place lies on it
PLACES = [("BRACKETING", _bracketing, (21, 80)), ("INTERCEPTING", _intercepting, (22, 80)), ("SEEK_COVER", _cover, (0, 20)), ("REGROUP", _regroup, (30, 80))]


def _decide(scene: Callable[[str], tuple], kind: str, harmful: tuple) -> tuple:
    bodies, groups, terrain, place = scene(kind)
    low, high = harmful
    land = RegionState(id="wild", name="wild", bounds=(low, 0, high, 80), hazard_level=2.0, hazard_kind="NATURAL_TERRAIN")
    ground = RegionState(id="ground", name="ground", bounds=(0, 0, 80, 80))  # the map; the harmful land lies in it
    regions = {"wild": land, "ground": ground}
    state = AuthoritativeState(tick=1, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in bodies}, groups=groups, terrain=terrain, regions=regions)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, state.entities[SUBJECT])
    payload = (update.task.payload_set if update.task is not None else None) or {}
    return payload.get("reason"), payload.get("target_position"), place


@pytest.mark.parametrize("reason, scene, beyond", PLACES)
def test_a_place_on_harmful_land_is_not_taken_from_harmless_ground(reason: str, scene: Callable[[str], tuple], beyond: tuple) -> None:
    """The place alone lies on the harmful land."""
    decided, target, place = _decide(scene, "human", beyond)

    assert target != place, (decided, target)


@pytest.mark.parametrize("reason, scene, beyond", PLACES)
def test_a_place_on_land_that_harms_no_more_than_the_ground_underfoot_is_taken(reason: str, scene: Callable[[str], tuple], beyond: tuple) -> None:
    """The whole map is the harmful land."""
    decided, target, place = _decide(scene, "human", (0, 80))

    assert (decided, target) == (reason, place)


@pytest.mark.parametrize("reason, scene, beyond", PLACES)
def test_a_body_that_endures_the_land_takes_the_place(reason: str, scene: Callable[[str], tuple], beyond: tuple) -> None:
    """The goblin's species row takes none of this land."""
    decided, target, place = _decide(scene, "goblin", beyond)

    assert (decided, target) == (reason, place)


def test_harmless_cover_beside_the_harmful_one_is_taken() -> None:
    """(20, 30) is as near and the first found; (21, 29) is out of the enemy's sight too, and harmless."""
    decided, target, _ = _decide(_cover, "human", (0, 20))

    assert (decided, target) == ("SEEK_COVER", (21.0, 29.0))


@pytest.mark.parametrize("harm_from, closes_up", [(27, True), (21, False)])
def test_a_member_closes_up_when_it_stops_before_the_harmful_land(harm_from: int, closes_up: bool) -> None:
    """The anchor is 7 tiles off and lies on the harmful land both times; the walk ends 5 tiles from it, at x 22."""
    def scene(kind: str) -> tuple:
        bodies, _, terrain, _ = _regroup(kind)
        group = GroupRecord(id=GROUP, leader_id=SUBJECT, member_ids={SUBJECT}, anchor=(27.0, 30.0), cohesion_radius=5.0)
        return bodies, {GROUP: group}, terrain, group.anchor

    assert (_decide(scene, "human", (harm_from, 80))[0] == "REGROUP") is closes_up
