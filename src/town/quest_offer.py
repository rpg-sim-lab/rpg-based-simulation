"""What a guild hall can offer a body: a quest it can complete and dares, that the hall's holder can pay (EXCH-02; a reward is never minted).
The one bid function here is what both the offer at the hall and the pursuit of a held quest weigh."""
from __future__ import annotations

from typing import Any, Optional

from src.cognition.common_knowledge import believed_danger_level
from src.content.decision_settings import decision_settings
from src.content.guild_affinity import guild_settings
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.core.quests import QuestState
from src.core.strategic import (
    GoalKind,
    has_project_capacity,
    is_live_project,
    same_kind_record,
)
from src.core.treasury import balance
from src.economy.coin_want import coin_wanted
from src.engine.body_drives import drive_of
from src.engine.coin_reserve import coin_reserve
from src.engine.need_pull import need_is_pressing
from src.engine.perceived_neighbours import perceived_hostiles
from src.engine.place_tax import reward_payer
from src.engine.serves import keeps_coin
from src.engine.tactical_threat import need_yields
from src.progression.leveling import LevelingService
from src.quests.generator import level_candidates, reward_gold
from src.quests.quest_value import QuestTerms, quest_bid


def can_take_quest(entity: Any) -> bool:
    """A quest pays coin, so only a body that keeps and trades coin takes one."""
    return keeps_coin(entity)


def quest_gated(entity: Any, state: Any) -> bool:
    """True while nothing about a quest is bid: a need is pressing, or a perceived hostile acts on the body."""
    return (need_is_pressing(entity.biological.hunger, entity.biological.sleep_debt)
            or need_yields(entity, perceived_hostiles(entity, state), state.tick))


def body_quest_bid(entity: Any, xp: int, gold: float, species: Optional[str], tiles: float) -> float:
    """The goal utility of a quest paying ``xp`` and ``gold`` to this body, ``tiles`` away; ``species`` is what it hunts, or None."""
    settings = guild_settings()
    reserve = float(coin_reserve() or 0)
    danger = 0.0 if species is None else believed_danger_level(entity, species) / (len(COMMON_KNOWLEDGE_DANGER_LEVELS) - 1)
    terms = QuestTerms(xp=xp, xp_needed=LevelingService.get_xp_required(entity.identity.evolution_level), gold=gold, reserve=reserve,
                       coin_want=coin_wanted(entity.inventory.gold, reserve, drive_of(entity, "wealth")), danger=danger, tiles=tiles)
    return quest_bid(terms, settings)


def _offer_bid_for(entity: Any, template: Any) -> float:
    species = template.target_kind if template.quest_kind == "HUNT" else None
    return body_quest_bid(entity, guild_settings().quest_reward_xp, reward_gold(template, entity.identity.evolution_level), species, 0.0)


def dares(entity: Any, template: Any) -> bool:
    """False for a quest the body would not pursue even next to it: its bid at no distance is under the winner floor."""
    return _offer_bid_for(entity, template) >= decision_settings().floor


def _room_for_a_quest(entity: Any) -> bool:
    """The body's own live hall visit holds no place here: the update that adds the quest also completes the visit (``GuildVisitPhase``)."""
    strategic = entity.strategic
    visit = same_kind_record(strategic.projects, GoalKind.GUILD, strategic.current_project_id)
    projects = strategic.projects if visit is None else {pid: p for pid, p in strategic.projects.items() if pid != visit.id}
    return has_project_capacity(projects, strategic.profile.max_active_projects)


def quest_budget(state: Any, entity: Any, building_id: Optional[int]) -> Optional[float]:
    """The coin the hall's holder can pay this body now, or None when no quest may be offered: the body keeps no coin, has no room for a
    project (its own hall visit not counted) or holds as many quests as it may, a need presses or a hostile acts, or the hall has no holder."""
    if not can_take_quest(entity) or not _room_for_a_quest(entity):
        return None
    held = sum(1 for p in entity.strategic.projects.values() if isinstance(p, QuestState) and is_live_project(p))
    if held >= guild_settings().quest_hold_max or quest_gated(entity, state):  # the gate reads the neighbours: after the checks on the body alone
        return None
    payer = reward_payer(state, building_id)
    return None if payer is None else balance(state.global_resources, payer)


def quest_offer_bid(state: Any, entity: Any, building_id: Optional[int]) -> float:
    """The best bid among the quests this hall could give the body now; 0 when it has none."""
    budget = quest_budget(state, entity, building_id)
    if budget is None:
        return 0.0
    level = entity.identity.evolution_level
    return max((_offer_bid_for(entity, t) for t in level_candidates(level) if reward_gold(t, level) <= budget and dares(entity, t)), default=0.0)
