from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.quests import QuestKind, QuestState, QuestStatus
from src.core.strategic import is_live_project
from src.core.updates import EntityUpdate
from src.engine.pipeline_phases.quest_opportunity_rewards import (
    QuestOpportunityRewardSystem,
)
from src.engine.quests import QuestResolutionSystem

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate


def _seeks_a_place(entity: EntityState) -> bool:
    """True when the body holds a live explore quest it has not completed."""
    return any(isinstance(p, QuestState) and p.quest_kind == QuestKind.EXPLORE and p.quest_status == QuestStatus.ACTIVE and is_live_project(p)
               for p in entity.strategic.projects.values())


def _add_explore_arrivals(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
    """Progress every explore quest whose place the body is at, however it got there. This runs after movement and before occupancy
    resolution, so a last step refused there for occupancy still counts as arrival."""
    seekers = sorted(e_id for e_id, entity in state.entities.items() if entity.combat.alive and _seeks_a_place(entity))
    entity_updates = dict(update.entity_updates)
    for e_id in seekers:
        entity = state.entities[e_id]
        ent_upd = entity_updates.get(e_id) or EntityUpdate(entity_id=e_id)
        if ent_upd.new_position is not None:
            entity = replace(entity, navigation=replace(entity.navigation, position=ent_upd.new_position))
        for arrival in QuestResolutionSystem.evaluate_explore(state, entity):
            if is_live_project(entity.strategic.projects[arrival.quest_id]):
                ent_upd = replace(ent_upd, quest=ent_upd.quest.merge(arrival) if ent_upd.quest else arrival)
                entity_updates[e_id] = ent_upd
    return replace(update, entity_updates=entity_updates) if entity_updates != update.entity_updates else update


class QuestRewardPhase:
    """
    Reads explore arrivals, then converts quest completion/retry state into authoritative reward intents.

    Does not directly mutate inventory or XP.
    ResourceTransactionPhase decides final success.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Enforce quest rewards.
        """
        update = _add_explore_arrivals(state, update)
        update = QuestResolutionSystem.enforce(state, update)
        update = QuestOpportunityRewardSystem.enforce(state, update)
        return update
