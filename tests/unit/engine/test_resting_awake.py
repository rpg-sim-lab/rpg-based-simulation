"""The held act ``REST_AWAKE``: a body rests to heal in a bed or on its tile and stays awake. It heals and regains stamina at the resting rates, pays off no sleep debt,
is woken by a pressing need or a threat, and a walking step ends it. A recover project starts the act on arrival (the scenes of that are in ``tests/mechanic_scenarios``); here
every body is staged already holding it."""
from dataclasses import replace
from typing import Any, Optional

import pytest

from src.core.enums import Faction
from src.core.lodging_rules import (
    BED_ACTIONS,
    REST_AWAKE,
    SLEEP_ACTIONS,
    is_resting_awake,
    keeps_lodging,
)
from src.core.state import EntityState
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine import apply as apply_path
from src.engine.building_arrival import building_arrival_update
from src.engine.building_services import with_service
from src.engine.domain.action_router import ActionRouter
from src.engine.interruption import hit_wakes
from src.engine.lodging import is_lodged, let_go_of_dropped_rests, lodgers_of
from src.engine.natural_healing import heal_period
from src.engine.scheduler import DeterministicScheduler
from src.engine.sleep_debt import is_asleep
from src.engine.tactical_objective import _end_held_sleep
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel, run

FAR = (20.0, 20.0)
KINDS = ("human", "wolf")


def _recovering(subject: EntityState) -> EntityState:
    """``subject`` hurt, with a current recover project resting where it stands: a held awake rest ends without one, and a whole body's recovery is done at once."""
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.RECOVER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return _with(subject, combat={"hp": 50}, strategic={"projects": {"p1": project}, "current_project_id": "p1", "current_objective_id": "o1"})


def _rester(eid: int = 1, pos: tuple = FAR, kind: str = "human", action: Optional[str] = REST_AWAKE) -> EntityState:
    subject = hero(eid, pos, debt=10.0, action=action, project=False)
    identity = replace(subject.identity, properties={"species_id": kind})
    return _recovering(replace(subject, kind=kind, identity=identity))


def _with(subject: EntityState, **parts: dict[str, Any]) -> EntityState:
    return replace(subject, **{name: replace(getattr(subject, name), **changes) for name, changes in parts.items()})


def test_the_act_is_a_bed_action_that_keeps_a_lodging_and_is_no_sleep_action() -> None:
    assert REST_AWAKE in BED_ACTIONS and "REST" in BED_ACTIONS and REST_AWAKE not in SLEEP_ACTIONS
    assert keeps_lodging("ENTITY_ACT", {"action": REST_AWAKE})
    body = _rester()
    assert is_resting_awake(body.task) and not is_asleep(body)


@pytest.mark.parametrize("kind", KINDS)
def test_the_router_runs_the_act_and_lowers_no_rest_pressure(kind: str) -> None:
    body = _rester(kind=kind)
    update = ActionRouter.execute_action(body, payload=dict(body.task.payload), current_tick=5)[body.id]
    assert update.biological is None and update.navigation is None and not update.resource_transfers


@pytest.mark.parametrize("kind", KINDS)
def test_a_held_awake_rest_stays_held_in_the_open(kind: str) -> None:
    k = kernel([_rester(kind=kind)])
    try:
        run(k, 25)
        body = k._state.entities[1]
        assert body.task.payload.get("action") == REST_AWAKE and body.task.payload.get("outcome") == "SUCCESS"
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_health_accrues_at_the_resting_rate(kind: str) -> None:
    resting = _with(_rester(kind=kind), combat={"hp": 50})
    idle = replace(resting, task=replace(resting.task, payload={}))
    period = heal_period(resting.combat.max_hp, True, 1.0)
    awake_period = heal_period(resting.combat.max_hp, False, 1.0)
    assert period < awake_period

    def heals(subject: EntityState) -> int:
        return sum(apply_path._passive_health_step(subject, subject.combat, subject.biological, tick, 1)[0] - subject.combat.hp for tick in range(period * awake_period))

    assert heals(resting) == awake_period and heals(idle) == period


