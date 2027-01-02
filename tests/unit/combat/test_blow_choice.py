"""The one choice of a blow (``src/engine/blow_choice.py``): the most damage against this defence, ready when the swing lands, within the blow's own reach (TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST)."""
import dataclasses
import re
from pathlib import Path

import pytest

import src.content.skills as skills
from src.core.enums import ReasonCode
from src.core.skills import SkillCategory
from src.core.state import RegionState
from src.engine.blow_choice import choose_blow, hardest_blow, known_blows
from src.engine.domain.skill_actions import SkillActions
from src.engine.legality import LegalityServiceV2
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.starvation import STARVATION
from src.engine.tactical_hold import held_swing_update, swing_target_left
from tests.helpers.entities import make_entity, make_state
from tests.helpers.swing import landed

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

TICK = 100
ME, FOE = 1, 2


def _me(*learned, atk=12, reach=1, readiness=100.0, hunger=0.0, sleep_debt=0.0, speed=10.0, rests=None, stamina=50.0):
    me = make_entity(ME, kind="human", pos=(0.0, 0.0), atk=atk, attack_range=reach, readiness=readiness, hunger=hunger, sleep_debt=sleep_debt, intelligence=5, hp=100, max_hp=100,
                     properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})
    identity = dataclasses.replace(me.identity, learned_skills=frozenset(learned), cooldowns=dict(rests or {}))
    return dataclasses.replace(me, identity=identity, stamina=dataclasses.replace(me.stamina, current=stamina), combat=dataclasses.replace(me.combat, readiness_speed=speed))


def _foe(distance=1, defence=4):
    return make_entity(FOE, kind="goblin", pos=(float(distance), 0.0), atk=5, def_stat=defence, attack_range=1, hp=100, max_hp=100,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})


def _state(me, foe):
    return make_state(entities=[me, foe], tick=TICK, seed=1, world_time=1200)


def _picked(me, foe):
    """The skill id of the chosen blow, "plain" for the plain blow, None for no blow."""
    blow = choose_blow(_state(me, foe), me, foe)
    return None if blow is None else "plain" if blow.skill is None else blow.skill.id


def _with_range(monkeypatch, skill_id, reach):
    """The shipped rows with one skill's range changed, as every reader of the catalog sees them."""
    rows = dict(skills._rows(None))
    rows[skill_id] = dataclasses.replace(rows[skill_id], range=reach)
    monkeypatch.setattr(skills, "_rows", lambda catalog: rows)


# Fireball is (8 + 5 x 0.5) x 2 = 21 against the magic defence 3.5 -> 15 damage, whatever the attack. Power Strike against 4: attack 12 -> 18 -> 12; attack 14 -> 21 -> 14; attack 15 -> 22.5 -> 16
@pytest.mark.parametrize("atk, expected", [(12, "fireball"), (14, "fireball"), (15, "power_strike")])
def test_the_skill_that_does_most_damage_wins_on_either_side_of_the_crossing_point(atk, expected):
    assert _picked(_me("power_strike", "fireball", atk=atk), _foe()) == expected


def test_the_plain_blow_wins_when_no_skill_does_more():
    assert _picked(_me("power_strike", "HEAVY_STRIKE"), _foe(defence=1000)) == "plain"


def test_a_body_without_a_blow_skill_gets_its_plain_blow():
    assert _picked(_me("swift_reflexes"), _foe()) == "plain"


HUNGRY, SLEEPY = {"hunger": STARVATION.weakened_line}, {"sleep_debt": SLEEP_DEBT.weakened_line + 1.0}


@pytest.mark.parametrize("state_of_body, speed, ticks", [({}, 10.0, 5), ({}, 7.0, 8), (HUNGRY, 10.0, 10), (SLEEPY, 10.0, 10), ({**HUNGRY, **SLEEPY}, 10.0, 10)])
def test_the_held_swing_is_a_skill_that_will_have_rested_when_it_lands(state_of_body, speed, ticks):
    lands = TICK + ticks  # half the readiness is missing; hunger and lost sleep each halve the recovery and do not add up
    foe = _foe()
    for rest, action in ((lands, "SKILL"), (lands + 1, "ATTACK")):
        me = _me("power_strike", readiness=50.0, speed=speed, **state_of_body, rests={"power_strike": rest})
        state = _state(me, foe)
        held = held_swing_update(state, me, foe, None, choose_blow(state, me, foe).order())
        assert held.task.payload_set["action"] == action, (rest, lands)
        assert held.task.payload_set.get("skill_id") == ("power_strike" if action == "SKILL" else None)
        assert held.task.payload_set["reason"] == "HOLD_BETWEEN_BLOWS"


