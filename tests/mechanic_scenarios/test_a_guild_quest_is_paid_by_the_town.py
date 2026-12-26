"""TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD, PR 1, in the real kernel: a body takes a survey at the town hall, is walked to its place and is paid
from the holder's treasury. No coin appears or vanishes. The control is a treasury that cannot pay: nothing is offered.

Nothing pursues a quest yet, so the walk to the place is staged.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import Faction
from src.core.state import BuildingState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.treasury import balance, total_coin, treasury_key
from src.engine.place_tax import reward_payer
from src.town.quest_offer import can_take_quest
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import compile_world, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("mechanic_scenario")]

BODY, HALL, SEED = 1, 100, 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
KEY = treasury_key(Faction.TOWN_COUNCIL)


def _town(kind: str, gold: float):
    body = make_entity(BODY, kind=kind, pos=(48.0, 50.0), faction=Faction.TOWN_COUNCIL)
    hall = BuildingState(id=HALL, kind="town_hall", position=(50.0, 50.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 120, 120), owner_faction_id=Faction.TOWN_COUNCIL)
    return make_state(entities=[body], seed=SEED, buildings=[hall], regions={region.id: region}, town_center=(50.0, 50.0), global_resources={KEY: gold})


def _quest(state):
    return next((p for p in state.entities[BODY].strategic.projects.values() if p.kind == "quest"), None)


@pytest.mark.parametrize("kind", ["human", "elf"])
def test_a_survey_is_paid_from_the_holders_treasury(kind):
    taken = run_with_control(
        lambda: _town(kind, 100.0), ticks=30, seed=SEED, flags=FLAGS, observe=_quest, until=lambda s: _quest(s) is not None,
        stage_treatment=lambda s: s, stage_control=lambda s: replace(s, global_resources={KEY: 0.0}),
        check_setup=lambda s, arm: _quest(s) is None)
    assert taken.treatment.observed is not None
    assert taken.control.observed is None  # control: a holder that cannot pay offers nothing

    held = taken.treatment.final_state
    quest, body = _quest(held), held.entities[BODY]
    tx, ty = quest.metadata["target_pos"]
    walk = ProjectState(id="walk", kind=GoalKind.GUILD, status=ProjectStatus.ACTIVE, score=100.0, lock_until_tick=held.tick + 100,
                        objectives=[ObjectiveState(id="step", kind=ObjectiveKind.REACH_LOCATION, target_position=(tx, ty), status=ObjectiveStatus.ACTIVE)],
                        active_objective_id="step")
    body = replace(body, navigation=replace(body.navigation, position=(tx - 4.0, ty), target=None),
                   strategic=replace(body.strategic, projects={quest.id: quest, "walk": walk}, current_project_id="walk", current_objective_id="step"))
    near = replace(held, entities={BODY: body})

    paid = run_scenario(near, ticks=40, seed=SEED, flags=FLAGS, observe=lambda s: s, until=lambda s: _quest(s).quest_status.name == "REWARDED").observed

    assert _quest(paid).quest_status.name == "REWARDED"
    assert paid.global_resources[KEY] == near.global_resources[KEY] - quest.reward.gold
    assert paid.entities[BODY].inventory.gold == near.entities[BODY].inventory.gold + quest.reward.gold
    assert total_coin(paid) == total_coin(near)
    assert paid.entities[BODY].identity.evolution_points == near.entities[BODY].identity.evolution_points + 33


def test_a_body_is_offered_a_quest_at_the_town_hall_of_a_compiled_world():
    """A curious body looks at the places it knows first and visits the hall after: on this seed the quest is held at about tick 164."""
    state = compile_world("frontier_living_world", SEED)
    hall = next(b for b in state.buildings.values() if b.kind == "town_hall" and b.functional)
    holder = reward_payer(state, hall.id)
    body = next(e for _, e in sorted(state.entities.items()) if can_take_quest(e) and e.identity.faction == holder)
    body = replace(body, navigation=replace(body.navigation, position=hall.position, target=None))
    alone = replace(state, entities={body.id: body})  # no other body: a fight would take it away from the hall

    def quest(now):
        return next((p for p in now.entities[body.id].strategic.projects.values() if p.kind == "quest"), None)

    offered = run_scenario(alone, ticks=400, seed=SEED, flags=FLAGS, observe=quest, until=lambda s: quest(s) is not None).observed

    assert offered is not None, f"treasury {balance(state.global_resources, holder)} of {holder}, level {body.identity.evolution_level}"
    assert offered.source_building_id == hall.id
    assert offered.reward.gold <= balance(state.global_resources, holder)


@pytest.mark.parametrize("kind", ["human", "elf"])
def test_a_quest_record_that_is_not_current_moves_nobody(kind):
    taken = run_scenario(_town(kind, 100.0), ticks=30, seed=SEED, flags=FLAGS, observe=_quest, until=lambda s: _quest(s) is not None)
    assert taken.observed is not None
    held, quest = taken.final_state, taken.observed
    tx, ty = quest.metadata["target_pos"]
    body = held.entities[BODY]
    record = replace(quest, score=100.0, lock_until_tick=held.tick + 100)  # both arms: a record no other goal takes over from
    body = replace(body, navigation=replace(body.navigation, position=(tx - 4.0, ty), target=None),
                   strategic=replace(body.strategic, projects={quest.id: record}, current_project_id=None, current_objective_id=None))
    current = replace(body, strategic=replace(body.strategic, current_project_id=quest.id, current_objective_id=quest.active_objective_id))

    def closest(staged):
        run = run_scenario(replace(held, entities={BODY: staged}), ticks=15, seed=SEED, flags=FLAGS, observe=lambda s: s,
                           trace=lambda s: abs(s.entities[BODY].navigation.position[0] - tx) + abs(s.entities[BODY].navigation.position[1] - ty))
        return min(run.trace)

    assert closest(current) < 4.0  # control: as the current project the same record walks the body to its place
    assert closest(body) >= 4.0
