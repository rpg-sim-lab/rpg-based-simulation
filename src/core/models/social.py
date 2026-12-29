from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Set, Optional


class RelationshipRole(str, Enum):
    """Categorical relationship tag on a directed SocialBond. Independent of nemesis_ids/grudge_history."""
    NEUTRAL = "neutral"
    FRIEND = "friend"
    RIVAL = "rival"

@dataclass(frozen=True, slots=True)
class SocialBond:
    """A first-class directed relationship record."""
    target_id: int
    familiarity: float = 0.0 # Interaction depth (0.0 to 1.0)
    sentiment: float = 0.0   # Bias/Liking (-1.0 to 1.0)
    last_interaction_tick: int = 0
    role: RelationshipRole = RelationshipRole.NEUTRAL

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
    trust_history: Dict[int, float] = field(default_factory=dict)       # EntityID -> Trust Score (VERIFIED v2: SocialComponent.trust)
    familiarity_history: Dict[int, float] = field(default_factory=dict) # EntityID -> Familiarity
    grudge_history: Dict[int, float] = field(default_factory=dict)      # EntityID -> Grudge Score (Nemesis)
    combat_loss_counts: Dict[int, int] = field(default_factory=dict)    # EntityID -> discrete defeat count (run-scoped)

    # PH15 Recovery: First-class bonds
    bonds: Dict[int, SocialBond] = field(default_factory=dict)         # EntityID -> Bond
    
    # Domain 4 Hardening: Nemesis
    nemesis_ids: Set[int] = field(default_factory=set) # Promoted from grudge_history
    regional_reputation: Dict[str, float] = field(default_factory=dict) # RegionID -> Local Reputation Score (0.0 to 2.0)

    betrayal_count: int = 0
    public_reputation: float = 1.0   # Unified reputation score (0.0 to 2.0)
    heroism_score: float = 0.0       # Cumulative good deeds
    notoriety_score: float = 0.0     # Cumulative bad deeds
    
    # Domain 7 Hardening: Social Fatigue
    last_offer_tick: int = -1
    rejection_count: Dict[int, int] = field(default_factory=dict) # SourceID -> Count
