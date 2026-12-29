from __future__ import annotations
from typing import Dict, Any, List, Optional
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
        Promotes enemies from grudge_history to nemesis_ids if hostility threshold met.
        PH4 Law: Significant history of harm creates a 'Nemesis'.
        """
        nemesis_to_add = []
        # Threshold: 3.0 grudge (e.g. 3 kills or heavy repeated harassment)
        for eid, grudge in entity.social.grudge_history.items():
            if eid not in entity.social.nemesis_ids and grudge >= 3.0:
                nemesis_to_add.append(eid)
        
        if not nemesis_to_add:
            return None
            
        return SocialUpdate(nemesis_promotion=nemesis_to_add)