@pytest.mark.parametrize("kind", KINDS)
def test_stamina_returns_faster_and_sleep_debt_rises_as_for_an_idle_body(kind: str) -> None:
    after = {}
    for action in (REST_AWAKE, None):
        body = _rester(kind=kind, action=action)
        if action is None:  # the idle control has no recover project, or it would start the rest itself
            body = _with(body, strategic={"projects": {}, "current_project_id": None, "current_objective_id": None})
        k = kernel([_with(body, stamina={"current": 1.0})])
        try:
            run(k, 20)
            after[action] = k._state.entities[1]
        finally:
            k.shutdown()
    assert after[REST_AWAKE].stamina.current > after[None].stamina.current
    assert after[REST_AWAKE].biological.sleep_debt == after[None].biological.sleep_debt > 10.0


@pytest.mark.parametrize("kind", KINDS)
def test_a_pressing_need_wakes_a_holder_on_the_cadence_and_nothing_else_does(kind: str) -> None:
    quiet = _with(_rester(kind=kind), biological={"hunger": 0.0})
    hungry = _with(quiet, biological={"hunger": 90.0})
    k = kernel([quiet])
    try:
        state = k._state

        def woken(body: EntityState) -> list[int]:
            return [t for t in range(100, 140) if DeterministicScheduler._is_need_woken(body, replace(state, tick=t), "ENTITY_ACT")]

        assert woken(quiet) == []
        ticks = woken(hungry)
        assert ticks and len(ticks) < 40
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_a_holder_whose_goal_is_gone_is_woken_at_once(kind: str) -> None:
    """A rest for a replaced (or vanished) recover project is decided on the next tick, not on the cadence; while the recover project is current and ACTIVE nothing wakes it."""
    resting = _with(_rester(kind=kind), biological={"hunger": 0.0, "sleep_debt": 0.0})
    nap = ProjectState(id="p2", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE)
    replaced = _with(resting, strategic={"projects": {**resting.strategic.projects, "p2": nap}, "current_project_id": "p2"})
    gone = _with(resting, strategic={"current_project_id": None})
    k = kernel([resting])
    try:

        def woken(body: EntityState) -> list[int]:
            return [t for t in range(101, 111) if DeterministicScheduler._is_need_woken(body, replace(k._state, tick=t), "ENTITY_ACT")]

        assert woken(resting) == []
        assert woken(replaced) == list(range(101, 111))
        assert woken(gone) == list(range(101, 111))
    finally:
        k.shutdown()


@pytest.mark.parametrize(("target", "place", "woken"), [("rest_spot", (26.0, 20.0), True), (str(INN_ID), (5.0, 5.0), True), ("rest_spot", FAR, False), (REST_HERE_TARGET_ID, (26.0, 20.0), False)],
                         ids=["its land harms it now", "a bed it can pay for now", "the tile it lies on", "resting in place"])
@pytest.mark.parametrize("kind", KINDS)
def test_a_holder_is_woken_only_when_its_own_goal_names_another_place(kind: str, target: str, place: tuple, woken: bool) -> None:
    resting = _with(_rester(kind=kind), biological={"hunger": 0.0, "sleep_debt": 0.0})
    project = resting.strategic.projects["p1"]
    moved = replace(project, objectives=[replace(project.objectives[0], target=target, target_position=place)])
    body = _with(resting, strategic={"projects": {"p1": moved}})
    k = kernel([body])
    try:
        ticks = [t for t in range(101, 111) if DeterministicScheduler._is_need_woken(body, replace(k._state, tick=t), "ENTITY_ACT")]
        assert ticks == (list(range(101, 111)) if woken else [])
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_a_holder_with_no_goal_that_acts_lets_go_on_the_next_tick(kind: str) -> None:
    body = _with(_rester(pos=REACH[0], kind=kind), combat={"hp": 100}, biological={"hunger": 0.0, "sleep_debt": 0.0})
    body = _with(body, strategic={"projects": {}, "current_project_id": None, "current_objective_id": None})
    k = kernel([body], beds=1)
    try:
        lodged = replace(body, navigation=replace(body.navigation, lodged_in=INN_ID, position=k._state.buildings[INN_ID].position))
        object.__setattr__(k._state, "entities", {1: lodged})
        run(k, 1)
        after = k._state.entities[1]
        assert not is_resting_awake(after.task) and not is_lodged(after) and lodgers_of(k._state, INN_ID) == ()
    finally:
        k.shutdown()


