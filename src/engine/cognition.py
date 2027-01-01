# Compliance IDs: COMB-100, COMB-101, SOC-137
# src/engine/cognition.py
from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING, List, Dict
from src.core.creature_cards import card_of
from src.engine.perceived_neighbours import noticing_context_for
from src.content_semantics.faction import are_entities_allied, are_entities_hostile
from src.engine.region_trauma import HAZARD_GROWTH_TRAUMA_THRESHOLD

if TYPE_CHECKING:
    from src.engine.judgement_context import JudgementContext
    from src.core.state import EntityState, AuthoritativeState

@dataclass(frozen=True)
class EmotionalProfile:
    panic_level: float = 0.0  # 0.0 to 1.0
    aggression_mod: float = 1.0
    is_fleeing: bool = False

FLEE_PANIC_THRESHOLD = 0.4
# Fullest regional dread, reached at the instability threshold. AGENCY-06 requires it to stay strictly
# below FLEE_PANIC_THRESHOLD (dread alone never flees) yet above the smallest threat-to-self term
# (0.2, health below 40%) so it can still tip that threat over the line: any value in (0.2, 0.4)
# satisfies both, 0.3 leaves a 0.1 margin to the flee line.
REGIONAL_DREAD_MAX = 0.3


def living(neighbors: List[EntityState]) -> List[EntityState]:
    """A dead body is in the neighbour view but is neither a hostile, an ally nor a nemesis to fear: only the living are appraised."""
    return [n for n in neighbors if n.combat.alive]


def regional_dread(region_trauma: float) -> float:
    """Dread a region's trauma weighs on a subject: linear in trauma / the Bible 05 §2 instability
    threshold, saturating at REGIONAL_DREAD_MAX there instead of growing with every further death."""
    return REGIONAL_DREAD_MAX * min(1.0, max(0.0, region_trauma) / HAZARD_GROWTH_TRAUMA_THRESHOLD)


class AppraisalSystem:
    """
    Pillar 1.1: Emotional Spikes.
    Calculates emotional modifiers based on environment and personal state.
    """
    
    @staticmethod
    def evaluate_emotional_state(
        subject: EntityState,
        neighbors: List[EntityState],
        region_trauma: float = 0.0,
        social_context: Optional[SocialComponent] = None,
        *,
        context: JudgementContext
    ) -> EmotionalProfile:
        """
        Calculates Panic and Aggression levels.
        """
        panic = 0.0
        aggression = 0.0
        neighbors = living(neighbors)
        
        # 0. Regional Dread (Pillar 4.2, AGENCY-06): bounded, never decides flight alone.
        panic += regional_dread(region_trauma)
        
        # 0.5 Social Context (Pillar 4.1 Nemesis System)
        if social_context:
            for neighbor in neighbors:
                card = card_of(social_context, neighbor.id)
                is_nemesis, grudge = card.sworn_enemy, card.grudge
                if is_nemesis or grudge > 0.5:
                    # Nemesis detected!
                    mult = 2.0 if is_nemesis else 1.0
                    if subject.combat.hp > subject.combat.max_hp * 0.4:
                        aggression += grudge * mult * 0.5
                    else:
                        panic += grudge * mult * 0.3
        
        # 1. Personal Safety (HP check)
        hp_percent = subject.combat.hp / max(1, subject.combat.max_hp)
        if hp_percent < 0.1:
            panic += 0.8
        elif hp_percent < 0.2:
            panic += 0.5
        elif hp_percent < 0.4:
            panic += 0.2
            
        # 2. Faction Ratio (Outnumbered)
        allies = 1 # Subject is their own ally
        hostiles = 0
        sx, sy = subject.navigation.position
        for ent in neighbors:
            if are_entities_allied(subject, ent):
                allies += 1
            elif are_entities_hostile(subject, ent, noticing_context_for(
                subject, ent, context, distance=abs(ent.navigation.position[0] - sx) + abs(ent.navigation.position[1] - sy),
            )):
                hostiles += 1
                
        if hostiles > allies * 2:
            panic += 0.3

        # 2.5 Personality (Bravery dampens panic — real per-entity variance, RNG-assigned at
        # generation, src/worldbuilding/compiler.py). Previously `bravery`'s own dataclass
        # comment ("Biases combat vs flee", src/core/state.py) was unfulfilled here: this
        # function is the hard, first-checked flee gate in src/engine/tactical.py
        # (`if emotion.is_fleeing: ... PANIC_RETREAT`), and it ran identically for every
        # entity regardless of personality or species (TCK-20260809-COMBAT-OUTCOME-FLEE-VS-
        # FIGHT-PERSONALITY). Bravery is in [0.0, 1.0); a high-bravery entity's effective
        # panic threshold rises toward ~0.7, a zero-bravery entity keeps the original 0.4.
        panic -= subject.identity.personality.bravery * 0.3

        # 3. Decision
        is_fleeing = panic > FLEE_PANIC_THRESHOLD
        
        return EmotionalProfile(
            panic_level=min(1.0, panic),
            aggression_mod=1.5 if hp_percent > 0.8 else 0.5 if is_fleeing else 1.0,
            is_fleeing=is_fleeing
        )
