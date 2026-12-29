"""Two companions standing near the enemy count for the holder, though they are far from it (TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO).

A small built world at midday, the real kernel and default flags, built like the scene of the own companions. The holder stands two tiles from the
attacker on its open side; its two companions stand on the attacker's other side, 4 and 5 tiles from the attacker and more than 4 from the holder, walled so that they stay there. Holder and
attacker are of the same power band, so alone the holder judges a tie. The control is the same scene with the second distance left out of the nearness test.
Run for a people (guards against a wolf) and for a pack animal (wolves against a person). The strike is read from the attacker's typed hit record, tick by tick.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.content.power_settings import power_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState, PersonalityComponent
from src.engine import power_judgement
from src.engine.power_judgement import judge_power
from src.engine.tile_distance import manhattan_tile_distance
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
ATTACKER, VICTIM, HOLDER, FIRST_MATE, SECOND_MATE = 1, 2, 3, 4, 5
MATES = ((FIRST_MATE, 15.0), (SECOND_MATE, 14.0))
# three sides of the attacker (19, 0), and every side of the two companions at (14, 0) and (15, 0)
WALLS = {(18.0, 0.0), (19.0, 1.0), (19.0, -1.0), (13.0, 0.0), (16.0, 0.0), (14.0, 1.0), (14.0, -1.0), (15.0, 1.0), (15.0, -1.0)}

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
    company = [_body(i, x, 0.0, holder_kind, HOLDER_ATK) for i, x in MATES]
    return make_state(entities=[_body(ATTACKER, 19.0, 0.0, attacker_kind), dead, holder, *company], tick=1, seed=42, world_time=DAY_WORLD_TIME,
                      blocked_tiles=set(WALLS))


@contextmanager
def _second_distance_off():
    # The nearness test itself, not the setting: the decision layer hands its own settings to the judgement.
    def near_the_friend_only(body, friend, _enemy, rules):
        return manhattan_tile_distance(body.navigation.position, friend.navigation.position) <= rules.company_radius_tiles

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(power_judgement, "_near_enough", near_the_friend_only)
        yield


def _struck_by(state: AuthoritativeState):
    return state.entities[ATTACKER].combat.last_attacker_id


def _strikers(state: AuthoritativeState) -> tuple:
    """Who last struck the attacker, and who last struck the holder."""
    return _struck_by(state), state.entities[HOLDER].combat.last_attacker_id


def _apart(state: AuthoritativeState, one: int, two: int) -> int:
    return manhattan_tile_distance(state.entities[one].navigation.position, state.entities[two].navigation.position)


@pytest.mark.parametrize("holder_kind, attacker_kind", SCENES.values(), ids=SCENES)
def test_a_body_strikes_with_companions_on_the_far_side_of_the_enemy(holder_kind, attacker_kind):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        # Both arms are checked before the rule is switched off, so both read the rule as it is.
        for mate, _x in MATES:
            assert _apart(state, mate, HOLDER) > power_settings().company_radius_tiles
            assert _apart(state, mate, ATTACKER) <= power_settings().company_enemy_radius_tiles
        judged = judge_power(state.entities[HOLDER], state.entities[ATTACKER], state)
        assert judged.own_company_count == 2, judged
        assert judged.own_band == judged.perceived_band and judged.own_company_delta == 1, f"the attacker's equal with company, one band weaker alone: {judged}"
        return _struck_by(state) is None

    result = run_with_control(lambda: _world(holder_kind, attacker_kind), ticks=TICKS, observe=_struck_by, trace=_strikers,
                              stage_treatment=lambda state: state, control_rule_off=_second_distance_off, check_setup=check_setup)

    assert next(pair for pair in result.treatment.trace if pair != (None, None)) == (HOLDER, None), "with its far companions counted the holder strikes first"
    in_order = list(dict.fromkeys(result.control.trace))
    assert result.control.observed is None, f"with the second distance off nobody strikes the attacker; strikes in order: {in_order}"