def test_a_lodger_whose_new_goal_is_sleep_keeps_its_bed_while_it_decides() -> None:
    nap = ProjectState(id="p2", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE)
    body = _with(_rester(pos=REACH[0]), strategic={"projects": {"p2": nap}, "current_project_id": "p2", "current_objective_id": None})
    lodger = replace(body, navigation=replace(body.navigation, lodged_in=INN_ID))
    k = kernel([body])
    try:
        quiet = StateUpdate(entity_updates={})
        assert let_go_of_dropped_rests(replace(k._state, entities={1: lodger}), quiet) is quiet
        out = let_go_of_dropped_rests(replace(k._state, entities={1: body}), quiet)   # control: in the open there is no bed to keep
        assert out.entity_updates[1].task.payload_set == {}
    finally:
        k.shutdown()


def test_a_threat_in_reach_wakes_a_holder() -> None:
    body = _rester(pos=(5.0, 5.0))
    foe = _rester(2, pos=(6.0, 5.0), kind="wolf", action=None)
    foe = _with(foe, identity={"faction": Faction.MONSTER_HORDE})
    struck = _with(body, combat={"last_hit_tick": 1, "last_hit_attackers": (2,), "last_attacker_id": 2})
    k = kernel([struck, foe])
    try:
        assert not DeterministicScheduler._is_need_woken(struck, replace(k._state, entities={1: struck}), "ENTITY_ACT")
        assert DeterministicScheduler._is_need_woken(struck, k._state, "ENTITY_ACT")
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_a_blow_wakes_a_holder_on_the_next_tick(kind: str) -> None:
    body = _with(_rester(kind=kind), combat={"last_hit_tick": 9})
    assert hit_wakes(body, 10) and not hit_wakes(body, 11)


@pytest.mark.parametrize("target", ["node:1", "search"])
def test_a_walking_step_ends_a_held_awake_rest_at_once(target: str) -> None:
    body = _rester()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=target, status=ObjectiveStatus.ACTIVE)
    step = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=(30.0, 30.0)))
    update = _end_held_sleep(body, 7, objective, step)
    assert update.navigation.target_set == (30.0, 30.0) and update.task.payload_set == {}
    stand = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=body.navigation.position))
    assert _end_held_sleep(body, 7, objective, stand) is stand


def test_a_held_awake_rest_keeps_the_bed_and_an_ended_one_leaves_it() -> None:
    k = kernel([_rester(pos=REACH[0])], beds=1)
    try:
        run(k, 25)
        body = k._state.entities[1]
        assert is_lodged(body) and body.task.payload.get("action") == REST_AWAKE and body.inventory.gold < 50
        paid = body.inventory.gold
        run(k, 5)
        assert k._state.entities[1].inventory.gold == paid
        ended = replace(k._state.entities[1], task=replace(k._state.entities[1].task, payload={}))
        object.__setattr__(k._state, "entities", {1: ended})
        run(k, 1)
        assert not is_lodged(k._state.entities[1]) and lodgers_of(k._state, INN_ID) == ()
    finally:
        k.shutdown()


@pytest.mark.parametrize("gold", [50, 10])
@pytest.mark.parametrize(("first", "then"), [("REST", REST_AWAKE), (REST_AWAKE, "REST")])
def test_one_stay_in_one_bed_has_one_price_and_one_five_health(first: str, then: str, gold: int) -> None:
    body = _with(_rester(pos=REACH[0], action=first), combat={"hp": 50}, inventory={"gold": gold}, biological={"sleep_debt": 90.0})
    k = kernel([body], beds=1)
    try:
        run(k, 3)
        lodger = k._state.entities[1]
        assert is_lodged(lodger) and lodger.inventory.gold == gold - 10 and lodger.combat.hp >= 55
        object.__setattr__(k._state, "entities", {1: replace(lodger, task=replace(lodger.task, payload={"action": then, "target_id": INN_ID}))})
        run(k, 3)
        after = k._state.entities[1]
        assert after.navigation.lodged_in == INN_ID and after.navigation.position == lodger.navigation.position and after.task.payload.get("action") == then
        assert after.inventory.gold == gold - 10 and after.combat.hp < lodger.combat.hp + 5  # no second charge and no second five health
        assert after.navigation.last_failure_reason is None and not after.navigation.service_refusals
    finally:
        k.shutdown()


