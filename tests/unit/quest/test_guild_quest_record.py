"""A guild quest's project record: a typed kind, and it ends when the quest is rewarded
(TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT).

Pursuing a held quest is not covered: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD.
"""

from __future__ import annotations

import pickle
from dataclasses import replace

import pytest

from src.certification.scenarios import ArenaInjector
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.quests import QuestKind, QuestState, QuestStatus
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ProjectKind,
    ProjectStatus,
    StrategicComponent,
    has_project_capacity,
)
from src.core.updates import EntityUpdate, QuestUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_schema import check_schema, dump_with_schema
from src.quests.generator import QuestGenerator
from src.systems.world_systems.quests import QuestGenerationSystem, QuestTemplate


def _quest(quest_id: str = "q1", **kw) -> QuestState:
    return QuestState(id=quest_id, kind=ProjectKind.QUEST, quest_kind=QuestKind.HUNT, goal_value=1.0, **kw)


def _apply(projects, quest_status, current: str | None = None):
    entity = V2EntityBuilder(entity_id=1).identity(role=EntityRole.HERO).build()
    strategic = StrategicComponent(projects=projects, current_project_id=current, current_objective_id="o1" if current else None)
    state = AuthoritativeState(tick=0, seed=1, entities={1: replace(entity, strategic=strategic)})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, quest=QuestUpdate(quest_id="q1", status_set=quest_status))})
    return ApplyPath.apply_generation(state, update).entities[1].strategic


def test_a_generated_guild_quest_has_a_typed_kind():
    quest = QuestGenerator.generate(7, 1, 100)
    assert quest is not None
    assert isinstance(quest.kind, GoalKind) and quest.kind == GoalKind.QUEST  # the goal that pursues it


def test_quest_to_project_builds_a_typed_kind():
    template = QuestTemplate(id="t1", kind="scar_investigation", title="T")
    kind = QuestGenerationSystem.quest_to_project(template, 100).kind
    assert isinstance(kind, ProjectKind) and kind == ProjectKind.QUEST


def test_the_certification_quest_battle_builds_a_typed_kind():
    state = ArenaInjector.build_quest_battle(AuthoritativeState(tick=0, seed=1, entities={}))
    kind = state.entities[11].strategic.projects["test_hunt"].kind
    assert isinstance(kind, ProjectKind) and kind == ProjectKind.QUEST


def test_a_rewarded_quest_ends_completed_and_frees_its_slot():
    projects = {"q1": _quest(), "q2": _quest("q2"), "q3": _quest("q3")}
    assert not has_project_capacity(projects, 3)
    strategic = _apply(projects, QuestStatus.REWARDED)
    assert strategic.projects["q1"].status == ProjectStatus.COMPLETED
    assert strategic.projects["q2"].status == ProjectStatus.ACTIVE
    assert has_project_capacity(strategic.projects, 3)


@pytest.mark.parametrize("status", [QuestStatus.COMPLETED, QuestStatus.REWARD_PENDING])
def test_an_unpaid_quest_stays_live_so_the_reward_can_be_retried(status):
    assert _apply({"q1": _quest()}, status).projects["q1"].status == ProjectStatus.ACTIVE


def test_an_abandoned_record_is_not_reopened_or_completed():
    strategic = _apply({"q1": _quest(status=ProjectStatus.ABANDONED)}, QuestStatus.REWARDED)
    assert strategic.projects["q1"].status == ProjectStatus.ABANDONED


def test_a_rewarded_current_quest_clears_the_current_project_and_objective():
    strategic = _apply({"q1": _quest()}, QuestStatus.REWARDED, current="q1")
    assert strategic.current_project_id is None and strategic.current_objective_id is None


def test_rewarding_another_quest_keeps_the_current_one():
    strategic = _apply({"q1": _quest(), "q2": _quest("q2")}, QuestStatus.REWARDED, current="q2")
    assert strategic.current_project_id == "q2" and strategic.current_objective_id == "o1"


def test_the_same_input_gives_the_same_records():
    assert _apply({"q1": _quest()}, QuestStatus.REWARDED).projects == _apply({"q1": _quest()}, QuestStatus.REWARDED).projects


def _step(state: AuthoritativeState, **quest_update) -> AuthoritativeState:
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, quest=QuestUpdate(quest_id="q1", **quest_update))})
    return ApplyPath.apply_generation(state, update)


def _state_holding(quest: QuestState) -> AuthoritativeState:
    entity = V2EntityBuilder(entity_id=1).identity(role=EntityRole.HERO).build()
    return AuthoritativeState(tick=0, seed=1, entities={1: replace(entity, strategic=StrategicComponent(projects={quest.id: quest}))})


def test_the_record_stays_active_until_the_reward_and_then_ends_completed():
    state = _state_holding(_quest())
    seen = []
    for change in ({"progress_delta": 1.0}, {"status_set": QuestStatus.REWARD_PENDING}, {"status_set": QuestStatus.REWARDED}):
        state = _step(state, **change)
        record = state.entities[1].strategic.projects["q1"]
        seen.append((record.quest_status, record.status))
    assert seen == [
        (QuestStatus.COMPLETED, ProjectStatus.ACTIVE),
        (QuestStatus.REWARD_PENDING, ProjectStatus.ACTIVE),
        (QuestStatus.REWARDED, ProjectStatus.COMPLETED),
    ]


def test_a_completed_typed_quest_record_survives_a_checkpoint_round_trip():
    state = _step(_state_holding(_quest()), status_set=QuestStatus.REWARDED)
    payload, schema = dump_with_schema(state)
    check_schema(schema)
    loaded = pickle.loads(payload)
    record = loaded.entities[1].strategic.projects["q1"]
    assert record == state.entities[1].strategic.projects["q1"]
    assert isinstance(record.kind, ProjectKind) and record.status == ProjectStatus.COMPLETED
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(state)
