from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.core.creature_cards import cards_of
from src.core.state import EntityState
from src.core.updates import SocialUpdate


class SocialMemoryService:
    """
    Handles updates to persistent social memory.
    Domain 4 Hardening.
    """

    @staticmethod
    def check_nemesis_promotion(entity: EntityState) -> Optional[SocialUpdate]:
        """
        Marks a creature with a high enough grudge as a sworn enemy.
        PH4 Law: Significant history of harm creates a 'Nemesis'.
        """
        nemesis_to_add = []
        # Threshold: 3.0 grudge (e.g. 3 kills or heavy repeated harassment)
        for card in cards_of(entity.social):
            if not card.sworn_enemy and card.grudge >= 3.0:
                nemesis_to_add.append(card.subject_id)
        
        if not nemesis_to_add:
            return None
            
        return SocialUpdate(nemesis_promotion=nemesis_to_add)