@pytest.mark.parametrize(("action", "goal"), [(REST_AWAKE, GoalKind.RECOVER), ("REST", GoalKind.FATIGUE)])
def test_at_an_inn_with_no_beds_a_served_rest_is_paid_and_heals_once(action: str, goal: GoalKind) -> None:
    """No bed, so no lodging: the served rest still stands. The goal's step names the inn's tile, one off the body's, so an awake holder decides on every tick."""
    body = hero(1, REACH[0], action=action)
    project = body.strategic.projects["p1"]
    step = replace(project.objectives[0], target_position=INN_AT)
    body = _with(body, combat={"hp": 50}, strategic={"projects": {"p1": replace(project, kind=goal, objectives=[step])}})
    k = kernel([body], beds=0)
    try:
        run(k, 8)
        after = k._state.entities[1]
        assert not is_lodged(after) and after.task.payload.get("action") == action and after.task.payload.get("outcome") == "SUCCESS"
        assert after.inventory.gold == 40 and 55 <= after.combat.hp < 60  # one charge, one five health
        kept = building_arrival_update(k._state, after, after.strategic.projects["p1"], INN_ID)
        assert kept.task is None and kept.strategic is None
        # control: the same body, not lodged, at the same inn with a bed makes a new claim
        bedded = replace(k._state, buildings={INN_ID: replace(k._state.buildings[INN_ID], beds=1)})
        claim = building_arrival_update(bedded, after, after.strategic.projects["p1"], INN_ID)
        assert claim.task is not None and claim.task.payload_set == {"action": action, "target_id": INN_ID}
    finally:
        k.shutdown()


def test_a_body_from_outside_still_pays_and_is_refused_without_coin() -> None:
    k = kernel([_with(_rester(1, pos=REACH[0]), inventory={"gold": 10}), _with(_rester(2, pos=REACH[1]), inventory={"gold": 0})], beds=2)
    try:
        run(k, 4)
        payer, broke = k._state.entities[1], k._state.entities[2]
        assert is_lodged(payer) and payer.inventory.gold == 0
        assert not is_lodged(broke) and not broke.task.payload
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", [GoalKind.RECOVER, GoalKind.FATIGUE])
def test_a_refused_bed_ends_the_project_that_wanted_it_as_way_closed(kind: GoalKind) -> None:
    loser = hero(2, REACH[1], debt=10.0, action=REST_AWAKE)
    loser = _with(loser, combat={"hp": 50}, strategic={"projects": {"p1": replace(loser.strategic.projects["p1"], kind=kind)}})
    k = kernel([_rester(1, pos=REACH[0]), loser], beds=1)
    try:
        run(k, 4)
        ended = k._state.entities[2].strategic.projects["p1"]
        assert ended.status == ProjectStatus.ABANDONED and ended.ended_by.value == "WAY_CLOSED"
    finally:
        k.shutdown()


def test_a_granted_bed_resolves_a_recover_projects_arrival() -> None:
    body = hero(1, REACH[0], debt=10.0, action=REST_AWAKE)
    body = _with(body, combat={"hp": 50}, strategic={"projects": {"p1": replace(body.strategic.projects["p1"], kind=GoalKind.RECOVER)}})
    k = kernel([body], beds=1)
    try:
        run(k, 3)
        project = k._state.entities[1].strategic.projects["p1"]
        assert is_lodged(k._state.entities[1]) and [o.status for o in project.objectives] == [ObjectiveStatus.RESOLVED]
    finally:
        k.shutdown()


def test_with_no_bed_free_the_act_is_refused_and_ends() -> None:
    k = kernel([_rester(1, pos=REACH[0]), _rester(2, pos=REACH[1])], beds=1)
    try:
        run(k, 4)
        loser = k._state.entities[2]
        assert not is_lodged(loser) and not loser.task.payload and loser.inventory.gold == 50
        out = with_service({2: EntityUpdate(entity_id=2)}, _rester(2, pos=REACH[1]), REST_AWAKE, k._state.tick, k._state)[2]
        assert out.navigation.failure_reason == "NO_BED_FREE" and not out.resource_transfers
    finally:
        k.shutdown()
