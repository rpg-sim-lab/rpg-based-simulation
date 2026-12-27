"""The defence strike answers engaged and closing foes only, and a last blow that would kill takes the chance to win away
(TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA; the designer's pinned rows 1 to 9).

Scene of ``test_flight_weighs_free_swing``: merchant 37 (bravery .108, full stamina) beside raider 24, which the merchant judges the weaker.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.resolver import EntityArchetypeResolver
from src.core.fight import FightOpponent, FightRecord
from src.core.state import RegionState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import comparison_row, decide
from src.engine.behavior_consumers import get_catalog
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.power_judgement import judge_power
from src.engine.tactical import TacticalDecisionSystem
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from tests.helpers.entities import make_state
from tests.unit.tactical.test_flight_weighs_free_swing import HUNTER, _equalise, _scene

SECOND = 25
ORC, SHOPKEEPER = 1, 2
THREE_OFF = (30.0, 27.0)


def _compared(state, me):
    """(winner, bid by action, the reading) of one comparison."""
    reading = read_danger(me, state)
    row = comparison_row(me.id, state.tick, decide(me, state, reading))
    return row["winner"], {p["action"]: p["bid"] for p in row["proposals"]}, reading


def _put(state, *bodies):
    object.__setattr__(state, "entities", {**state.entities, **{body.id: body for body in bodies}})


def _idle(hp):
    """The raider adjacent, no blow landed and no fight chosen."""
    state, m = _scene(hp=hp, attacker=None)
    m = replace(m, combat=replace(m.combat, last_attacker_id=None, last_hit_tick=None, last_hit_damage=None, last_hit_attackers=(), last_hit_damages=()))
    _put(state, m)
    return state, m


def test_the_scene_is_the_pinned_one():
    state, m = _scene(hp=5)
    assert m.identity.personality.bravery == pytest.approx(0.108, abs=0.001)
    assert read_danger(m, state).threats[0].band_gap > 0


@pytest.mark.parametrize("hunter_at", [(30.0, 29.0), THREE_OFF], ids=["adjacent", "three_off"])
def test_row_1_one_blow_from_death_an_evasive_body_flees_the_weaker_attacker(hunter_at):
    winner, bids, _ = _compared(*_scene(hp=5, damage=17, style=2, hunter_at=hunter_at))
    assert winner == "FLEE"
    # STRIKE is its share of the danger, strike weight over caution: the merchant now carries its row's profile ids, so safety 0.9 raises caution 0.8 to 1.16.
    assert (bids["FLEE"], bids["STRIKE"]) == (pytest.approx(180.0), pytest.approx(15.98, abs=0.5))


def test_row_2_with_no_chance_to_get_away_it_strikes():
    winner, bids, _ = _compared(*_scene(hp=5, damage=17))
    assert winner == "STRIKE"
    assert (bids["FLEE"], bids["STRIKE"]) == (pytest.approx(0.0), pytest.approx(180.0))


@pytest.mark.parametrize("hp, expected", [(17, "FLEE"), (18, "STRIKE")], ids=["blow_equals_hp", "one_more_hp"])
def test_row_3_the_boundary_is_a_blow_equal_to_the_hp_left(hp, expected):
    winner, _, _ = _compared(*_scene(hp=hp, damage=17, hunter_at=THREE_OFF))
    assert winner == expected


def test_row_4_a_second_weaker_attacker_is_not_struck_either():
    state, m = _scene(hp=5, damage=17, style=2)
    second = replace(state.entities[HUNTER], id=SECOND, navigation=replace(state.entities[HUNTER].navigation, position=(29.0, 30.0)))
    m = replace(m, combat=replace(m.combat, last_hit_attackers=(HUNTER, SECOND), last_hit_damages=(12, 5)))
    _put(state, m, second)
    winner, _, reading = _compared(state, m)
    assert {t.body.id for t in reading.threats} == {HUNTER, SECOND}
    assert winner == "FLEE"


@pytest.mark.parametrize("hits, expected", [(4, "FLEE"), (5, "STRIKE")])
def test_row_5_it_turns_once_the_counted_hits_leave_no_chance_to_get_away(hits, expected):
    state, m = _scene(hp=5, damage=17, style=2)
    level = m.identity.evolution_level
    record = FightRecord((FightOpponent(HUNTER, level, None, hits_since_fleeing=hits),), started_tick=state.tick, last_blow_tick=state.tick, own_level=level, own_band=None)
    m = replace(m, combat=replace(m.combat, fight_record=record))
    _put(state, m)
    winner, _, _ = _compared(state, m)
    assert winner == expected


def test_row_6_an_idle_weaker_raider_beside_a_dying_body_is_kept_away_from_and_not_struck():
    winner, bids, _ = _compared(*_idle(1))
    assert winner == "KEEP_AWAY" and "STRIKE" not in bids
    assert bids["KEEP_AWAY"] == pytest.approx(32.42, abs=0.5)


def test_row_7_unhurt_beside_the_same_raider_it_carries_on():
    winner, bids, reading = _compared(*_idle(300))
    assert reading.total == pytest.approx(7.5)
    assert winner is None and "STRIKE" not in bids


def test_row_8_a_body_that_chose_the_equal_idle_foe_beside_it_strikes():
    state, m = _idle(300)
    state, m = _equalise(state, m, state.entities[HUNTER], worn=False)
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(HUNTER), target_entity_id=HUNTER, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=60.0, objectives=[objective], active_objective_id="step")
    m = replace(m, strategic=replace(m.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))
    _put(state, m)
    decision = decide(m, state, read_danger(m, state))
    assert decision.choice.winner.proposal.action.value == "STRIKE" and decision.target.id == HUNTER


@pytest.mark.parametrize("act", ["steps_closer", "lands_a_blow"])
def test_row_9_the_defence_strike_is_offered_again_once_the_raider_acts(act):
    state, m = _idle(1)
    if act == "steps_closer":
        raider = state.entities[HUNTER]
        _put(state, replace(raider, navigation=replace(raider.navigation, last_position=(30.0, 28.0), last_moved_tick=state.tick - 1)))
    else:
        m = replace(m, combat=replace(m.combat, last_attacker_id=HUNTER, last_hit_tick=state.tick, last_hit_damage=1, last_hit_attackers=(HUNTER,), last_hit_damages=(1,)))
        _put(state, m)
    _, bids, _ = _compared(state, m)
    assert "STRIKE" in bids


def _built(i, kind, at):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(get_catalog()).resolve(kind))
    return ArchetypeEntityFactory().build_entity(i, contract, EntitySpawnContext(position=at), 42)


def test_a_healthy_orc_beside_the_shopkeeper_it_attacked_goes_on_striking_and_does_not_retreat():
    """TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN: the q348 pair, with their catalog numbers."""
    orc, keeper = _built(ORC, "orc_brute", (18.0, 25.0)), _built(SHOPKEEPER, "village_worker", (19.0, 25.0))
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(SHOPKEEPER), target_entity_id=SHOPKEEPER, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=60.0, objectives=[objective], active_objective_id="step")
    orc = replace(orc, strategic=replace(orc.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"),
                  combat=replace(orc.combat, readiness=100.0))
    keeper = replace(keeper, combat=replace(keeper.combat, hp=keeper.combat.max_hp - 10, last_attacker_id=ORC, last_hit_tick=1, last_hit_damage=10,
                                            last_hit_attackers=(ORC,), last_hit_damages=(10,)))
    state = make_state(entities=[orc, keeper], tick=2, seed=42, world_time=1200)
    state = replace(state, regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    assert orc.combat.hp == orc.combat.max_hp and judge_power(orc, keeper, state).can_overcome, "setup: healthy and able to win"

    decision = decide(orc, state, read_danger(orc, state))
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, orc).task.payload_set

    assert decision.answers.chance_to_get_away > 0.0, "setup: it has a way out"
    assert decision.choice.winner.proposal.action.value == "STRIKE" and decision.target.id == SHOPKEEPER
    assert payload["action"] == "ATTACK" and payload["target_id"] == SHOPKEEPER
    assert payload.get("reason") not in MovementCandidateSelector.FLIGHT_REASONS
