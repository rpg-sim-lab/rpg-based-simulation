from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_affinity import guild_settings
from src.content.guild_schema import QuestTemplateDefinition
from src.core.enums import Domain
from src.core.quests import QuestKind, QuestState, QuestStatus, RewardState
from src.core.strategic import (
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    GoalKind,
)
from src.platform.rng import DeterministicRNG


@dataclass(frozen=True, slots=True)
class QuestPressureProfile:
    """
    Ephemeral, read-time-derived pressure signals used to WEIGHT (never gate) quest
    template selection. Computed fresh on every GuildAction.visit() call from durable
    RegionState/ResourceNodeState fields -- this profile itself is never persisted
    (mirrors how `Opportunity` in src/world/providers/resources.py is a derived
    read-model, not durable state; see docs/mechanics/05_world_evolution.md for the
    underlying durable trauma/hazard fields and the "Derived Scarcity Ratio"
    subsection for the scarcity-ratio formula).

    All fields are conventionally in [0.0, 1.0]. The all-zero default is the neutral
    profile: it must reduce selection to today's exact uniform rng.choice() behavior
    (see QuestGenerator.generate()'s "collapse to legacy path" check).
    """
    trauma: float = 0.0
    hazard: float = 0.0
    scarcity: float = 0.0

# Maps each QuestKind to the QuestPressureProfile field it is weighted by.
# EXPLORE has no directional pressure driver -- it stays at baseline weight,
# which is also what keeps a genuinely neutral profile perfectly uniform.
PRESSURE_AFFINITY: Dict[QuestKind, str] = {
    QuestKind.HUNT: "trauma",
    QuestKind.BOUNTY: "trauma",
    QuestKind.LIBERATE: "hazard",
    QuestKind.GATHER: "scarcity",
    QuestKind.EXPLORE: "none",
}


def quest_templates() -> List[QuestTemplateDefinition]:
    """The templates of the warmed catalog, in file order (the draw order)."""
    return list(warmed_catalog().quest_templates.values())


def level_candidates(level: int) -> List[QuestTemplateDefinition]:
    """The templates of this level's band that have a progress rule: EXPLORE, and HUNT with a species to kill."""
    return [t for t in quest_templates()
            if t.min_level <= level <= t.max_level and (t.quest_kind == "EXPLORE" or (t.quest_kind == "HUNT" and t.target_kind))]


def reward_gold(template: QuestTemplateDefinition, level: int) -> int:
    """The coin the template pays at `level`: 10% more for each level above its minimum."""
    return int(template.base_gold * (1.0 + (level - template.min_level) * 0.1))


def _open_tile_near(point: tuple[float, float], is_open: Callable[[tuple[int, int]], bool], snap: int) -> Optional[tuple[int, int]]:
    """The open tile nearest `point` within `snap` tiles each way, or None."""
    x, y = int(point[0]), int(point[1])
    offsets = sorted(((dx, dy) for dx in range(-snap, snap + 1) for dy in range(-snap, snap + 1)), key=lambda o: (abs(o[0]) + abs(o[1]), o))
    return next(((x + dx, y + dy) for dx, dy in offsets if is_open((x + dx, y + dy))), None)


def _objective_for(
    template: QuestTemplateDefinition, rng: DeterministicRNG, draw_key: tuple[int, int],
    origin_pos: Optional[tuple[float, float]], is_open: Optional[Callable[[tuple[int, int]], bool]],
) -> Optional[tuple[Dict[str, Any], Optional[ObjectiveState]]]:
    """The quest's metadata and objective, or None when an EXPLORE target has no open tile in reach.

    EXPLORE: a place at a seeded angle and distance from `origin_pos` (draws sub_id 1 and 2, apart from the template draw).
    HUNT: the species to kill, read by `QuestResolutionSystem.evaluate_combat_victory`."""
    tick, level = draw_key  # the quest id and the draws are keyed on these
    quest_id = f"{template.id}_{tick}"
    if template.quest_kind == "HUNT" and template.target_kind:
        # A walk to where the species is seen; the quest goal sets the place. The fight is the engage goal's and the kill counts wherever it happens.
        objective = ObjectiveState(id=f"{quest_id}_reach", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE)
        return {"target_kind": template.target_kind}, objective
    if template.quest_kind != "EXPLORE" or origin_pos is None:
        return {}, None
    settings = guild_settings()
    angle = rng.get_float(Domain.QUEST, tick, level, sub_id=1) * 2.0 * math.pi
    dist = settings.explore_min_distance + rng.get_float(Domain.QUEST, tick, level, sub_id=2) * (settings.explore_max_distance - settings.explore_min_distance)
    target = (origin_pos[0] + dist * math.cos(angle), origin_pos[1] + dist * math.sin(angle))
    if is_open is not None:
        tile = _open_tile_near(target, is_open, settings.explore_target_snap_tiles)
        if tile is None:
            return None
        target = (float(tile[0]), float(tile[1]))
    return {"target_pos": target}, ObjectiveState(id=f"{quest_id}_reach", kind=ObjectiveKind.REACH_LOCATION, target_position=target, status=ObjectiveStatus.ACTIVE)


