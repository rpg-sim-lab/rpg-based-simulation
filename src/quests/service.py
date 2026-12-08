from __future__ import annotations
from dataclasses import replace
from src.core.quests import QuestState, QuestStatus
from src.core.strategic import ProjectStatus, is_live_project

class QuestService:
    """
    Business logic for quest lifecycle management.
    Handles non-mutating calculations and state transitions.
    """
    
    @staticmethod
    def add_progress(quest: QuestState, delta: float) -> QuestState:
        """
        Produce a new QuestState with updated progress.
        Handles auto-completion if goal is met.
        """
        if quest.quest_status != QuestStatus.ACTIVE:
            # Cannot progress completed or rewarded quests
            return quest
            
        new_value = quest.current_value + delta
        new_status = quest.quest_status
        
        # Auto-complete check
        if new_value >= quest.goal_value:
            new_status = QuestStatus.COMPLETED
            
        return replace(
            quest,
            current_value=new_value,
            quest_status=new_status
        )

    @staticmethod
    def mark_rewarded(quest: QuestState) -> QuestState:
        """
        Transition a quest to REWARDED status.
        Ensures rewards can only be granted once.
        """
        if quest.quest_status not in (QuestStatus.COMPLETED, QuestStatus.REWARD_PENDING):
            # Only completed or pending quests can be rewarded
            return quest
            
        return replace(
            quest,
            quest_status=QuestStatus.REWARDED
        )

    @staticmethod
    def close_rewarded(quest: QuestState) -> QuestState:
        """A rewarded quest's project record ends COMPLETED, so it no longer holds a live-project slot.

        Only a live record is closed: one already ended (ABANDONED at its owner's death) is left as it was.
        """
        if quest.quest_status != QuestStatus.REWARDED or not is_live_project(quest):
            return quest
        return replace(quest, status=ProjectStatus.COMPLETED, suspended_since=None)

    @staticmethod
    def updated_record(quest: QuestState, progress_delta: float, status_set: QuestStatus | None) -> QuestState:
        """The quest after one update: its progress first, then an explicit status when the update sets one."""
        updated = QuestService.add_progress(quest, progress_delta)
        if status_set is not None:
            updated = replace(updated, quest_status=status_set)
        return updated
