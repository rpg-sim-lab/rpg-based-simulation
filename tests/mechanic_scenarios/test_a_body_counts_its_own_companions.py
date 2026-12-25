"""A body that cannot win alone strikes with two companions beside it, and does not with one (TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT).

A small built world at midday, the real kernel and default flags. The holder and the attacker are of the same power band, so alone the holder judges a tie, which is
"cannot win". The holder starts with one report that the attacker killed one of its own (CONFLICT-03, defending one's own side: the holder may strike the attacker
when it judges it can win). The attacker is walled on three sides so that it stands where it was put. The control differs only in one companion fewer.
Run for a people (guards against a wolf) and for a pack animal (wolves against a person). The strike is read from the attacker's typed hit record at the end.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState
from src.engine.power_judgement import judge_power
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
ATTACKER, VICTIM, HOLDER, FIRST_MATE, SECOND_MATE = 1, 2, 3, 4, 5
WALLS = {(18.0, 0.0), (19.0, 1.0), (19.0, -1.0)}

PEOPLE = ("human", "town_council", "frontier_guard")
PERSON = ("human", "town_council", "village_worker")
WOLF = ("wolf", "wild_beast_pack", "hungry_wolf")
# the holder's kind, the attacker's kind
SCENES = {"guards against a wolf": (PEOPLE, WOLF), "wolves against a person": (WOLF, PERSON)}


def _body(body_id: int, x: float, y: float, kind: tuple) -> EntityState:
    species, faction, archetype = kind
    return make_entity(body_id, kind=species, pos=(x, y), hp=60, max_hp=60, atk=18, def_stat=0, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world(holder_kind: tuple, attacker_kind: tuple, mates: int) -> AuthoritativeState:
    holder = _body(HOLDER, 21.0, 0.0, holder_kind)
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=holder.navigation.position, first_tick=1, last_tick=1,
                          sense=DangerSense.SEEN, source_id=ATTACKER)
    holder = replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=(report,))))
    dead = _body(VICTIM, 19.0, 9.0, holder_kind)
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    company = [_body(i, x, 0.0, holder_kind) for i, x in ((FIRST_MATE, 22.0), (SECOND_MATE, 23.0))[:mates]]
    return make_state(entities=[_body(ATTACKER, 19.0, 0.0, attacker_kind), dead, holder, *company], tick=1, seed=42, world_time=DAY_WORLD_TIME,
                      blocked_tiles=set(WALLS))


def _struck_by(state: AuthoritativeState):
    return state.entities[ATTACKER].combat.last_attacker_id


@pytest.mark.parametrize("holder_kind, attacker_kind", SCENES.values(), ids=SCENES)
def test_a_body_strikes_with_two_companions_and_not_with_one(holder_kind, attacker_kind):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        judged = judge_power(state.entities[HOLDER], state.entities[ATTACKER], state)
        assert judged.own_company_count == (2 if arm == "treatment" else 1)
        assert judged.can_overcome is (arm == "treatment"), judged
        return _struck_by(state) is None

    result = run_with_control(lambda: _world(holder_kind, attacker_kind, 2), ticks=TICKS, observe=_struck_by,
                              stage_treatment=lambda state: state, stage_control=lambda state: _world(holder_kind, attacker_kind, 1), check_setup=check_setup)

    assert result.treatment.observed == HOLDER, "with two companions it strikes"
    assert result.control.observed is None, "one companion too few: nobody strikes the attacker"
