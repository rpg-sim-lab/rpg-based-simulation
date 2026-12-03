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
    category: RewardCategory
    xp_multiplier: int      # Multiplier against evolution_level; kill_xp_per_victim_level[category] in data/content/progression/progression_settings.yaml
    gold_multiplier: int    # Multiplier against evolution_level; MONSTER=5, HERO=50, else=0
    gold_eligible: bool
    source: str             # e.g. "EntityRole.MONSTER"


@dataclass(frozen=True)
class _RewardBase:
    """A reward classification without its XP multiplier, which is data (``kill_xp_per_victim_level``, read at classify time)."""
    category: RewardCategory
    gold_multiplier: int
    gold_eligible: bool
    source: str


def _with_xp(base: _RewardBase) -> RewardClassification:
    """``base`` with its XP multiplier from data/content/progression/progression_settings.yaml (no code default)."""
    from src.content.progression_settings import progression_settings
    return RewardClassification(
        category=base.category,
        xp_multiplier=progression_settings().kill_xp_per_victim_level[base.category.value],
        gold_multiplier=base.gold_multiplier,
        gold_eligible=base.gold_eligible,
        source=base.source,
    )


class CombatRewardClassificationService:
    """
    Owns all entity-role -> reward-category mapping.
    Reads entity role. Does not mutate any state.
    The XP multiplier per category is data (kill_xp_per_victim_level, data/content/progression/progression_settings.yaml).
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
        return _with_xp(cls._CLASSIFICATIONS.get(entity_role, cls._NONE_CLASSIFICATION))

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
        if hostile:  # outside the try: a missing progression settings record raises, never falls through to the role fallback
            return _with_xp(cls._RELATION_PROJECTION)
        # Step 2: legacy EntityRole fallback — reached when factions are not hostile
        # or when the relation service is unavailable.
        try:
            role = EntityRole(defender.identity.role)
        except ValueError:
            return _with_xp(cls._NONE_CLASSIFICATION)
        return cls.classify(role)
