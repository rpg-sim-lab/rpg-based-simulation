from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING
from src.core.enums import EntityRole, Faction

if TYPE_CHECKING:
    from src.core.state import EntityState, AuthoritativeState


class RewardCategory(Enum):
    NONE = "none"
    MONSTER_KILL = "monster_kill"
    HERO_KILL = "hero_kill"
    HOSTILE_CREATURE = "hostile_creature"


@dataclass(frozen=True)
class RewardClassification:
    """A defeated target's reward category, source and gold terms. It carries no XP since levelling step 2
    (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): kill XP reads level and power band (src/progression/combat_xp.py),
    never a role. The category and source still feed the REWARD_CATEGORY/REWARD_SOURCE trace keys; the gold fields have no reader in src (rpg-planner's gold follow-up)."""
    category: RewardCategory
    gold_multiplier: int    # Multiplier against evolution_level; MONSTER=5, HERO=50, else=0
    gold_eligible: bool
    source: str             # e.g. "EntityRole.MONSTER"


_RewardBase = RewardClassification  # the table entries below; one record now that the XP multiplier is gone


class CombatRewardClassificationService:
    """
    Owns all entity-role -> reward-category mapping.
    Reads entity role. Does not mutate any state. No XP: kill XP is src/progression/combat_xp.py::kill_xp (levelling step 2).
    Logic IDs: COMB-279, COMB-280, PROG-004, PROG-064
    """

    _CLASSIFICATIONS: dict[EntityRole, _RewardBase] = {
        EntityRole.MONSTER: _RewardBase(
            category=RewardCategory.MONSTER_KILL,
            gold_multiplier=5,
            gold_eligible=True,
            source="EntityRole.MONSTER",
        ),
        EntityRole.HERO: _RewardBase(
            category=RewardCategory.HERO_KILL,
            gold_multiplier=50,
            gold_eligible=True,
            source="EntityRole.HERO",
        ),
    }

    _NONE_CLASSIFICATION = _RewardBase(
        category=RewardCategory.NONE,
        gold_multiplier=0,
        gold_eligible=False,
        source="EntityRole.NONE",
    )

    _HOSTILE_CREATURE_CLASSIFICATION = _RewardBase(
        category=RewardCategory.HOSTILE_CREATURE,
        gold_multiplier=5,
        gold_eligible=True,
        source="hostile_relation",
    )

    _RELATION_PROJECTION = _RewardBase(
        category=RewardCategory.HOSTILE_CREATURE,
        gold_multiplier=5,
        gold_eligible=True,
        source="relation_projection",
    )

    @classmethod
    def classify(cls, entity_role: EntityRole) -> RewardClassification:
        return cls._CLASSIFICATIONS.get(entity_role, cls._NONE_CLASSIFICATION)

    @classmethod
    def classify_defeated_target(
        cls,
        attacker: EntityState,
        defender: EntityState,
        state: AuthoritativeState,
    ) -> RewardClassification:
        # Step 1: relation projection via FactionSemanticsService.
        # Uses the same hostility path as combat legality checks. RelationContext marks
        # this call as combat-engaged so contextual entities project hostile correctly.
        hostile = False
        try:
            from src.content_semantics.faction import (
                get_faction_id_str,
                get_faction_semantics_service,
            )
            from src.content_semantics.relation import RelationContext
            attacker_faction_id = get_faction_id_str(attacker)
            defender_faction_id = get_faction_id_str(defender)
            context = RelationContext(combat_engaged=True)
            svc = get_faction_semantics_service()
            hostile = svc.is_hostile_compat(attacker_faction_id, defender_faction_id, context)
        except Exception:
            pass
        if hostile:
            return cls._RELATION_PROJECTION
        # Step 2: legacy EntityRole fallback — reached when factions are not hostile
        # or when the relation service is unavailable.
        try:
            role = EntityRole(defender.identity.role)
        except ValueError:
            return cls._NONE_CLASSIFICATION
        return cls.classify(role)
