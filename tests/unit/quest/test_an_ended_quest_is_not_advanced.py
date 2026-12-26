"""TCK-20261227-A-QUEST-THAT-ENDED-IS-NOT-PAID-BY-A-LATER-KILL: the kill rule advances a hunt only while its project record is live."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.quests import QuestKind, QuestState, QuestStatus, RewardState
from src.core.strategic import (
    ProjectEnd,
    ProjectStatus,
    StrategicComponent,
    end_record,
    suspend_record,
)
from src.core.updates import QuestUpdate
from src.engine.quests import QuestResolutionSystem

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("unit")]


def _hunt() -> QuestState:
    return QuestState(id="hunt", kind="quest", status=ProjectStatus.ACTIVE, quest_kind=QuestKind.HUNT, quest_status=QuestStatus.ACTIVE,
                      goal_value=1.0, reward=RewardState(xp=10, gold=5), metadata={"target_kind": "goblin"})


def _updates(quest: QuestState) -> list[QuestUpdate]:
    hero = V2EntityBuilder(entity_id=1).identity(role=EntityRole.HERO).build()
    hero = replace(hero, strategic=StrategicComponent(projects={quest.id: quest}))
    return QuestResolutionSystem.evaluate_combat_victory(hero, "goblin")


@pytest.mark.parametrize("record", [
    end_record(_hunt(), ProjectStatus.ABANDONED, ProjectEnd.SUSPENSION_EXPIRED, 5),
    end_record(_hunt(), ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, 5),
    end_record(_hunt(), ProjectStatus.ABANDONED, ProjectEnd.DEATH, 5),
    replace(_hunt(), status=ProjectStatus.COMPLETED),
], ids=["expired", "given_up", "death", "completed"])
def test_an_ended_hunt_gets_no_update(record: QuestState) -> None:
    """A record that ended gets no update, whatever ended it."""
    assert record.quest_status == QuestStatus.ACTIVE, "the row is only about a record that ended with its quest still ACTIVE"
    assert _updates(record) == []


@pytest.mark.parametrize("record", [_hunt(), suspend_record(_hunt(), 5)], ids=["active", "suspended"])
def test_a_live_hunt_is_advanced(record: QuestState) -> None:
    """The control: a live record, ACTIVE or SUSPENDED, is advanced."""
    assert [(u.quest_id, u.progress_delta) for u in _updates(record)] == [("hunt", 1.0)]
