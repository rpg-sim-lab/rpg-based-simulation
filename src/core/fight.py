"""A body's open fight (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): typed, frozen records on
CombatComponent.fight_record, from the first damaging blow to the close that grants fight XP or the body's death. Kept beside src/core/pregnancy.py's precedent: a
component's nested record in its own module, re-exported by src.core.state."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass(frozen=True, slots=True)
class FightOpponent:
    """One opponent in a body's open fight (FightRecord): its id, its level and species power band copied at the first blow between them (so a later level-up or death does
    not change the grant), and the damage this body dealt to it and took from it in this fight."""

    opponent_id: int
    level: int
    band: Optional[str]
    dealt: int = 0
    taken: int = 0
    species: Optional[str] = None  # the opponent's species at the first blow
    hits_since_fleeing: int = 0  # its blows that took hp since this body first held a flight from it (docs/core/state.md); must stay the LAST field (checkpoint append)

    def to_dict(self) -> Dict[str, Any]:
        """The canonical form (hashed inside CombatComponent.to_canonical_dict)."""
        out = {"opponent_id": self.opponent_id, "level": self.level, "band": self.band, "dealt": self.dealt, "taken": self.taken}
        if self.species is not None:
            out["species"] = self.species
        if self.hits_since_fleeing:
            out["hits_since_fleeing"] = self.hits_since_fleeing
        return out


@dataclass(frozen=True, slots=True)
class FightMove:
    """The one move this fight has made of the body's danger rating about a species (M1 item 2): the level held before it and the outcome that made it.
    It ends with the fight, so a fight moves a species once, and a later loss can replace a kill's move."""

    subject: str
    level_before: str
    outcome: str

    def to_dict(self) -> Dict[str, Any]:
        """The canonical form (hashed inside FightRecord.to_dict)."""
        return {"subject": self.subject, "level_before": self.level_before, "outcome": self.outcome}


@dataclass(frozen=True, slots=True)
class FightRecord:
    """A body's open fight (Durable State Rule).

    Opened by the first damaging blow the body deals or takes, with the body's own level and band copied from that blow, so the whole grant is "as the fight was"; extended by
    every later one (FightRecordPatch, from EntityUpdate.fight_blows), and ended by FightRecordPhase: `fight_quiet_ticks` with no blow, or every opponent dead or gone,
    grants FIGHT_XP to a living body and clears the record in the same update; a dead body's record is cleared with no grant. Opponents are kept in first-blow order
    (determinism; the grant counts the first `fight_xp_max_opponents`)."""

    opponents: Tuple[FightOpponent, ...]
    started_tick: int
    last_blow_tick: int
    own_level: int
    own_band: Optional[str]
    moves: Tuple[FightMove, ...] = ()  # at most one per species; must stay the LAST field (checkpoint append)

    def hurt_by(self, opponent_id: int) -> bool:
        """True when that opponent has taken health from the body in this fight."""
        return any(o.opponent_id == opponent_id and o.taken > 0 for o in self.opponents)

    def to_dict(self) -> Dict[str, Any]:
        """The canonical form (hashed inside CombatComponent.to_canonical_dict, only while a fight is open)."""
        out = {"opponents": [o.to_dict() for o in self.opponents], "started_tick": self.started_tick, "last_blow_tick": self.last_blow_tick,
               "own_level": self.own_level, "own_band": self.own_band}
        if self.moves:
            out["moves"] = [m.to_dict() for m in self.moves]
        return out
