"""What a guild hall can offer a body: a quest it can complete and the hall's holder can pay (EXCH-02; a reward is never minted)."""
from __future__ import annotations

from typing import Any, Optional

from src.content.guild_affinity import guild_settings
from src.core.quests import QuestState
from src.core.strategic import has_project_capacity, is_live_project
from src.core.treasury import balance
from src.engine.place_tax import reward_payer
from src.engine.serves import keeps_coin
from src.quests.generator import level_candidates, reward_gold


def can_take_quest(entity: Any) -> bool:
    """A quest pays coin, so only a body that keeps and trades coin takes one."""
    return keeps_coin(entity)


def quest_budget(state: Any, entity: Any, building_id: Optional[int]) -> Optional[float]:
    """The coin the hall's holder can pay this body now, or None when no quest may be offered: the body keeps no coin, has no room
    for a project, holds as many quests as it may, or the hall has no holder."""
    if not can_take_quest(entity) or not has_project_capacity(entity.strategic.projects, entity.strategic.profile.max_active_projects):
        return None
    held = sum(1 for p in entity.strategic.projects.values() if isinstance(p, QuestState) and is_live_project(p))
    if held >= guild_settings().quest_hold_max:
        return None
    payer = reward_payer(state, building_id)
    return None if payer is None else balance(state.global_resources, payer)


def has_quest_to_offer(state: Any, entity: Any, building_id: Optional[int]) -> bool:
    """True when the hall has a quest for this body's level that its holder can pay."""
    budget = quest_budget(state, entity, building_id)
    level = entity.identity.evolution_level
    return budget is not None and any(reward_gold(t, level) <= budget for t in level_candidates(level))
