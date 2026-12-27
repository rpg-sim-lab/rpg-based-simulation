from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.content.guild_affinity import guild_settings
from src.core.inventory import InventoryService
from src.core.quests import QuestKind, QuestState, QuestStatus
from src.core.state import ItemStack
from src.core.strategic import (
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    is_live_project,
)
from src.core.treasury import balance
from src.core.updates import EntityUpdate, QuestUpdate, StrategicUpdate
from src.engine.pipeline_phases.quest_opportunity_rewards import (
    QuestOpportunityRewardSystem,
)
from src.engine.place_tax import reward_payer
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


def _payable(state: AuthoritativeState, entity: EntityState, quest: QuestState) -> bool:
    """True when the reward of ``quest`` would be accepted now: no payer pays experience only; else the payer's treasury covers the coin and the bag has room."""
    payer = reward_payer(state, quest.source_building_id)
    if payer is None:
        return True
    items = [ItemStack(item_id=item_id, quantity=1) for item_id in quest.reward.items]
    return balance(state.global_resources, payer) >= quest.reward.gold and InventoryService.can_add_items(entity.inventory, items)


def _with_retries(state: AuthoritativeState, entity: EntityState, ent_upd: EntityUpdate) -> EntityUpdate:
    """``ent_upd`` with a zero-progress update for every live unpaid quest of the body that can be paid now and has no update yet."""
    updated = set() if not ent_upd.quest else {q.quest_id for q in (ent_upd.quest.multi_updates or [ent_upd.quest])}
    for quest_id, quest in sorted(entity.strategic.projects.items()):
        if (isinstance(quest, QuestState) and quest.quest_status == QuestStatus.REWARD_PENDING and is_live_project(quest)
                and quest_id not in updated and _payable(state, entity, quest)):
            retry = QuestUpdate(quest_id=quest_id)
            ent_upd = replace(ent_upd, quest=ent_upd.quest.merge(retry) if ent_upd.quest else retry)
    return ent_upd


def _add_reward_retries(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
    """Have the reward rule try each unpaid quest of a live body again; none while the payment would be refused."""
    entity_updates = dict(update.entity_updates)
    for e_id in sorted(state.entities):
        entity = state.entities[e_id]
        if not entity.combat.alive:
            continue
        before = entity_updates.get(e_id) or EntityUpdate(entity_id=e_id)
        after = _with_retries(state, entity, before)
        if after is not before:
            entity_updates[e_id] = after
    return replace(update, entity_updates=entity_updates) if entity_updates != update.entity_updates else update


def _expired(records: list[ProjectState], tick: int) -> dict[str, ProjectState]:
    """The ended record of every record of ``records`` that is still a live unfinished or unpaid quest, by id."""
    return {r.id: end_record(r, ProjectStatus.ABANDONED, ProjectEnd.EXPIRED, tick) for r in records
            if isinstance(r, QuestState) and is_live_project(r) and r.runs_own_clock}


def _overdue(entity: EntityState, ent_upd: EntityUpdate, tick: int, limit: int) -> Optional[EntityUpdate]:
    """``ent_upd`` with the body's overdue unfinished or unpaid quests ended, or None when none is.

    Progress made this tick wins: a quest with an update this tick is left for the next. The end is written on the copy the strategic pass staged,
    and current project and objective are cleared only when an ended quest holds them after that pass."""
    due = sorted(p.id for p in entity.strategic.projects.values() if isinstance(p, QuestState) and tick - p.created_tick >= limit)
    if not due:
        return None
    progressed = set() if not ent_upd.quest else {q.quest_id for q in (ent_upd.quest.multi_updates or [ent_upd.quest])}
    staged = ent_upd.strategic or StrategicUpdate()
    copies = {p.id: p for p in staged.projects_add_or_update}
    ended = _expired([copies.get(quest_id, entity.strategic.projects[quest_id]) for quest_id in due if quest_id not in progressed], tick)
    if not ended:
        return None
    current = staged.current_project_id_set if staged.current_project_id_set is not None else entity.strategic.current_project_id
    staged = replace(staged, projects_add_or_update=[p for p in staged.projects_add_or_update if p.id not in ended] + list(ended.values()),
                     current_project_id_set="" if current in ended else staged.current_project_id_set,
                     current_objective_id_set="" if current in ended else staged.current_objective_id_set)
    return replace(ent_upd, strategic=staged)


def _expire_quests(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
    """End every live unfinished or unpaid quest of a live body that has reached its deadline (`quest_expiry_ticks` after it was taken), current or not."""
    limit = guild_settings().quest_expiry_ticks
    entity_updates = dict(update.entity_updates)
    for e_id in sorted(state.entities):
        entity = state.entities[e_id]
        if not entity.combat.alive:
            continue
        ended = _overdue(entity, entity_updates.get(e_id) or EntityUpdate(entity_id=e_id), state.tick, limit)
        if ended is not None:
            entity_updates[e_id] = ended
    return replace(update, entity_updates=entity_updates) if entity_updates != update.entity_updates else update


class QuestRewardPhase:
    """
    Reads explore arrivals, retries unpaid rewards, ends overdue quests, then converts quest completion/retry state into authoritative reward intents.

    Does not directly mutate inventory or XP.
    ResourceTransactionPhase decides final success.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Enforce quest rewards.
        """
        update = _add_explore_arrivals(state, update)
        update = _add_reward_retries(state, update)
        update = _expire_quests(state, update)
        update = QuestResolutionSystem.enforce(state, update)
        update = QuestOpportunityRewardSystem.enforce(state, update)
        return update
