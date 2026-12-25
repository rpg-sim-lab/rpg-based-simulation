"""SURV-07 on one scale: the retreat goal bids what flight bids (the brain's own winning flight bid, ch04), so a wounded subject under an engaged hostile it can get away from
outbids the starving pull. A watching, adjacent, non-attacking hostile adds nothing over that, so a starving subject beside one eats."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import CombatRetreatScorer
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import RegionState, TaskComponent
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import flee_bid
from src.engine.need_pull import ESCALATION_AMPLITUDE, retreat_pull
from src.engine.tactical_destinations import retreat_destination
from tests.helpers.scenario import compile_world

MERCHANT, HUNTER = 37, 45
MAX_HP = 85


def _scene(hp, acting, hunger=100.0, with_hunter=True):
    """Real frontier_living_world seed-42 merchant 37 beside predator_hunter 45 (adjacent); the hunter attacks the merchant when `acting`, else has no task."""
    state = compile_world("frontier_living_world", 42)
    m, h = state.entities[MERCHANT], state.entities[HUNTER]
    m = replace(m, navigation=replace(m.navigation, position=(41.0, 31.0), movement_mode=MovementMode.REGROUP), combat=replace(m.combat, hp=hp, max_hp=MAX_HP),
                biological=replace(m.biological, hunger=hunger, sleep_debt=0.0))
    m = replace(m, identity=replace(m.identity, personality=replace(m.identity.personality, bravery=0.0)))
    h = replace(h, navigation=replace(h.navigation, position=(41.0, 30.0)))
    if acting:
        h = replace(h, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": MERCHANT}))
    if acting is True:  # PERC-02b (divergence 2.211): acting is observable, so the hunter has landed a blow on the merchant this tick; acting="task" is the task alone
        m = replace(m, combat=replace(m.combat, last_attacker_id=HUNTER, last_hit_attackers=(HUNTER,), last_hit_tick=state.tick))
    object.__setattr__(state, "entities", {MERCHANT: m, HUNTER: h} if with_hunter else {MERCHANT: m})
    return state, m


def _retreat(hp, acting, **kw):
    state, m = _scene(hp, acting, **kw)
    return CombatRetreatScorer().score(m, state).utility


WAY_OUT = "fixture_way_out"


def _wounded_under_a_blow(share):
    """hp 10 of 85, struck this tick by the adjacent hunter for ``share``, with a home region away from it to flee to."""
    state, m = _scene(10, acting=True)
    m = replace(m, combat=replace(m.combat, last_hit_damages=(share,), last_hit_damage=share), strategic=replace(m.strategic, home_region_id=WAY_OUT))
    region = RegionState(id=WAY_OUT, name="Fixture way out", bounds=(40, 37, 42, 39), kind="WILDERNESS")
    state = replace(state, regions={**state.regions, WAY_OUT: region}, entities={**state.entities, MERCHANT: m})
    hunter = state.entities[HUNTER]
    assert retreat_destination(state, m, [hunter], purpose_of(m, None, MovementMode.RETREAT)) is not None, "setup: a way out"
    return state, m


def test_the_retreat_goal_bids_what_flight_bids_and_outbids_the_starving_pull():
    from src.engine.need_pull import hunger_pull
    from src.engine.starvation import STARVING_LINE

    starving_pull = hunger_pull(100.0, 100.0, 0.0, 0.0)
    assert STARVING_LINE == 95.0 and starving_pull == 160.0
    state, m = _wounded_under_a_blow(1)
    utility = CombatRetreatScorer().score(m, state).utility
    assert utility == flee_bid(m, state, read_danger(m, state))
    assert utility > starving_pull


def test_a_felt_blow_that_would_kill_leaves_no_retreat_to_bid():
    """Control: the same scene with the last blow as large as the hp left; leaving would only take it again."""
    state, m = _wounded_under_a_blow(10)
    assert CombatRetreatScorer().score(m, state).utility == 0.0


def test_a_hostile_whose_task_names_the_merchant_but_has_not_hit_it_adds_no_escalation():
    """PERC-02b changed expectation: the old acting hunter built by its ATTACK task alone is not an act; the retreat stays at its non-acting value."""
    assert _retreat(hp=10, acting="task") == _retreat(hp=10, acting=False)


def test_the_same_scene_with_a_hostile_that_does_not_act_stays_under_the_old_ceiling():
    assert _retreat(hp=10, acting=False) <= 150.0  # the row 83 pin's scene: an adjacent hunter with no task adds no escalation


def test_no_escalation_while_the_wound_is_below_its_onset():
    hp = 60  # damage fraction 0.29 (< 0.6): the subject still flees by the raw score if panicking, but the wound adds nothing
    state, m = _scene(hp, acting=True)
    assert CombatRetreatScorer().score(m, state).utility == _retreat(hp, acting=False)


def test_with_no_hostile_in_view_nothing_is_added():
    hp = 10
    assert _retreat(hp, acting=True, with_hunter=False) == _retreat(hp, acting=False, with_hunter=False)


def test_retreat_pull_is_the_raw_utility_plus_the_amplitude_at_death():
    assert retreat_pull(120.0, 0.0) == pytest.approx(120.0 + ESCALATION_AMPLITUDE)
    assert retreat_pull(120.0, 1.0) == 120.0
