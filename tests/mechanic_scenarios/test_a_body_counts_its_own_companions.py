"""A body that cannot win alone strikes with two companions beside it, and does not when they are not counted (TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT).

A small built world at midday, the real kernel and default flags. The holder and the attacker are of the same power band, so alone the holder judges a tie, which is
"cannot win". The holder starts with one report that the attacker killed one of its own (CONFLICT-03, defending one's own side: the holder may strike the attacker
when it judges it can win). The attacker is walled on three sides so that it stands where it was put. The control is the same scene with the own-company count switched off.
Run for a people (guards against a wolf) and for a pack animal (wolves against a person). The strike is read from the attacker's typed hit record,
tick by tick: a companion the holder asks for help may land a later one.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState, PersonalityComponent
from src.engine import power_judgement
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
# One band under the attacker alone and its equal with two companions: a tie is enough against the attacker of one's side, so only the company decides.
HOLDER_ATK = 4
# the holder's kind, the attacker's kind
SCENES = {"guards against a wolf": (PEOPLE, WOLF), "wolves against a person": (WOLF, PERSON)}


def _body(body_id: int, x: float, y: float, kind: tuple, atk: int = 18) -> EntityState:
    """Of ordinary bravery: the most careful wolf (0) wants a fight for its side too little to start one at a tie."""
    species, faction, archetype = kind
    return make_entity(body_id, kind=species, pos=(x, y), hp=60, max_hp=60, atk=atk, def_stat=0, readiness=100, attack_range=1,
                       personality=PersonalityComponent(bravery=0.5), properties={"faction_id": faction, "archetype_id": archetype})


def _world(holder_kind: tuple, attacker_kind: tuple) -> AuthoritativeState:
    holder = _body(HOLDER, 21.0, 0.0, holder_kind, HOLDER_ATK)
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=holder.navigation.position, first_tick=1, last_tick=1,
                          sense=DangerSense.SEEN, source_id=ATTACKER)
    holder = replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=(report,))))
    dead = _body(VICTIM, 19.0, 9.0, holder_kind)
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    company = [_body(i, x, 0.0, holder_kind, HOLDER_ATK) for i, x in ((FIRST_MATE, 22.0), (SECOND_MATE, 23.0))]
    return make_state(entities=[_body(ATTACKER, 19.0, 0.0, attacker_kind), dead, holder, *company], tick=1, seed=42, world_time=DAY_WORLD_TIME,
                      blocked_tiles=set(WALLS))


@contextmanager
def _own_company_off():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(power_judgement, "_own_company", lambda *args: 0)
        yield


def _struck_by(state: AuthoritativeState):
    return state.entities[ATTACKER].combat.last_attacker_id


@pytest.mark.parametrize("holder_kind, attacker_kind", SCENES.values(), ids=SCENES)
def test_a_body_strikes_with_its_companions_counted_and_not_without(holder_kind, attacker_kind):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        # Both arms are checked before the rule is switched off, so both read the rule as it is.
        judged = judge_power(state.entities[HOLDER], state.entities[ATTACKER], state)
        assert judged.own_company_count == 2
        assert judged.own_band == judged.perceived_band and judged.own_company_delta == 1, f"the attacker's equal with company, one band weaker alone: {judged}"
        return _struck_by(state) is None

    result = run_with_control(lambda: _world(holder_kind, attacker_kind), ticks=TICKS, observe=_struck_by, trace=_struck_by,
                              stage_treatment=lambda state: state, control_rule_off=_own_company_off, check_setup=check_setup)

    assert next(striker for striker in result.treatment.trace if striker is not None) == HOLDER, "with its companions counted the holder strikes"
    assert result.control.observed is None, "with its companions not counted nobody strikes the attacker"
