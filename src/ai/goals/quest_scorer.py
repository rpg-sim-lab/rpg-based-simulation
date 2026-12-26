"""The goal that pursues a held quest: walk to the survey place, or to where the hunted species is seen. It bids only for a record the body
already holds, so no second record is ever built; completion and the reward are the quest phase's."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.quests import QuestKind, QuestState, QuestStatus
from src.core.strategic import GoalKind, ObjectiveKind, is_live_project
from src.engine.perceived_neighbours import perceived_neighbours
from src.town.quest_offer import body_quest_bid, quest_gated

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

Position = Tuple[float, float]


def _distance(a: Position, b: Position) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _seen_place(entity: "EntityState", state: "AuthoritativeState", species: str) -> Optional[Position]:
    """Where the nearest body of ``species`` the holder perceives now stands. One it does not perceive is not known of: the hunt waits."""
    here = entity.navigation.position
    seen = [n for n in perceived_neighbours(entity, state, ENTITY_TARGET_PERCEPTION_RADIUS) if n.combat.alive and n.kind == species]
    if not seen:
        return None
    nearest = min(seen, key=lambda n: (_distance(here, n.navigation.position), n.id))
    return (nearest.navigation.position[0], nearest.navigation.position[1])


class QuestGoalScorer(GoalScorer):
    """Bids for the held quest worth most from here; 0 with none, under a pressing need or an acting threat, or with no place to walk to."""

    def score(self, entity: "EntityState", state: "AuthoritativeState") -> GoalScore:
        held = [p for p in entity.strategic.projects.values() if isinstance(p, QuestState) and p.kind == GoalKind.QUEST
                and p.quest_status == QuestStatus.ACTIVE and is_live_project(p)]
        best: Optional[GoalScore] = None
        if held and not quest_gated(entity, state):
            for quest in sorted(held, key=lambda q: q.id):
                species = str(quest.metadata["target_kind"]) if quest.quest_kind == QuestKind.HUNT and "target_kind" in quest.metadata else None
                if species is not None:
                    place = _seen_place(entity, state, species)
                else:
                    target = quest.metadata.get("target_pos")
                    place = None if target is None else (float(target[0]), float(target[1]))
                if place is None:
                    continue
                utility = body_quest_bid(entity, quest.reward.xp, quest.reward.gold, species, _distance(entity.navigation.position, place))
                if best is None or utility > best.utility:
                    best = GoalScore(kind=GoalKind.QUEST, utility=utility, target_id=quest.id, target_pos=place, metadata={"obj_kind": ObjectiveKind.REACH_LOCATION})
        return best or GoalScore(kind=GoalKind.QUEST, utility=0.0)
