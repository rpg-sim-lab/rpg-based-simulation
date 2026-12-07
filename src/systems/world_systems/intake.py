from __future__ import annotations
from typing import List, Tuple, TYPE_CHECKING
from src.core.state import EntityState, AuthoritativeState
from src.core.strategic import ConcernState
from src.content_semantics.faction import are_entities_allied, are_entities_hostile
from src.content_semantics.relation import RelationContext

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

class ConcernIntakeSystem:
    """
    Authoritative logic for filtering world events into local character concerns.
    Implements Phase 9: Concern Intake and Salience Filtering.
    """

    @staticmethod
    def evaluate_salience(
        entity: EntityState,
        neighbors: List[Tuple[int, EntityState]],
        state: AuthoritativeState
    ) -> List[ConcernState]:
        """
        Scan neighbors for high-salience events (Combat, Death, Plunder).
        VERIFIED v2: strategic_salience_filtering
        """
        concerns = []
        
        # 1. Nearby Combat Threat
        # If any hostile neighbor is currently attacking or has recently attacked
        for _, neighbor in neighbors:
            if neighbor.combat.alive:
                # Hostile is alive and nearby -> DANGER
                dist = abs(neighbor.navigation.position[0] - entity.navigation.position[0]) + abs(neighbor.navigation.position[1] - entity.navigation.position[1])
                if dist <= 3.0 and are_entities_hostile(entity, neighbor, RelationContext(distance=dist, combat_engaged=True)):
                    concerns.append(ConcernState(
                        id=f"danger_hostile_{neighbor.id}",
                        kind="danger",
                        source=str(neighbor.id),
                        urgency=0.8 if dist <= 1.5 else 0.5,
                        created_tick=state.tick
                    ))

            # 2. Witnessing Death (Grief/Trauma)
            if not neighbor.combat.alive and are_entities_allied(entity, neighbor):
                 # Ally just died or is lying dead nearby
                 concerns.append(ConcernState(
                     id=f"trauma_dead_ally_{neighbor.id}",
                     kind="trauma",
                     source=str(neighbor.id),
                     urgency=0.6,
                     created_tick=state.tick
                 ))

        # 3. Opportunity: Resource Nodes (Salience based on hunger/needs)
        # (This is often handled by goals, but can be a 'concern' if we are starving)
        if entity.biological.hunger > 60.0:
            # M1 item 4 S2a: the opportunity is a node THIS subject knows within 5 tiles and last saw showing food (never the whole-map scan); its charges are read on arrival.
            for place in sorted(entity.cognition.memory.spatial.known_places.values(), key=lambda p: (len(p.place_id), p.place_id)):
                if not place.place_id.startswith("node:") or not place.seen_state.food_visible:
                    continue
                dist = abs(place.position[0] - entity.navigation.position[0]) + abs(place.position[1] - entity.navigation.position[1])
                if dist <= 5.0:
                    node_id = int(place.place_id.split(":", 1)[1])
                    concerns.append(ConcernState(
                        id=f"opp_food_{node_id}",
                        kind="opportunity",
                        source=str(node_id),
                        urgency=entity.biological.hunger / 100.0,
                        created_tick=state.tick
                    ))

        return concerns
