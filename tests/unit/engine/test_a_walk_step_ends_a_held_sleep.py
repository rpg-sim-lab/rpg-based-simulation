"""A step that walks keeps no sleep; a step that rests keeps no walk (SURV-07, SURV-06). Read at the tactical decision, the one a woken sleeper runs: on the wake tick the pass
chooses a goal and the sleep stands, on the next tick the step follows that choice."""
from dataclasses import replace

import pytest

from src.content.interruption_settings import interruption_settings
from src.core.enums import Faction
from src.core.state import BuildingState, ResourceNodeState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID, SEARCH_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.biological_needs import need_rates
from src.engine.interruption import woke_last_tick, woken_ids
from src.engine.scheduler import DeterministicScheduler
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from src.engine.tactical import TacticalDecisionSystem
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from src.systems.strategic_systems.work_queue import weighs_now
from tests.unit.engine.lodging_kernel import hero, kernel

AT = (9.0, 10.0)
FAR = (9.0, 16.0)
BED_ID = 20010
PRESSING = 70.0
WAKE_TICK = next(t for t in range(100, 200) if (t + 1) % interruption_settings().stimuli["hunger"].check_every_ticks == 0)  # body id 1 is checked on this tick
NODE = ResourceNodeState(id=1, kind="berry_thicket", position=FAR, yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)


def _sleeper(objective: ObjectiveState, *, goal=GoalKind.HUNGER, debt=40.0, payload=None, hunger=PRESSING, hit_tick=-1):
    body = hero(1, AT, debt=debt, project=False)
    project = ProjectState(id="p1", kind=goal, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload=payload or {"action": "REST", "reason": "REST_IN_PLACE"}),
                   biological=replace(body.biological, hunger=hunger), combat=replace(body.combat, last_hit_tick=hit_tick),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id=objective.id))


def _state(bodies, tick: int):
    k = kernel(bodies, extra_buildings={BED_ID: BuildingState(id=BED_ID, kind="home", position=FAR, functional=True, beds=1)})
    try:
        object.__setattr__(k.state, "resource_nodes", {NODE.id: NODE})
        object.__setattr__(k.state, "tick", tick)
        return k.state
    finally:
        k.shutdown()


def _decision(objective: ObjectiveState, *, tick=None, neighbors=(), **body):
    state = _state([_sleeper(objective, **body), *neighbors], WAKE_TICK + 1 if tick is None else tick)
    return TacticalDecisionSystem.evaluate_entity_intent(state.to_readonly(), state.entities[1], list(neighbors), 0.0)


def _objective(kind=ObjectiveKind.REACH_LOCATION, target="node:1", at=FAR):
    return ObjectiveState(id="o1", kind=kind, target=target, target_position=at, status=ObjectiveStatus.ACTIVE)


def _ends_the_sleep(update) -> bool:
    return update.task is not None and update.task.payload_set == {}


@pytest.mark.parametrize("kind", [ObjectiveKind.REACH_LOCATION, ObjectiveKind.REACH_RESOURCE])
@pytest.mark.parametrize("action", ["REST", "SLEEP"])
def test_a_step_that_walks_ends_a_held_sleep(kind, action):
    update = _decision(_objective(kind=kind), payload={"action": action})

    assert update.navigation.target_set == FAR and _ends_the_sleep(update)


@pytest.mark.parametrize("action", ["INTERACT"])
def test_a_step_that_walks_leaves_other_held_work_alone(action):
    update = _decision(_objective(), payload={"action": action})

    assert update.navigation.target_set == FAR and update.task is None


def test_a_step_that_walks_ends_a_held_meal():
    update = _decision(_objective(), payload={"action": "EAT"})

    assert update.navigation.target_set == FAR and _ends_the_sleep(update)


def test_a_rough_sleeper_whose_bed_became_reachable_stands_up_and_walks_to_it():
    update = _decision(_objective(target=str(BED_ID)), goal=GoalKind.FATIGUE, debt=30.0)

    assert update.navigation.target_set == FAR and _ends_the_sleep(update)


@pytest.mark.parametrize("kind", [ObjectiveKind.REACH_LOCATION, ObjectiveKind.REACH_RESOURCE])
def test_a_walk_toward_a_search_keeps_the_sleep(kind):
    update = _decision(_objective(kind=kind, target=SEARCH_TARGET_ID))

    assert not _ends_the_sleep(update) and (update.navigation is None or update.navigation.target_set is None)


