"""V3 pre-v1 step (designer ruling): a flight with no destination is not flight.

A subject with nowhere to flee to (no region around it, no home) used to freeze on its own tile, so a starving, wounded merchant standing in reach of
an inn never ate. It now takes the need path, and a threat that has done nothing to it is not fought either.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.movement_modes import MovementMode
from src.core.state import RegionState
from src.core.strategic import (
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.candidate_selector import CARRY_ON_DECIDED
from src.engine.service_prices import EAT_PRICE_GOLD
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_destinations import containing_region
from tests.helpers.scenario import compile_world

MERCHANT, HUNTER = 37, 45
INN = (40.0, 31.0)
HUNGER_SCORE_AT_100 = 160.0  # what the real goal pass scores a hunger project at hunger 100


def _scene(merchant_at, hunter_at, hp=10, gold=EAT_PRICE_GOLD, score=0.0):
    """Real frontier_living_world seed-42 merchant 37 (wounded, holding the meal's price, hunger 100: [TAG A FUND] it was broke on main, where the inn fed it anyway; decision 73 refuses a broke subject) with predator_hunter 45 beside it and a hunger project on the inn."""
    state = compile_world("frontier_living_world", 42)
    m, h = state.entities[MERCHANT], state.entities[HUNTER]
    m = replace(m, navigation=replace(m.navigation, position=merchant_at, movement_mode=MovementMode.REGROUP, target=INN),
                combat=replace(m.combat, hp=hp, max_hp=85), biological=replace(m.biological, hunger=100.0), inventory=replace(m.inventory, gold=gold))  # [TAG A FUND] the default holds the price; the gold-0 case below passes gold=0
    h = replace(h, navigation=replace(h.navigation, position=hunter_at))
    obj = ObjectiveState(id="hunger_20003", kind=ObjectiveKind.REACH_LOCATION, target="20003", status=ObjectiveStatus.ACTIVE)
    proj = ProjectState(id="proj_hunger_1", kind="hunger", status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id=obj.id, score=score)
    m = replace(m, strategic=replace(m.strategic, projects={proj.id: proj}, current_project_id=proj.id, current_objective_id=obj.id))
    object.__setattr__(state, "entities", {MERCHANT: m, HUNTER: h})
    return state, m


def _decide(state, entity):
    return TacticalDecisionSystem.evaluate_entity_intent(state, entity)


def _action(update):
    return (update.task.payload_set or {}).get("action") if update.task else None


def _reason(update):
    return (update.task.payload_set or {}).get("reason") if update.task else None


def _no_way_out(state):
    """Every tile a flight could pick is blocked (the full step, the half step and the open tiles searched around them), so the subject has no flight point."""
    walls = {(x, y) for x in range(36, 47) for y in range(33, 46)}
    object.__setattr__(state, "blocked_tiles", set(state.blocked_tiles) | walls)
    return state


def test_a_wounded_subject_with_nowhere_to_flee_beside_an_inn_eats_instead_of_holding_a_panic():
    state, merchant = _scene((41.0, 31.0), (41.0, 30.0), hp=10)  # (41,31) is in no region, merchant 37 has no home region
    update = _decide(_no_way_out(state), merchant)
    assert _action(update) == "EAT" and update.task.payload_set["target_id"] == 20003


@pytest.mark.parametrize("in_region", [False, True], ids=["in_no_region", "in_a_region"])
@pytest.mark.parametrize("hunger", [100.0, 45.0], ids=["starving", "hungry"])
def test_beside_an_idle_hunter_a_starving_subject_eats_and_a_merely_hungry_one_keeps_away(hunger, in_region):
    """The meal at hand bids the hunger pull against keeping away (50) from a hunter that does nothing: starving it eats, hungry it backs off.
    TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE: between regions the answer is the same as inside one."""
    state, merchant = _scene((41.0, 31.0), (41.0, 30.0), hp=10)
    merchant = replace(merchant, biological=replace(merchant.biological, hunger=hunger))
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: merchant})
    if in_region:
        around = RegionState(id="around", name="Around", bounds=(30, 20, 55, 50))
        object.__setattr__(state, "regions", {**state.regions, around.id: around})
    assert (containing_region(state, merchant.navigation.position) is not None) is in_region
    update = _decide(state, merchant)
    if hunger == 100.0:
        assert _action(update) == "EAT" and update.task.payload_set["target_id"] == 20003
    else:
        assert _reason(update) == "KEEP_DISTANCE" and update.navigation.target_set[1] > merchant.navigation.position[1]  # away from the hunter north of it


def test_a_broke_wounded_subject_in_unclaimed_space_beside_an_inn_does_not_eat_under_atomic():
    """[TAG A, new ATOMIC gold-0 case for class 4] decision 73: the same scene as the funded test above, but the purse is empty: the inn is no way to eat, so the tick does NOT dispatch an EAT at the inn."""
    state, merchant = _scene((41.0, 31.0), (41.0, 30.0), hp=10, gold=0)
    update = _decide(_no_way_out(state), merchant)
    assert _action(update) != "EAT" and _reason(update) not in ("FLEE_THREAT", "KEEP_DISTANCE")  # an idle hunter is neither fled nor kept away from
    assert not [t for t in update.resource_transfers if t.source_kind == "TOWN_SERVICE"]  # no service transfer
    assert update.biological is None or update.biological.hunger_delta >= 0  # the D73 property stated directly: no hunger relief without the payment
    # what the subject does instead is NOT pinned here: that belongs to the strategic pass on a later tick (designer)


