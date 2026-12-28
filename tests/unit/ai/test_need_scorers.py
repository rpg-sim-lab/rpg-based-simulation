"""TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07:
the hunger and fatigue goals carry the escalation, measured over the walk to the inn."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import NeedAccess
from src.engine.need_pull import HUNGER_LINE, SLEEP_LINE
from src.ai.goals.scorers import EatScorer, SleepScorer
from src.core.builder import V2EntityBuilder
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, BuildingState

BLOCKER_CEILING = 103.8


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _hero(gold=50, **bio):
    hero = V2EntityBuilder(1).kind("human").location(0.0, 0.0).build()  # a coin-keeping kind: D43, 2.224 (a funded hero must be admitted to the inn meal)
    hero = replace(hero, biological=replace(hero.biological, **bio))
    return replace(hero, inventory=replace(hero.inventory, gold=gold))


def _state(inn):
    buildings = {20003: BuildingState(id=20003, kind="inn", position=inn, functional=True)} if inn else {}
    return AuthoritativeState(tick=500, seed=1, world_time=1000, buildings=buildings)

# 2026-12-07, owner yes #1045 7487662155 (S2a fixture batch 3, the inns): the hunger scorer chooses among the inns the body KNOWS. [W] sighted: the REAL writer path on the scene's state (the inn is 2 to 5 tiles away); [H] hand: S1's own
# record constructor for an inn too far to see (the far-inn test, 190 tiles), as S1's starting knowledge gives a settlement person (a human: keeps_coin_and_trades; the scene builds no region, so the helper itself cannot run).
def _knows_inn(hero, state, hand=False):
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, arrival_places, perceive_places, with_known_places
    if hand:
        places = [_building_place(state, b,int(state.tick), perception_settings()) for b in state.buildings.values()]
    else:
        places = list(perceive_places(state, hero).places) + list(arrival_places(state, hero).places)
    return with_known_places(hero, places, 8)



def test_a_mild_need_scores_its_raw_value():
    assert EatScorer().score(_hero(hunger=40.0), _state((10.0, 0.0))).utility == pytest.approx(40.0)
    assert SleepScorer().score(_hero(sleep_debt=30.0), _state((10.0, 0.0))).utility == pytest.approx(30.0)


def test_a_pressing_hunger_outranks_the_highest_ordinary_goal_before_the_line():
    hunger = 0.75 * HUNGER_LINE
    state = _state((5.0, 0.0))
    score = EatScorer().score(_knows_inn(_hero(hunger=hunger), state), state)
    assert hunger < HUNGER_LINE and score.utility > BLOCKER_CEILING
    assert score.target_pos == (5.0, 0.0)


def test_a_pressing_sleep_debt_outranks_the_highest_ordinary_goal_before_the_line():
    sleep_debt = 0.925 * SLEEP_LINE  # sleep's own, later onset
    state = _state((5.0, 0.0))
    assert SleepScorer().score(_knows_inn(_hero(sleep_debt=sleep_debt), state, hand=True), state).utility > BLOCKER_CEILING


def test_a_far_inn_escalates_the_pull_earlier_than_a_near_one():
    near_state, far_state = _state((2.0, 0.0)), _state((190.0, 0.0))
    near = EatScorer().score(_knows_inn(_hero(hunger=60.0), near_state), near_state).utility   # 2 tiles: [W]
    far = EatScorer().score(_knows_inn(_hero(hunger=60.0), far_state, hand=True), far_state).utility   # 190 tiles: [H]
    assert far > near


def test_without_an_inn_there_is_no_way_to_point_at_so_no_escalation_and_no_target():
    hunger = 0.75 * HUNGER_LINE
    score = EatScorer().score(_hero(hunger=hunger), _state(None))
    assert score.target_pos is None and score.utility == pytest.approx(hunger)
    assert score.need_access is NeedAccess.NO_WAY_WITHIN_REACH


def test_an_inn_within_reach_is_a_way_to_eat_only_for_a_subject_that_can_pay():  # [TAG C REMOVED LAW] was: ..._for_a_subject_that_cannot_pay_too (free meals stand)
    """Decision 73: nothing is free, so an inn in reach is NOT a way to eat for a subject that cannot pay (the one admission rule, `service_admission.admits`); a subject holding the price still gets it."""
    from src.engine.service_prices import EAT_PRICE_GOLD
    hunger = 0.75 * HUNGER_LINE
    state = _state((5.0, 0.0))
    broke = EatScorer().score(_knows_inn(_hero(gold=0, hunger=hunger), state), state)
    assert broke.target_pos is None and broke.need_access is NeedAccess.NO_WAY_WITHIN_REACH
    paying = EatScorer().score(_knows_inn(_hero(gold=EAT_PRICE_GOLD, hunger=hunger), state), state)
    assert paying.target_pos == (5.0, 0.0) and paying.utility > BLOCKER_CEILING and paying.need_access is NeedAccess.WAY_WITHIN_REACH


def _with_hostile(hero, at, hp=100):
    from src.core.enums import Faction

    monster = (V2EntityBuilder(2).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=hp, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    hero = replace(hero, identity=replace(hero.identity, faction=Faction.HERO_GUILD))
    state = AuthoritativeState(
        tick=500, seed=1, world_time=1000, entities={1: hero, 2: monster},
        buildings={20003: BuildingState(id=20003, kind="inn", position=(5.0, 0.0), functional=True)},
    )
    return _knows_inn(hero, state), state   # the inn is 5 tiles away: [W]


def _acting(state, task):
    """`state` with the hostile (entity 2) given `task`."""
    monster = replace(state.entities[2], task=task)
    object.__setattr__(state, "entities", {**state.entities, 2: monster})
    return state


def _struck_by_2(hero, state, tick=500):
    """The subject felt a hit from hostile 2 at ``tick`` (the observable form of "attacking", PERC-02b / divergence 2.211)."""
    hero = replace(hero, combat=replace(hero.combat, last_attacker_id=2, last_hit_attackers=(2,), last_hit_tick=tick))
    object.__setattr__(state, "entities", {**state.entities, 1: hero})
    return hero, state


def test_a_hostile_acting_on_the_subject_takes_the_escalation_away_so_a_need_never_outbids_combat():
    """Memo row 88: a hostile holds back an escalated need by an act the subject can observe (it hit the subject, or its last step closed the distance within THREAT_RANGE), not by standing adjacent
    and not by its task (PERC-02b: the attack or pursuit task is intent and is not read)."""
    from src.core.state import TaskComponent

    hunger = 0.75 * HUNGER_LINE
    hero, near = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
    attacking = _acting(near, TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": hero.id}))
    hero, attacking = _struck_by_2(hero, attacking)
    assert EatScorer().score(hero, attacking).utility == pytest.approx(hunger)  # an attacker that landed a blow: the escalation gives way
    hero, near = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
    pursuing = _acting(near, TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "target_id": hero.id}))
    object.__setattr__(pursuing, "entities", {**pursuing.entities, 2: replace(pursuing.entities[2], navigation=replace(pursuing.entities[2].navigation, movement_mode=MovementMode.PURSUE, last_position=(2.0, 0.0), last_moved_tick=499))})  # the step is dated the tick before the 500 this state reads at: closing is an act only while recent
    assert EatScorer().score(hero, pursuing).utility == pytest.approx(hunger)  # a pursuer whose last step closed the distance
    hero, far = _with_hostile(_hero(hunger=hunger), (9.0, 0.0))   # perceived but not acting
    assert EatScorer().score(hero, far).utility > BLOCKER_CEILING


def test_a_hostile_whose_task_names_the_subject_but_has_not_hit_or_closed_does_not_take_the_escalation_away():
    """PERC-02b changed expectation: the old "attacking" and "pursuing" scenes built by task and mode alone are not an act; the need's escalation stays."""
    from src.core.state import TaskComponent

    hunger = 0.75 * HUNGER_LINE
    hero, near = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
    attacking = _acting(near, TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": hero.id}))
    assert EatScorer().score(hero, attacking).utility > BLOCKER_CEILING
    hero, near = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
    pursuing = _acting(near, TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "target_id": hero.id}))
    object.__setattr__(pursuing, "entities", {**pursuing.entities, 2: replace(pursuing.entities[2], navigation=replace(pursuing.entities[2].navigation, movement_mode=MovementMode.PURSUE))})
    assert EatScorer().score(hero, pursuing).utility > BLOCKER_CEILING