@pytest.mark.parametrize("kind", [ObjectiveKind.REACH_LOCATION, ObjectiveKind.REACH_RESOURCE])
def test_a_body_that_holds_no_sleep_walks_its_search(kind):
    update = _decision(_objective(kind=kind, target=SEARCH_TARGET_ID), payload={"action": "EAT"})

    assert update.navigation.target_set == FAR


def test_a_rest_here_step_keeps_sleeping_and_walks_nowhere():
    update = _decision(_objective(target=REST_HERE_TARGET_ID, at=(20.0, 20.0)), goal=GoalKind.FATIGUE)

    assert not _ends_the_sleep(update)
    assert update.navigation is None or update.navigation.target_set is None


def test_a_collapsed_body_at_the_line_still_sleeps_and_below_it_may_walk():
    collapsed = {"action": "SLEEP", COLLAPSE_FLAG: True}

    at_line = _decision(_objective(), debt=COLLAPSE_LINE, payload=collapsed)
    below = _decision(_objective(), debt=COLLAPSE_LINE - 2.0, payload=collapsed)  # room for a meal, so hunger wakes it

    assert at_line.task.payload_set["action"] == "SLEEP"
    assert below.navigation.target_set == FAR and _ends_the_sleep(below)


def test_a_step_that_has_arrived_walks_nowhere_and_ends_no_sleep():
    update = _decision(_objective(at=AT, target="11"))

    assert not _ends_the_sleep(update)


def test_a_one_tile_walk_waits_for_the_wake_like_any_walk():
    beside = (AT[0], AT[1] + 1.0)
    objective = _objective(kind=ObjectiveKind.REACH_SERVICE, target="11", at=beside)   # arrived by `has_arrived`, so the step is the MOVE_TO adapter's

    at_wake, after = _decision(objective, tick=WAKE_TICK), _decision(objective)
    on_its_tile = _decision(_objective(kind=ObjectiveKind.REACH_SERVICE, target="11", at=AT), tick=WAKE_TICK)

    assert not _ends_the_sleep(at_wake) and (at_wake.navigation is None or at_wake.navigation.target_set is None)
    assert after.navigation.target_set == beside and _ends_the_sleep(after)
    assert on_its_tile.navigation.target_set == AT and not _ends_the_sleep(on_its_tile)


@pytest.mark.parametrize("cause", ["hunger", "hit"])
def test_on_the_wake_tick_the_pass_chooses_and_on_the_next_the_step_follows(cause):
    rate = need_rates(_sleeper(_objective()))[0]
    if cause == "hunger":
        wake, body = WAKE_TICK, {}
    else:
        wake, body = WAKE_TICK + 3, {"hunger": 0.0, "hit_tick": WAKE_TICK + 2}
    at_wake, after = (_sleeper(_objective(), **body) for _ in range(2))
    if cause == "hunger":
        after = replace(after, biological=replace(after.biological, hunger=PRESSING + rate))

    assert weighs_now(at_wake, wake, woken_ids(_state([at_wake], wake))), "the pass runs on the tick the scheduler wakes it"
    assert not weighs_now(at_wake, wake, frozenset()), "control: the pass weighs the wake only through the set it is handed"
    assert DeterministicScheduler._is_need_woken(at_wake, _state([at_wake], wake), "ENTITY_ACT")
    assert DeterministicScheduler._is_need_woken(after, _state([after], wake + 1), "ENTITY_ACT")
    at_wake_step = _decision(_objective(), tick=wake, **body)
    assert not _ends_the_sleep(at_wake_step) and (at_wake_step.navigation is None or at_wake_step.navigation.target_set is None), "the sleep stands, the body stays"
    assert _ends_the_sleep(_decision(_objective(), tick=wake + 1, **{**body, **({"hunger": PRESSING + rate} if cause == "hunger" else {})}))


def test_hunger_that_crosses_the_hold_after_the_check_waits_for_the_next_check():
    hold = interruption_settings().holds["sleep"]
    just_under = hold - need_rates(_sleeper(_objective()))[0] / 2
    over = _sleeper(_objective(), hunger=just_under + need_rates(_sleeper(_objective()))[0])

    assert over.biological.hunger >= hold and not woke_last_tick(over, WAKE_TICK + 1)
    assert not _ends_the_sleep(_decision(_objective(), hunger=over.biological.hunger))