def _hunter_attacks(state, merchant, hit=True):
    """The hunter attacks the merchant. PERC-02b (divergence 2.211): an attack is observable by the blow it landed, so ``hit`` (default) gives the merchant a felt hit from the hunter this tick;
    ``hit=False`` is the still attacker whose task alone names the merchant. Returns the merchant as it now stands in the state."""
    from src.core.state import TaskComponent

    hunter = replace(state.entities[HUNTER], task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": merchant.id}))
    if hit:
        merchant = replace(merchant, combat=replace(merchant.combat, last_attacker_id=HUNTER, last_hit_attackers=(HUNTER,), last_hit_tick=state.tick))
    object.__setattr__(state, "entities", {**state.entities, HUNTER: hunter, MERCHANT: merchant})
    return merchant


def test_a_wounded_subject_with_a_way_out_still_flees_a_hunter_that_attacks_it():
    """Old -> new: the merchant here is at hunger 100 (past its line), and since memo row 88 only an ACTING hunter (an attack or pursuit task aimed at it, or a hit) holds
    it in flight; the hunter now targets the merchant."""
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10)  # inside the hometown region: an away vector exists
    merchant = _hunter_attacks(state, merchant)
    update = _decide(state, merchant)
    assert _reason(update) == "FLEE_THREAT"
    assert tuple(update.task.payload_set["target_position"]) != (30.0, 30.0)


def _assert_the_need_wins(update):
    assert _reason(update) == CARRY_ON_DECIDED
    assert update.navigation is not None and tuple(update.navigation.target_set) == INN  # the step to the inn


def test_a_hunter_whose_task_names_the_merchant_but_has_not_hit_it_is_not_fled():
    """PERC-02b changed expectation: the same scene with the attack as a task only (no blow landed, no closing step) is not an act, so the starving merchant does not flee it."""
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10, score=HUNGER_SCORE_AT_100)
    merchant = _hunter_attacks(state, merchant, hit=False)
    _assert_the_need_wins(_decide(state, merchant))


def test_a_starving_wounded_subject_does_not_flee_a_hunter_that_is_only_beside_it():
    """A hunter that does nothing to the subject is not fled; a flight is what a hit or a closing step brings."""
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10, score=HUNGER_SCORE_AT_100)
    _assert_the_need_wins(_decide(state, merchant))


def test_a_starving_wounded_subject_still_flees_a_hunter_that_just_hit_it():
    """(b) of the act test: the hunter rests, but it took hp from the merchant inside one brain cadence."""
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10)
    merchant = replace(merchant, combat=replace(merchant.combat, last_attacker_id=HUNTER, last_hit_attackers=(HUNTER,), last_hit_tick=state.tick))
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: merchant})
    assert _reason(_decide(state, merchant)) == "FLEE_THREAT"


def test_a_collapsing_sleeper_past_its_sleep_line_does_not_flee_a_resting_hunter():
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10)
    merchant = replace(merchant, biological=replace(merchant.biological, hunger=10.0, sleep_debt=98.0))  # SLEEP_LINE
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: merchant})
    assert _action(_decide(state, merchant)) == "SLEEP"


def test_a_subject_below_its_need_line_still_keeps_away_from_a_hunter_that_is_only_beside_it():
    state, merchant = _scene((30.0, 30.0), (30.0, 29.0), hp=10)
    merchant = replace(merchant, biological=replace(merchant.biological, hunger=80.0))
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: merchant})
    assert _reason(_decide(state, merchant)) == "KEEP_DISTANCE"


def test_with_no_way_out_an_idle_hostile_beside_it_is_neither_fought_nor_fled():
    """No regions in this state, so there is nowhere to flee to; the adjacent monster is a threat that has done nothing, so no strike is started on it."""
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import AuthoritativeState, BuildingState
    from src.engine.decision.danger_reading import read_danger

    hero = (V2EntityBuilder(1).kind("HERO").location(39.0, 31.0).identity(faction=Faction.HERO_GUILD)
            .combat(hp=7, max_hp=85, atk=10, def_stat=5, alive=True, readiness=100.0)
            .navigation(movement_mode=MovementMode.WANDER, target=(INN[0] + 2, INN[1])).lifecycle(active=True).build())
    monster = (V2EntityBuilder(2).kind("MONSTER").location(39.0, 30.0).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=300, max_hp=300, atk=60, def_stat=5, alive=True, readiness=100.0)
               .navigation(movement_mode=MovementMode.WANDER).lifecycle(active=True).build())
    inn = BuildingState(id=20003, kind="inn", position=(INN[0] + 2, INN[1]), functional=True)  # the hero stands on none of its door tiles
    state = AuthoritativeState(tick=1, seed=1, entities={1: hero, 2: monster}, buildings={20003: inn}, blocked_tiles={(42, 31)}, building_tiles={}, terrain={})
    assert read_danger(hero, state).threats
    update = _decide(state, hero)
    assert _action(update) != "ATTACK"
    assert update.navigation is None or update.navigation.target_set is None