def test_stamina_lost_during_the_hold_costs_one_refusal_and_the_next_choice_is_the_plain_blow():
    me, foe = _me("power_strike", stamina=0.0), _foe()
    refused = SkillActions.execute_skill(me, {"skill_id": "power_strike", "target_id": FOE}, TICK, context=_state(me, foe))
    assert refused[ME].navigation.failure_reason == ReasonCode.ACTION_EXHAUSTION and refused[ME].readiness_delta == -10.0
    assert _picked(me, foe) == "plain"


@pytest.mark.parametrize("distance, expected", [(1, "power_strike"), (2, "power_strike"), (3, None)])
def test_a_skill_of_reach_two_counts_for_a_body_of_reach_one_and_legality_agrees(monkeypatch, distance, expected):
    _with_range(monkeypatch, "power_strike", 2)
    me, foe = _me("power_strike"), _foe(distance)
    state = _state(me, foe)
    assert _picked(me, foe) == expected
    assert LegalityServiceV2.verify_attack_legality(me, foe, state, reach=2)[0] is (distance <= 2)
    assert LegalityServiceV2.verify_attack_legality(me, foe, state)[0] is (distance == 1)  # never a plain blow at 2
    struck = landed(SkillActions.execute_skill(me, {"skill_id": "power_strike", "target_id": FOE}, TICK, context=state), state)
    assert (FOE in struck) is (distance <= 2)


def test_a_skill_of_reach_one_leaves_an_archer_its_plain_blow_at_three():
    me, foe = _me("power_strike", reach=4), _foe(3)
    state = _state(me, foe)
    assert _picked(me, foe) == "plain"
    assert LegalityServiceV2.verify_attack_legality(me, foe, state)[0]
    assert not LegalityServiceV2.verify_attack_legality(me, foe, state, reach=1)[0]


@pytest.mark.parametrize("weather, at_two", [("CLEAR", "power_strike"), ("STORM", None)])
def test_weather_shortens_a_skills_reach_but_never_takes_a_neighbour_out_of_it(monkeypatch, weather, at_two):
    _with_range(monkeypatch, "power_strike", 2)
    region = RegionState("field", "Field", (-20, -20, 20, 20), weather=weather)
    for distance, expected in ((1, "power_strike"), (2, at_two)):
        me, foe = _me("power_strike"), _foe(distance)
        state = dataclasses.replace(_state(me, foe), regions={"field": region})
        blow = choose_blow(state, me, foe)
        assert (blow.skill.id if blow else None) == expected, distance
        assert LegalityServiceV2.verify_attack_legality(me, foe, state, reach=2)[0] is (expected is not None)


def test_a_held_skill_of_reach_two_ends_when_the_target_steps_to_three(monkeypatch):
    _with_range(monkeypatch, "power_strike", 2)
    payload = {"action": "SKILL", "skill_id": "power_strike", "target_id": FOE, "outcome": "FAILURE", "reason": ReasonCode.INSUFFICIENT_READINESS.value}
    me = _me("power_strike", readiness=50.0)
    me = dataclasses.replace(me, task=dataclasses.replace(me.task, work_kind="ENTITY_ACT", payload=payload))
    assert [swing_target_left(_state(me, _foe(distance)), me) for distance in (2, 3)] == [False, True]


def _believed(physical, magical):
    return {SkillCategory.PHYSICAL: physical, SkillCategory.MAGICAL: magical}


def test_a_believed_defence_gives_another_answer_and_reads_no_body():
    blows = known_blows(_me("power_strike", "fireball", atk=12))
    assert hardest_blow(blows, _believed(4, 3.5)).skill.id == "fireball"
    assert hardest_blow(blows, _believed(1000, 1000)).skill is None
    assert hardest_blow([], _believed(4, 3.5)) is None


def test_no_other_code_sorts_skills_by_power():
    sorting = sorted(str(path) for path in Path("src").rglob("*.py") if re.search(r"key=lambda[^\n]*\.power\b", path.read_text(encoding="utf-8")))
    assert not sorting
