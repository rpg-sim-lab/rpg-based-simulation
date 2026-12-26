"""TCK-20261227-A-QUEST-THAT-ENDED-IS-NOT-PAID-BY-A-LATER-KILL, in the real kernel: a body whose one-kill hunt ended kills the quarry and gets no
coin from the hall's treasury and no quest progress. The control is the same hunt live: it is paid.

The quarry stands beside the body with 1 hp, and the body holds a chosen fight with it.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Tuple

import pytest

from src.core.enums import Faction
from src.core.quests import QuestKind, QuestState, QuestStatus, RewardState
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.core.strategic import ProjectEnd, ProjectStatus, end_record
from src.core.treasury import treasury_key
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("mechanic_scenario")]

BODY, QUARRY, HALL, SEED = 1, 2, 100, 42
TICKS = 30
REWARD = RewardState(xp=33, gold=20)
TREASURY = 100.0
FLAGS = {"no_frame_pacing": True, "no_replay": True}
KEY = treasury_key(Faction.TOWN_COUNCIL)


def _hunt() -> QuestState:
    return QuestState(id="hunt", kind="quest", status=ProjectStatus.ACTIVE, quest_kind=QuestKind.HUNT, quest_status=QuestStatus.ACTIVE,
                      goal_value=1.0, reward=REWARD, source_building_id=HALL, metadata={"target_kind": "goblin"})


def _world(kind: str) -> AuthoritativeState:
    body = make_entity(BODY, kind=kind, pos=(21.0, 20.0), faction=Faction.TOWN_COUNCIL, hp=300, max_hp=300, atk=50, readiness=100, attack_range=1)
    quarry = make_entity(QUARRY, kind="goblin", pos=(20.0, 20.0), faction=Faction.MONSTER_HORDE, hp=1, max_hp=100, atk=1, readiness=0)
    hall = BuildingState(id=HALL, kind="town_hall", position=(80.0, 80.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 120, 120), owner_faction_id=Faction.TOWN_COUNCIL)
    return make_state(entities=[choosing(body, QUARRY), quarry], seed=SEED, buildings=[hall], regions={region.id: region},
                      town_center=(80.0, 80.0), world_time=DAY_WORLD_TIME, global_resources={KEY: TREASURY})


def _holding(state: AuthoritativeState, record: QuestState) -> AuthoritativeState:
    body = state.entities[BODY]
    strategic = replace(body.strategic, projects={**body.strategic.projects, record.id: record})
    return replace(state, entities={**state.entities, BODY: replace(body, strategic=strategic)})


def _row(state: AuthoritativeState) -> Tuple[bool, int, float, QuestStatus, float]:
    """(the quarry lives, the body's coin, the treasury, the hunt's quest status, its progress)."""
    quarry = state.entities.get(QUARRY)
    body = state.entities[BODY]
    hunt = body.strategic.projects["hunt"]
    return (quarry is not None and quarry.combat.alive, body.inventory.gold, state.global_resources[KEY], hunt.quest_status, hunt.current_value)


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_kill_pays_nothing_for_a_hunt_that_ended(kind: str) -> None:
    """Both arms kill the quarry; only the live hunt is advanced and paid."""
    ended = end_record(_hunt(), ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, 1)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert _row(state)[0], "the quarry is alive before the first tick"
        assert state.entities[BODY].strategic.projects["hunt"].status == (ProjectStatus.ABANDONED if arm == "treatment" else ProjectStatus.ACTIVE)
        return True

    result = run_with_control(lambda: _world(kind), ticks=TICKS, seed=SEED, flags=FLAGS, observe=_row, check_setup=check_setup,
                              stage_treatment=lambda s: _holding(s, ended), stage_control=lambda s: _holding(s, _hunt()))

    coin = result.treatment.initial_state.entities[BODY].inventory.gold
    alive, gold, treasury, status, progress = result.control.observed
    assert not alive, "control: the body kills the quarry"
    assert (gold, treasury, status) == (coin + REWARD.gold, TREASURY - REWARD.gold, QuestStatus.REWARDED), result.control.observed

    alive, gold, treasury, status, progress = result.treatment.observed
    assert not alive, "the body kills the quarry here too"
    assert (gold, treasury, status, progress) == (coin, TREASURY, QuestStatus.ACTIVE, 0.0), result.treatment.observed
