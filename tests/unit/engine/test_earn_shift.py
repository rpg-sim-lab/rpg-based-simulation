"""TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO (designer ruling 2026-10-29): the earn step is taken only if its shift can
finish before the starvation line, the pull escalates over the whole step, the arrival action is derived from what the building can do for the subject, and
a present threat to life wakes a held shift (a stopped shift pays the part done)."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import (
    CAN_ALREADY_PAY,
    CARRIES_FOOD_NO_EARN,
    carries_food,
    opening_steps,
    work_in_reach,
)
from src.ai.goals.scorers import EatScorer
from src.ai.goals.ways import WayKind, ways_in_reach
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent
from src.core.strategic import ObjectiveState, ProjectState
from src.engine import service_admission
from src.engine.action_wake import action_woken
from src.engine.biological_needs import need_rates
from src.engine.building_arrival import building_arrival_update
from src.engine.need_pull import hunger_pull
from src.engine.scheduler import DeterministicScheduler
from src.engine.service_admission import PaymentLaw
from src.engine.sleep_debt import COLLAPSE_LINE
from src.engine.starvation import STARVING_LINE, hp_loss_period
from src.engine.work_shift import shift_takeable
from src.engine.work_wake import held_work_is_threatened
from tests.helpers.chosen_fight import struck_by

SHIFT_TICKS = 200  # the row's length (data/content/actions/action_rows.yaml)


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import (
        configure_behavior_consumers,
        reset_behavior_consumers,
    )

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _worker(hunger=40.0, gold=0, pos=(10.0, 10.0)):
    e = V2EntityBuilder(1).kind("human").properties({"species_id": "human", "faction_id": "town_council"}).location(*pos).inventory(gold=gold).build()
    return replace(e, biological=replace(e.biological, hunger=hunger))


def _hall(pos=(20.0, 10.0), bid=10):
    """A workplace that serves no meal and pays a shift from its own purse (a smithy that hires)."""
    return BuildingState(id=bid, kind="blacksmith", position=pos, functional=True, hires_for_pay=True, inventory=InventoryComponent(gold=100))


def _inn(pos=(30.0, 10.0), bid=11, hires=False, gold=100):
    return BuildingState(id=bid, kind="inn", position=pos, functional=True, hires_for_pay=hires, inventory=InventoryComponent(gold=gold))


def _state(entity, *buildings, tick=500):
    return AuthoritativeState(tick=tick, seed=1, world_time=1000, entities={entity.id: entity}, buildings={b.id: b for b in buildings})


# 2026-12-07, owner yes #1045 7487662155 (S2a fixture batch 3, the inns): the meal is the inn the body KNOWS, so a scene's body is given the inns it could know. [W] sighted: the REAL writer path (perceive_places +
# arrival_places) on the scene's own state, for an inn within sight; [H] hand: S1's own record constructor (`_building_place`, building_sign) for an inn too far to see, as S1's starting knowledge would give a settlement person
# (the worker is a human of faction town_council: keeps_coin_and_trades, S1's _person_places gate property; the scene builds no region, so the helper itself cannot run). Nothing else about a scene or any assertion changes.
def _knows_inns(entity, state, hand=False):
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import (
        _building_place,
        arrival_places,
        perceive_places,
        with_known_places,
    )
    if hand:
        places = [_building_place(state, b, int(state.tick), perception_settings()) for b in state.buildings.values() if b.kind == "inn"]
    else:
        places = list(perceive_places(state, entity).places) + list(arrival_places(state, entity).places)
    return with_known_places(entity, places, 8)


# 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): the earn step finds the workplace the body KNOWS (by its sign, the purse is read at the door), so a scene's body is given the workplaces it was staged beside, with S1's own record constructor ([H] hand, as
# `_knows_inns`). Nothing else about a scene or any assertion changes.
def _knows_work(entity, state):
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, with_known_places
    return with_known_places(entity, [_building_place(state, b, int(state.tick), perception_settings()) for b in state.buildings.values() if b.kind != "inn"], 8)


def _hp(entity, hp, max_hp=100):
    return replace(entity, combat=replace(entity.combat, hp=hp, max_hp=max_hp))


def _at(entity, work_pos, onward):
    """A state with the work place at ``work_pos`` and the meal ``onward`` tiles further on."""
    return _state(entity, _inn((work_pos[0] + onward, work_pos[1])))


def test_urban_shape_a_shift_that_ends_just_past_the_line_is_takeable_for_a_healthy_subject():
    """The arrival level is over the line by under a point, which costs a few ticks of health: the line is not a veto (decision 36)."""
    walk, onward = 10.0, 10.0
    ent = _worker()
    rate = need_rates(ent)[0]
    hunger = STARVING_LINE + 0.8 - rate * (walk + SHIFT_TICKS + onward)  # the arrival sum is 95.8
    ent = _hp(replace(ent, biological=replace(ent.biological, hunger=hunger)), 100)
    work_pos = (ent.navigation.position[0] + walk, ent.navigation.position[1])
    assert hunger + rate * (walk + SHIFT_TICKS + onward) > STARVING_LINE
    assert shift_takeable(ent, _at(ent, work_pos, onward), work_pos)


def test_a_subject_whose_health_would_not_last_to_the_meal_is_not_takeable():
    walk, onward = 20.0, 20.0                       # 240 ticks to the meal
    ent = _worker(hunger=99.0)                      # past the line: all 240 ticks cost health
    work_pos = (ent.navigation.position[0] + walk, ent.navigation.position[1])
    state = _at(ent, work_pos, onward)
    period = hp_loss_period(100)
    lost = 240 / period
    assert not shift_takeable(_hp(ent, 1), state, work_pos)
    assert shift_takeable(_hp(ent, int(lost) + 2), state, work_pos)


def test_boundary_projected_health_of_exactly_zero_is_not_takeable():
    walk, onward = 16.0, 16.0                       # a human takes 1.25 ticks a tile: 20 + 200 + 20 = 240 ticks
    ent = _worker(hunger=100.0)
    work_pos = (ent.navigation.position[0] + walk, ent.navigation.position[1])
    state = _at(ent, work_pos, onward)
    ent = _knows_inns(ent, state, hand=True)   # the inn is 32 tiles away: [H]
    period = hp_loss_period(100)
    ticks_to_meal = walk * 1.25 + SHIFT_TICKS + onward * 1.25
    exact = ticks_to_meal / period
    assert exact == int(exact), "the pin needs a whole number of lost health points; adjust walk/onward"
    assert not shift_takeable(_hp(ent, int(exact)), state, work_pos)        # projected 0: not alive at the meal
    assert shift_takeable(_hp(ent, int(exact) + 1), state, work_pos)        # projected 1: alive


@pytest.mark.parametrize("under_the_line,takeable", [(0.5, True), (-0.5, False)])
def test_a_shift_is_takeable_only_when_the_body_stays_awake_to_its_end(under_the_line, takeable):
    """A shift stops at a collapse, so a body too tired for the walk and the whole shift does not start one: it sleeps first."""
    walk = 16.0                                     # a human takes 1.25 ticks a tile
    ent = _worker()
    awake = walk * 1.25 + SHIFT_TICKS
    debt = COLLAPSE_LINE - awake * need_rates(ent)[1] - under_the_line
    ent = replace(ent, biological=replace(ent.biological, sleep_debt=debt))
    work_pos = (ent.navigation.position[0] + walk, ent.navigation.position[1])
    assert shift_takeable(ent, _at(ent, work_pos, 1.0), work_pos) is takeable


def test_the_line_used_is_the_one_the_starvation_code_names():
    from src.engine import starvation, work_shift
    assert work_shift.STARVING_LINE is starvation.STARVING_LINE


def test_a_far_meal_costs_more_health_than_a_near_one():
    ent = _hp(_worker(hunger=99.0), 4)
    work_pos = (ent.navigation.position[0] + 5.0, ent.navigation.position[1])
    near_state, far_state = _at(ent, work_pos, 1.0), _at(ent, work_pos, 150.0)
    assert shift_takeable(_knows_inns(ent, near_state), near_state, work_pos) is (4 - (5 + SHIFT_TICKS + 1) / hp_loss_period(100) > 0)   # the near inn, 6 tiles from the body: [W]
    assert not shift_takeable(_knows_inns(ent, far_state, hand=True), far_state, work_pos)   # the far inn, 155 tiles away: [H]


def test_a_shift_that_cannot_finish_is_not_an_open_step_not_a_way_and_not_in_reach():
    late = _hp(_worker(hunger=99.0), 2)  # past the line with too little health to last to the meal
    late = _knows_work(late, _state(late, _hall()))
    state = _state(late, _hall())
    assert work_in_reach(late, state) is None
    assert WayKind.WORK_SHIFT not in ways_in_reach(late, state)
    step = next(s for s in opening_steps(late, state) if s.kind is OpeningStepKind.EARN_THEN_BUY)
    assert not step.available
    early = _worker(hunger=40.0)
    early = _knows_work(early, _state(early, _hall()))
    assert work_in_reach(early, _state(early, _hall())) is not None
    assert WayKind.WORK_SHIFT in ways_in_reach(early, _state(early, _hall()))


@pytest.mark.parametrize("gold", [0, 5])
@pytest.mark.parametrize("known", ["shop", "hall"])
def test_earning_is_a_way_to_food_only_for_a_body_that_cannot_pay_and_the_step_and_the_way_set_agree(known, gold):
    """TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL: a body the inn would serve lacks a place, not coin."""
    shop = BuildingState(id=12, kind="shop", position=(11.0, 10.0), functional=True, hires_for_pay=False, inventory=InventoryComponent(gold=100))
    building = shop if known == "shop" else _hall()
    ent = _worker(hunger=40.0, gold=gold)
    if known == "shop":
        ent = replace(ent, inventory=replace(ent.inventory, items=[ItemStack(item_id="iron_ore", quantity=1)]))
    ent = _knows_work(ent, _state(ent, building))
    state = _state(ent, building)
    step = next(s for s in opening_steps(ent, state) if s.kind is OpeningStepKind.EARN_THEN_BUY)
    ways = ways_in_reach(ent, state)
    assert step.available is (gold == 0)
    assert (step.reason == CAN_ALREADY_PAY) is (gold == 5)
    assert (WayKind.BUY in ways) is (gold == 0 and known == "shop")
    assert (WayKind.WORK_SHIFT in ways) is (gold == 0 and known == "hall")


@pytest.mark.parametrize("carried", [True, False])
@pytest.mark.parametrize("species", ["human", "orc"])
def test_a_body_that_carries_food_it_can_eat_has_no_step_that_earns(species, carried):
    """It eats what it carries once hungry enough, so earning is no way to food; the same body without the food has the step."""
    hall = _hall()
    ent = V2EntityBuilder(1).kind(species).properties({"species_id": species, "faction_id": "town_council"}).location(10.0, 10.0).inventory(gold=0).build()
    ent = replace(ent, biological=replace(ent.biological, hunger=40.0))
    if carried:
        ent = replace(ent, inventory=replace(ent.inventory, items=[ItemStack(item_id="wild_berries", quantity=1)]))
    ent = _knows_work(ent, _state(ent, hall))
    state = _state(ent, hall)
    step = next(s for s in opening_steps(ent, state) if s.kind is OpeningStepKind.EARN_THEN_BUY)
    assert step.available is not carried
    assert (step.reason == CARRIES_FOOD_NO_EARN) is carried
    assert (work_in_reach(ent, state) is None) is carried
    assert (WayKind.WORK_SHIFT in ways_in_reach(ent, state)) is not carried


@pytest.mark.parametrize("species, item, counts", [("human", "raw_meat", True), ("wolf", "raw_meat", True), ("wolf", "wild_berries", False), ("human", "iron_ore", False)])
def test_only_food_its_body_can_eat_counts_as_carried_food(species, item, counts):
    """A body with nothing but food outside its diet still has to find or earn a meal."""
    ent = V2EntityBuilder(1).kind(species).properties({"species_id": species}).build()
    ent = replace(ent, inventory=replace(ent.inventory, items=[ItemStack(item_id=item, quantity=1)]))
    assert carries_food(ent) is counts


def test_the_pull_of_the_earn_step_escalates_over_the_whole_step(monkeypatch):
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", PaymentLaw.ATOMIC)
    ent = _worker(hunger=60.0, pos=(10.0, 10.0))
    state = _state(ent, _hall((20.0, 10.0)), _inn((30.0, 10.0)))
    ent = _knows_work(_knows_inns(ent, state, hand=True), state)   # the inn is 20 tiles away: [H]; the hall is the workplace
    state = _state(ent, _hall((20.0, 10.0)), _inn((30.0, 10.0)))
    score = EatScorer().score(ent, state)
    assert score.opening_step is OpeningStepKind.EARN_THEN_BUY and score.target_id == "10"
    rate = need_rates(ent)[0]
    walk_only = hunger_pull(60.0, 60.0, rate, 12.5)  # 10 tiles at a human's 1.25 ticks
    whole_step = hunger_pull(60.0, 60.0, rate, 12.5 + SHIFT_TICKS + 12.5)  # to the hall, the shift, on to the inn
    assert score.utility == pytest.approx(whole_step) and whole_step > walk_only


def _project(kind="hunger"):
    return ProjectState(id="p1", kind=kind, objectives=[ObjectiveState(id="o1", kind="reach")], active_objective_id="o1")


def _arrive(entity, building, state, kind="hunger"):
    return building_arrival_update(state, entity, _project(kind), building.id)


def _action(update):
    return update.task.payload_set.get("action") if update.task is not None and update.task.payload_set else None


@pytest.mark.parametrize("law,gold,expected", [
    (PaymentLaw.CLAMP, 0, "EAT"),       # main: a broke subject at an inn that also hires is fed
    (PaymentLaw.ATOMIC, 0, "WORK"),     # the removal: it cannot pay, so it works
    (PaymentLaw.ATOMIC, 5, "EAT"),      # having earned, it eats
])
def test_an_inn_that_also_hires_gives_the_meal_or_the_shift_by_what_the_law_admits(monkeypatch, law, gold, expected):
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", law)
    inn = _inn((10.0, 11.0), hires=True)
    ent = _worker(hunger=50.0, gold=gold)
    update = _arrive(ent, inn, _state(ent, inn))
    assert _action(update) == expected
    if expected == "WORK":
        assert update.task.payload_set == {"action": "WORK", "target_id": inn.id}  # a request: the action step records the start


@pytest.mark.parametrize("law,expected", [
    (PaymentLaw.ATOMIC, "WORK"),  # it cannot pay, so it works
    (PaymentLaw.CLAMP, None),     # the inn feeds it for nothing, so it has no reason to earn
])
def test_a_broke_body_at_a_workplace_gets_the_shift_only_if_the_law_would_not_feed_it(monkeypatch, law, expected):
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", law)
    hall = _hall((10.0, 11.0))
    ent = _worker(hunger=50.0)
    update = _arrive(ent, hall, _state(ent, hall))
    assert _action(update) == expected
    if expected is None:
        assert update.strategic is not None and update.strategic.current_project_id_set == ""


def test_a_building_with_no_meal_and_no_takeable_shift_ends_the_project_by_the_existing_path(monkeypatch):
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", PaymentLaw.ATOMIC)
    hall = _hall((10.0, 11.0))
    ent = _hp(_worker(hunger=99.0), 2)
    update = _arrive(ent, hall, _state(ent, hall))
    assert _action(update) is None and update.strategic is not None and update.strategic.current_project_id_set == ""


def test_other_arrival_purposes_are_unchanged(monkeypatch):
    inn = _inn((10.0, 11.0))
    ent = _worker(hunger=50.0, gold=20)
    state = _state(ent, inn)
    assert _action(_arrive(ent, inn, state, kind="fatigue")) == "REST"
    assert _action(_arrive(ent, inn, state)) == "EAT"
    shop = BuildingState(id=12, kind="shop", position=(10.0, 11.0), functional=True)
    carrying = replace(ent, inventory=replace(ent.inventory, items=list(ent.inventory.items)))
    assert _action(_arrive(carrying, shop, _state(carrying, shop))) in (None, "SELL")  # a shop visit is the SELL step or its end, never a meal or a shift


def _holder(action, hunger=96.0):
    ent = _worker(hunger=hunger)
    if action == "WORK":  # at work: the record says so, the task is empty
        return _at_work(ent)
    return replace(ent, task=replace(ent.task, work_kind="ENTITY_ACT", payload={"action": action, "target_id": 10}))


def _at_work(ent):
    record = ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), 1, SHIFT_TICKS)
    return replace(ent, action=record, task=replace(ent.task, work_kind="ENTITY_ACT", payload={}))


def _wolf_beside(ent, eid=2):
    pos = (ent.navigation.position[0] + 1.0, ent.navigation.position[1])
    return (V2EntityBuilder(eid).kind("goblin").location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": "goblin"})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())


def test_hunger_does_not_wake_a_held_shift():
    ent = _holder("WORK", hunger=94.0)
    state = _state(ent, _hall())
    assert action_woken(ent, state, threat_every=2) is False  # it pressed when the shift began, so it never comes to press during it


def test_a_present_threat_wakes_a_held_shift_and_only_a_held_shift():
    work = _holder("WORK", hunger=50.0)
    wolf = _wolf_beside(work)
    work = struck_by(work, wolf.id, tick=500)  # a wolf standing by is no present threat: it has struck the worker
    state = replace(_state(work, _hall()), entities={work.id: work, wolf.id: wolf})
    assert held_work_is_threatened(work, state), "setup: the wolf is engaged"
    # the brain re-decides; the shift stops and the part done is paid. A threat that stays is read every second tick.
    assert any(action_woken(work, replace(state, tick=state.tick + step), threat_every=2) for step in (0, 1))
    rest = _holder("EAT", hunger=50.0)
    state2 = replace(state, entities={rest.id: rest, wolf.id: wolf})
    assert DeterministicScheduler._is_need_woken(rest, state2, "ENTITY_ACT") is False  # any other held action is not interrupted


def _with_wolf(state, ent):
    foe = _wolf_beside(ent)
    return replace(state, entities={**state.entities, foe.id: foe})


def test_a_shift_is_not_takeable_while_a_present_threat_holds_and_is_once_it_is_gone():
    """One definition for the start and the wake: a shift is never started that the next tick would interrupt (the frontier s46 guard-9 loop)."""
    inn = _inn((10.0, 11.0), hires=True)
    ent = _worker(hunger=80.0)
    calm = _state(ent, inn)
    assert shift_takeable(ent, calm, inn.position)
    hit = struck_by(ent, 2, tick=calm.tick)
    threatened = _with_wolf(replace(calm, entities={hit.id: hit}), hit)
    assert held_work_is_threatened(hit, threatened), "setup: the wolf is engaged"
    assert not shift_takeable(hit, threatened, inn.position)
    # the wake and the start read the same test; a threat that stays is read every second tick
    assert any(action_woken(_at_work(hit), replace(threatened, tick=threatened.tick + step), threat_every=2) for step in (0, 1))


def test_a_threat_at_the_hiring_inn_gives_no_work_and_does_not_end_the_hunger_project(monkeypatch):
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", PaymentLaw.ATOMIC)
    inn = _inn((10.0, 11.0), hires=True)
    ent = _worker(hunger=80.0)
    hit = struck_by(ent, 2, tick=500)
    threatened = _with_wolf(_state(hit, inn), hit)
    assert held_work_is_threatened(hit, threatened), "setup: the wolf is engaged"
    update = _arrive(hit, inn, threatened)
    assert _action(update) is None and update.task is None, "no WORK start under a present threat"
    assert update.strategic is None, "the hunger project is not ended, completed or abandoned: it stays current for the next decision"
    calm = _state(ent, inn)
    again = _arrive(ent, inn, calm)
    assert _action(again) == "WORK" and again.strategic is None, "threat gone: the shift starts on the same project (no new project is made)"


def test_a_shift_the_subject_would_not_survive_to_the_meal_still_ends_the_project_by_the_existing_path(monkeypatch):
    """The not-alive-at-the-meal case keeps what the line case did: the project is completed (its objective resolved) and the current project is cleared."""
    monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", PaymentLaw.ATOMIC)
    inn = _inn((10.0, 11.0), hires=True)
    ent = _hp(_worker(hunger=99.0), 2)
    update = _arrive(ent, inn, _state(ent, inn))
    assert _action(update) is None and update.strategic is not None and update.strategic.current_project_id_set == ""
