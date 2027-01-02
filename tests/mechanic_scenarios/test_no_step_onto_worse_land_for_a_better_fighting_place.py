"""Real-kernel scene: a body does not take up a fighting place it does not need on land that harms it more (Bible ch04, "The Price Of Land").

Two bodies of one group fight one enemy that stands on harmless ground. The bracketing place, on the far side of the enemy from the ally, lies on harmful natural land.
A human strikes from where it stands and never sets foot there; a goblin, which endures that land, takes the place.
"""
from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace

import pytest

from src.content.body_states import with_body_states
from src.content_semantics.land_hazard import hazard_rate
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, EntityState, GroupRecord, RegionState
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import run_with_control

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("mechanic_scenario")]

SUBJECT, ALLY, FOE, GROUP = 1, 2, 3, 100
SUBJECT_AT, ALLY_AT, FOE_AT = (20.0, 31.0), (19.0, 30.0), (20.0, 30.0)
BRACKET_AT = (21.0, 30.0)
EDGE = 21  # the first column of the wild
LEVEL = 2.0


@pytest.fixture(autouse=True)
def _quiet_logs() -> Iterator[None]:
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _body(eid: int, at: tuple, kind: str, group_id: int | None = None, **combat: object) -> EntityState:
    """A brave body of the hero side; the foe (id ``FOE``) is of the monster side."""
    role, faction = (EntityRole.MONSTER, Faction.MONSTER_HORDE) if eid == FOE else (EntityRole.HERO, Faction.HERO_GUILD)
    stats = {"hp": 100, "max_hp": 100, "atk": 30.0, "alive": True, "readiness": 100.0, "attack_range": 1, "tactical_role": "VANGUARD", **combat}
    body = V2EntityBuilder(eid).kind(kind).location(*at).identity(role=role, faction=faction, group_id=group_id).combat(**stats).lifecycle(active=True).build()
    brave = replace(body.identity.personality, bravery=1.0)  # it stands and fights
    return with_body_states(replace(body, identity=replace(body.identity, properties={"species_id": kind}, personality=brave),
                                    biological=replace(body.biological, sleep_debt=0.0, hunger=0.0)))


def _fight(kind: str, level: float) -> AuthoritativeState:
    subject = choosing(_body(SUBJECT, SUBJECT_AT, kind, GROUP), FOE)
    ally = choosing(_body(ALLY, ALLY_AT, "human", GROUP), FOE)
    ally = replace(ally, task=replace(ally.task, payload={"action": "ATTACK", "target_id": FOE}))
    foe = _body(FOE, FOE_AT, "goblin", hp=60, max_hp=60, atk=1.0)  # weak enough for a human to stand and strike
    regions = {
        "near": RegionState(id="near", name="near", bounds=(0, 0, EDGE - 1, 80)),
        "wild": RegionState(id="wild", name="wild", bounds=(EDGE, 0, 80, 80), hazard_level=level, hazard_kind="NATURAL_TERRAIN" if level else None),
    }
    group = GroupRecord(id=GROUP, leader_id=ALLY, member_ids={SUBJECT, ALLY}, anchor=ALLY_AT, roles={SUBJECT: "VANGUARD"})
    return AuthoritativeState(tick=1, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in (subject, ally, foe)},
                              groups={GROUP: group}, regions=regions, next_entity_id=4)


def _row(state: AuthoritativeState) -> tuple:
    """Where the subject is, where it is walking and why."""
    body = state.entities[SUBJECT]
    return body.navigation.position, body.navigation.target, body.task.payload.get("reason")


@pytest.mark.parametrize("kind, harmed", [("human", True), ("goblin", False)])
def test_only_a_body_the_land_harms_leaves_the_bracketing_place_alone(kind: str, harmed: bool) -> None:
    """Control: the same ground where the land takes nothing, and the place is taken."""
    def setup(state: AuthoritativeState, arm: str) -> bool:
        takes = hazard_rate(state.regions["wild"], state.entities[SUBJECT]) > 0.0
        assert takes is (harmed and arm == "treatment") and hazard_rate(state.regions["near"], state.entities[SUBJECT]) == 0.0
        return state.entities[SUBJECT].navigation.position == SUBJECT_AT

    run = run_with_control(lambda: _fight(kind, 0.0), ticks=12, observe=_row, trace=_row, check_setup=setup,
                           stage_treatment=lambda _s: _fight(kind, LEVEL), stage_control=lambda _s: _fight(kind, 0.0))

    assert any(row[1] == BRACKET_AT and row[2] == "BRACKETING" for row in run.control.trace), f"the place is offered: {run.control.trace}"
    taken = any(row[1] == BRACKET_AT or row[0][0] >= EDGE for row in run.treatment.trace)
    assert taken is not harmed, f"{run.treatment.trace}"
