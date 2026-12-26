from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.quests import QuestKind, QuestState, QuestStatus
from src.content.guild_affinity import guild_settings
from src.core.strategic import ProjectEnd, ProjectStatus, end_record, is_live_project
from src.core.updates import EntityUpdate, StrategicUpdate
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
    """Progress every explore quest whose place the body is at when this tick's movement is over, however it got there."""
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


def _expire_quests(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
    """End every live unfinished quest of a live body that has reached its deadline (`quest_expiry_ticks` after it was taken), current or not.

    Progress made this tick wins: a quest with an update this tick is left for the next. The end is written on the copy the strategic pass staged,
    and current project and objective are cleared only when this quest holds them after that pass."""
    limit = guild_settings().quest_expiry_ticks
    entity_updates = dict(update.entity_updates)
    for e_id in sorted(state.entities):
        entity = state.entities[e_id]
        if not entity.combat.alive:
            continue
        due = sorted(p.id for p in entity.strategic.projects.values() if isinstance(p, QuestState) and state.tick - p.created_tick >= limit)
        if not due:
            continue
        ent_upd = entity_updates.get(e_id) or EntityUpdate(entity_id=e_id)
        progressed = set() if not ent_upd.quest else {q.quest_id for q in (ent_upd.quest.multi_updates or [ent_upd.quest])}
        staged = ent_upd.strategic or StrategicUpdate()
        copies = {p.id: p for p in staged.projects_add_or_update}
        ended = {}
        for quest_id in due:
            record = copies.get(quest_id, entity.strategic.projects[quest_id])
            if quest_id not in progressed and is_live_project(record) and record.quest_status == QuestStatus.ACTIVE:
                ended[quest_id] = end_record(record, ProjectStatus.ABANDONED, ProjectEnd.EXPIRED, state.tick)
        if not ended:
            continue
        current = staged.current_project_id_set if staged.current_project_id_set is not None else entity.strategic.current_project_id
        written = [p for p in staged.projects_add_or_update if p.id not in ended] + [ended[i] for i in sorted(ended)]
        staged = replace(staged, projects_add_or_update=written,
                         current_project_id_set="" if current in ended else staged.current_project_id_set,
                         current_objective_id_set="" if current in ended else staged.current_objective_id_set)
        entity_updates[e_id] = replace(ent_upd, strategic=staged)
    return replace(update, entity_updates=entity_updates) if entity_updates != update.entity_updates else update


class QuestRewardPhase:
    """
    Reads explore arrivals, ends overdue quests, then converts quest completion/retry state into authoritative reward intents.

    Does not directly mutate inventory or XP.
    ResourceTransactionPhase decides final success.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Enforce quest rewards.
        """
        update = _add_explore_arrivals(state, update)
        update = _expire_quests(state, update)
        update = QuestResolutionSystem.enforce(state, update)
        update = QuestOpportunityRewardSystem.enforce(state, update)
        return update
