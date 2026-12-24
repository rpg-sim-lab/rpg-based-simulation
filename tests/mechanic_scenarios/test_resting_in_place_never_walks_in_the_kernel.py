"""TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS through the real kernel: a body moved off the tile its rest-here record was made on rests where it now is, for two species.

A sleep is followed until the body wakes and its record completes; recovering never ends (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES), so it is followed for a fixed span. The control switches the rule off."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.models.inventory import ItemStack
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.content.activity_settings import is_rested_enough
from src.core.state import AuthoritativeState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine import tactical_objective
from src.systems.strategic_systems import intelligence
from tests.helpers.scenario import run_scenario

BODY = 1
AT, OLD_TILE, TOWN = (10.0, 10.0), (14.0, 10.0), (30.0, 30.0)
SPAN = {GoalKind.FATIGUE: 400, GoalKind.RECOVER: 20}  # a debt of 30 falls 0.1 a tick asleep, so the wake (below 5) is about 250 ticks in
MIN_RESTING_TICKS = 10
CASES = [pytest.param(species, goal, id=f"{species}-{goal.value}") for species in ("human", "wolf") for goal in SPAN]


def _moved_body(species, goal) -> AuthoritativeState:
    hurt, tired = (20, 0.0) if goal == GoalKind.RECOVER else (100, 30.0)
    body = (V2EntityBuilder(BODY).kind(species).location(*AT).identity(faction=Faction.HERO_GUILD).combat(hp=hurt, max_hp=100, alive=True, readiness=100.0)
            .lifecycle(active=True).biological(hunger=0.0, sleep_debt=tired).build())
    body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id="wood", quantity=1)]))
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=OLD_TILE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=goal, status=ProjectStatus.ACTIVE, score=60.0, objectives=[objective], active_objective_id="o1")
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    return AuthoritativeState(tick=1, seed=42, entities={BODY: body}, town_center=TOWN, world_time=0)


def _position(state):
    return state.entities[BODY].navigation.position


def _run(species, goal):
    return run_scenario(_moved_body(species, goal), ticks=SPAN[goal], observe=_position, trace=_position,
                        until=lambda state: state.entities[BODY].strategic.projects["p1"].status != ProjectStatus.ACTIVE)


@pytest.mark.parametrize(("species", "goal"), CASES)
def test_a_moved_body_resting_in_place_is_still_on_its_tile_when_the_rest_ends(species, goal):
    run = _run(species, goal)

    assert set(run.trace) == {AT} and run.observed == AT
    if goal == GoalKind.FATIGUE:
        assert run.first_tick is not None, "the sleep did not end inside the span"
        assert run.final_state.entities[BODY].strategic.projects["p1"].status == ProjectStatus.COMPLETED
        assert is_rested_enough(run.final_state.entities[BODY].biological.sleep_debt), "the record ended before the wake"


@pytest.mark.parametrize(("species", "goal"), CASES)
def test_control_without_the_rule_the_body_walks_off_its_tile(species, goal, monkeypatch):
    monkeypatch.setattr(intelligence, "is_rest_here", lambda objective: False)
    monkeypatch.setattr(tactical_objective, "is_rest_here", lambda objective: False)

    assert set(_run(species, goal).trace) != {AT}


MINE = (60.0, 10.0)  # farther than any body gets in the span, so a walk that goes on is still going at its end


def _walking_body(species, held):
    """A body on a walk to a far place with no project yet, in one of the two shapes the game makes: a plain walk (a stored target on an idle body), or the held ``KEEP_WALKING`` move that re-issues it."""
    state = _moved_body(species, GoalKind.RECOVER)
    body = state.entities[BODY]
    body = replace(body, strategic=replace(body.strategic, projects={}, current_project_id=None, current_objective_id=None))
    navigation = replace(body.navigation, target=MINE, movement_mode=MovementMode.WANDER, target_gated=True,
                         target_purpose=purpose_of(body, None, MovementMode.WANDER))
    task = TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": MINE, "reason": "KEEP_WALKING"}) if held else body.task
    return replace(state, entities={BODY: replace(body, navigation=navigation, task=task)})


@pytest.mark.parametrize("held", [False, True], ids=["plain_walk", "keep_walking"])
@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_walking_body_that_chooses_to_rest_where_it_stands_stops_there(species, held):
    def rests(state):
        chosen = _moved_body(species, GoalKind.RECOVER).entities[BODY].strategic
        return replace(state, entities={BODY: replace(state.entities[BODY], strategic=chosen)})

    def position_and_record(state):
        return _position(state), state.entities[BODY].strategic.current_project_id

    treatment = run_scenario(_walking_body(species, held), stage=rests, ticks=SPAN[GoalKind.RECOVER], observe=_position, trace=position_and_record,
                             until=lambda state: state.entities[BODY].strategic.current_project_id != "p1")
    resting = [position for position, current in treatment.trace if current == "p1"]

    assert len(resting) >= MIN_RESTING_TICKS, f"the rest record was current for only {len(resting)} ticks"
    # The movement phase runs before the strategic pass ends the walk, so the first tick may take one step.
    assert len(set(resting)) == 1 and abs(resting[0][0] - AT[0]) + abs(resting[0][1] - AT[1]) <= 1
    control = run_scenario(_walking_body(species, held), ticks=len(resting), observe=_position, trace=_position).trace
    assert len(set(control[len(control) // 2:])) > 1 and control[-1] != MINE, "the setup does not keep walking without the rest"