def test_a_hostile_merely_adjacent_does_not_take_the_escalation_away():
    """Old -> new: an adjacent hostile with no attack or pursuit task used to count as a present threat and drop the escalation to the raw hunger."""
    hunger = 0.75 * HUNGER_LINE
    hero, near = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
    assert EatScorer().score(hero, near).utility > BLOCKER_CEILING


def test_a_hit_within_the_window_is_an_act_and_a_stale_or_foreign_hit_is_not():
    from src.engine.scheduler import NEED_WAKE_CADENCE

    hunger = 0.75 * HUNGER_LINE

    def scene(last_attacker, hit_tick):
        hero, state = _with_hostile(_hero(hunger=hunger), (1.0, 0.0))
        hero = replace(hero, combat=replace(hero.combat, last_attacker_id=last_attacker, last_hit_tick=hit_tick, last_hit_attackers=(last_attacker,)))
        object.__setattr__(state, "entities", {**state.entities, 1: hero})
        return hero, state

    hero, state = scene(2, 500 - NEED_WAKE_CADENCE)
    assert EatScorer().score(hero, state).utility == pytest.approx(hunger)  # the hostile hit it exactly one cadence ago
    hero, state = scene(2, 500 - NEED_WAKE_CADENCE - 1)
    assert EatScorer().score(hero, state).utility > BLOCKER_CEILING  # one tick past the window
    hero, state = scene(99, 500)
    assert EatScorer().score(hero, state).utility > BLOCKER_CEILING  # the last hit was another body's


def test_a_wound_alone_with_no_hostile_in_view_is_not_a_threat_to_the_need():
    hunger = 0.75 * HUNGER_LINE
    hero = _hero(hunger=hunger)
    hero = replace(hero, combat=replace(hero.combat, hp=30, max_hp=100))
    state = _state((5.0, 0.0))
    assert EatScorer().score(_knows_inn(hero, state), state).utility > BLOCKER_CEILING