def _offerable(
    level: int, max_gold: Optional[float], dares: Optional[Callable[[QuestTemplateDefinition], bool]], existing_ids: Set[str] | None,
) -> list[QuestTemplateDefinition]:
    """The level's templates the giver can pay, the taker dares and it does not hold."""
    return [t for t in level_candidates(level)
            if (max_gold is None or reward_gold(t, level) <= max_gold) and (dares is None or dares(t)) and not (existing_ids and t.id in existing_ids)]


class QuestGenerator:
    """
    Deterministic quest generator based on hero level and world state.
    """

    @staticmethod
    def _pressure_weight(template: QuestTemplateDefinition, profile: Optional["QuestPressureProfile"]) -> float:
        if profile is None:
            return 1.0
        signal_name = PRESSURE_AFFINITY.get(QuestKind[template.quest_kind], "none")
        if signal_name == "none":
            return 1.0
        signal_value = getattr(profile, signal_name, 0.0)
        return 1.0 + guild_settings().quest_pressure_weight_scale * max(0.0, min(1.0, signal_value))

    @staticmethod
    def generate(
        seed: int,
        level: int,
        tick: int,
        existing_ids: Set[str] | None = None,
        pressure_profile: Optional["QuestPressureProfile"] = None,
        origin_pos: Optional[tuple[float, float]] = None,
        max_gold: Optional[float] = None,
        is_open: Optional[Callable[[tuple[int, int]], bool]] = None,
        dares: Optional[Callable[[QuestTemplateDefinition], bool]] = None,
    ) -> Optional[QuestState]:
        """
        Generate a level-appropriate quest deterministically.

        `max_gold` drops templates the giver cannot pay, `dares` those the taker would not pursue. `origin_pos` is where an EXPLORE place is measured from; without it the quest names no place
        and carries no objective. `is_open` moves that place to an open tile; with none within reach, nothing is offered.
        """
        # 1. Filter by level band, pay, what the taker dares and what it holds
        candidates = _offerable(level, max_gold, dares, existing_ids)

        if not candidates:
            return None

        # 2. Select template using DeterministicRNG.
        rng = DeterministicRNG(seed)
        weights = [QuestGenerator._pressure_weight(t, pressure_profile) for t in candidates]

        # Collapse-to-legacy-path guarantee: when the profile is None, or every candidate
        # resolves to the same weight (neutral profile, or a level band where no candidate's
        # QuestKind has a live pressure affinity), draw with the exact same rng.choice() call
        # as before this ticket -- byte-identical distribution, not just "approximately
        # uniform." Only diverge to the weighted draw when pressure actually differentiates
        # the candidates.
        if pressure_profile is None or len(set(weights)) == 1:
            template = rng.choice(Domain.QUEST, tick, level, candidates)
        else:
            template = rng.weighted_choice(Domain.QUEST, tick, level, candidates, weights)

        # 3. Scale rewards and goal
        scaled_goal = round(template.base_goal * (1.0 + (level - template.min_level) * 0.05), 1)
        settings = guild_settings()
        
        # 3b. What the quest asks of the body: an explore place or a species to kill.
        quest_kind = QuestKind[template.quest_kind]
        quest_id = f"{template.id}_{tick}"
        asked = _objective_for(template, rng, (tick, level), origin_pos, is_open)
        if asked is None:
            return None
        quest_metadata, objective = asked

        # 4. Build QuestState
        # ID is template_id + tick to ensure uniqueness if needed,
        # but in strategic state we use ID as key.
        return QuestState(
            id=quest_id,
            kind=GoalKind.QUEST,
            quest_kind=quest_kind,
            quest_status=QuestStatus.ACTIVE,
            goal_value=scaled_goal,
            current_value=0.0,
            metadata=quest_metadata,
            reward=RewardState(
                xp=settings.quest_reward_xp,
                gold=reward_gold(template, level),
                items=list(template.items)
            ),
            name=template.display_name,
            objectives=[objective] if objective else [],
            active_objective_id=objective.id if objective else None,
            created_tick=tick
        )

    @staticmethod
    def generate_quests(
        seed: int,
        level: int,
        tick: int,
        building_id: Optional[int],
        count: int = 1,
        pressure_profile: Optional["QuestPressureProfile"] = None,
        origin_pos: Optional[tuple[float, float]] = None,
        max_gold: Optional[float] = None,
        is_open: Optional[Callable[[tuple[int, int]], bool]] = None,
        dares: Optional[Callable[[QuestTemplateDefinition], bool]] = None,
    ) -> List[QuestState]:
        """Generate multiple quests for a building.

        `origin_pos` (TCK-20260807-QUEST-EVALUATOR-GATHER-BOUNTY-LIBERATE-GAP): threaded through
        to `generate()` unchanged -- see that docstring. Optional; existing callers that don't
        pass it get the same no-target_pos EXPLORE quests as before this fix.
        """
        quests = []
        for i in range(count):
            q = QuestGenerator.generate(
                seed + i, level, tick, pressure_profile=pressure_profile, origin_pos=origin_pos, max_gold=max_gold, is_open=is_open, dares=dares,
            )
            if q:
                # Add source info
                q = q.replace(source_building_id=building_id)
                quests.append(q)
        return quests
