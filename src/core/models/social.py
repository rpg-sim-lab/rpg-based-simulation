from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class RelationshipRole(str, Enum):
    """Categorical relationship tag on a ``CreatureCard``. Independent of its sworn enemy mark and grudge."""
    NEUTRAL = "neutral"
    FRIEND = "friend"
    RIVAL = "rival"

@dataclass(frozen=True, slots=True)
class CreatureCard:
    """What one body holds about one other creature. Read through ``src.core.creature_cards``."""
    subject_id: int
    trust: Optional[float] = None      # -1.0 to 1.0; None = no stored value
    feeling: Optional[float] = None    # -1.0 to 1.0; liking, from interaction; None = no bond
    familiarity: float = 0.0           # 0.0 to 1.0
    grudge: float = 0.0                # 0.0 to 5.0
    defeats: int = 0                   # times it beat me
    refusals: int = 0                  # its offers I counted as rejected
    role: RelationshipRole = RelationshipRole.NEUTRAL
    family: bool = False
    sworn_enemy: bool = False
    renewed_tick: int = 0              # tick of the last stored change

@dataclass(frozen=True, slots=True)
class SocialComponent:
    """State for reputation, trust, and betrayal count."""
    regional_reputation: Dict[str, float] = field(default_factory=dict) # RegionID -> Local Reputation Score (0.0 to 2.0)

    betrayal_count: int = 0
    public_reputation: float = 1.0   # Unified reputation score (0.0 to 2.0)
    heroism_score: float = 0.0       # Cumulative good deeds
    notoriety_score: float = 0.0     # Cumulative bad deeds
    
    # Domain 7 Hardening: Social Fatigue
    last_offer_tick: int = -1

    # One card for each known creature. Last field: a checkpoint accepts appended fields only.
    cards: Dict[int, CreatureCard] = field(default_factory=dict)