def test_a_hit_sleeper_with_an_enemy_beside_it_still_acts_on_the_wake_tick():
    enemy = hero(2, (AT[0] + 1.0, AT[1]), action=None, project=False)
    enemy = replace(enemy, kind="goblin", identity=replace(enemy.identity, faction=Faction.MONSTER_HORDE),
                    task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))

    update = _decision(_objective(), tick=WAKE_TICK + 3, neighbors=(enemy,), hunger=0.0, hit_tick=WAKE_TICK + 2)

    acts = None if update.task is None else update.task.payload_set.get("action")
    moves = None if update.navigation is None else update.navigation.target_set
    assert acts not in (None, "REST", "SLEEP") or moves not in (None, FAR), update


SERVED = {"action": "REST", "target_id": BED_ID, "outcome": "SUCCESS"}


def _at_the_bed(status, *, gold=30, payload=SERVED, lodged=True, debt=90.0):
    body = _sleeper(_objective(target=str(BED_ID)), goal=GoalKind.FATIGUE, debt=debt, payload=payload, hunger=0.0)
    project = body.strategic.projects["p1"]
    project = replace(project, objectives=[replace(project.objectives[0], status=status)])
    return replace(body, navigation=replace(body.navigation, position=FAR, lodged_in=BED_ID if lodged else None), inventory=replace(body.inventory, gold=gold),
                   strategic=replace(body.strategic, projects={"p1": project}))


def _step(body):
    state = _state([body], WAKE_TICK)
    return TacticalDecisionSystem.evaluate_entity_intent(state.to_readonly(), state.entities[1], [], 0.0)


def _rest_act(update):
    return update.task is not None and update.task.payload_set.get("action") == "REST"


@pytest.mark.parametrize("status", [ObjectiveStatus.RESOLVED, ObjectiveStatus.ACTIVE])
@pytest.mark.parametrize("gold", [0, 30])
def test_a_lodger_keeps_the_served_rest_it_holds(status, gold):
    update = _step(_at_the_bed(status, gold=gold))

    assert update.task is None and (update.strategic is None or not update.strategic.projects_add_or_update)  # no new act, no way-closed end


def test_the_same_body_not_lodged_or_holding_an_unserved_rest_is_given_one():
    assert _rest_act(_step(_at_the_bed(ObjectiveStatus.ACTIVE, lodged=False)))
    assert _rest_act(_step(_at_the_bed(ObjectiveStatus.RESOLVED, payload={"action": "REST", "target_id": BED_ID})))


def test_a_lodger_with_an_active_rest_objective_still_ends_its_project_once_rested():
    body = _at_the_bed(ObjectiveStatus.ACTIVE, payload=SERVED, debt=20.0)
    k = kernel([body], extra_buildings={BED_ID: BuildingState(id=BED_ID, kind="home", position=FAR, functional=True, beds=1)})
    try:
        seen = []
        for _ in range(400):
            e = k._state.entities[1]
            project = e.strategic.projects.get("p1")
            seen.append((k._state.tick, e.navigation.lodged_in, e.task.payload == SERVED, None if project is None else project.objectives[0].status,
                         None if project is None else project.status, round(e.biological.sleep_debt, 1), e.inventory.gold))
            k.tick_once()
        assert any(row[1] == BED_ID and row[2] and row[3] == ObjectiveStatus.ACTIVE for row in seen), ("non-vacuity: no served rest under an ACTIVE objective", seen[:5])
        assert seen[-1][4] == ProjectStatus.COMPLETED, seen[::40] + seen[-3:]
    finally:
        k.shutdown()


@pytest.mark.parametrize("source", ["pipeline", "emptied"])
def test_the_pipeline_hands_the_woken_body_to_the_strategic_pass(monkeypatch, source):
    """A real Kernel tick: the pipeline asks the engine who wakes and passes the ids in; with an empty set the pass would not see the sleeper."""
    seen, original = [], StrategicIntelligenceSystem.fused_strategic_pass

    def recording(state, update, cadence=None, woken=frozenset(), sleepers=frozenset()):
        seen.append((state.tick, woken))
        return original(state, update, cadence=cadence, woken=woken, sleepers=sleepers)

    monkeypatch.setattr(StrategicIntelligenceSystem, "fused_strategic_pass", staticmethod(recording))
    if source == "emptied":   # control: the set comes from the pipeline's own call, so emptying that call empties what the pass gets
        monkeypatch.setattr("src.engine.pipeline.woken_ids", lambda state: frozenset())
    k = kernel([_sleeper(_objective())])
    try:
        object.__setattr__(k.state, "tick", WAKE_TICK)   # the body is asleep on the tick it is staged, and this tick checks it
        k.tick_once()
    finally:
        k.shutdown()

    assert seen == [(WAKE_TICK, frozenset({1}) if source == "pipeline" else frozenset())]
