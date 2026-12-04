"""Combat XP (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; owner #1045 7367991071, Q1 A).

A body gains XP for a fight it took part in and survived (FIGHT_XP, closed by FightRecordPhase) and the killer gains a kill bonus on top (KILL_REWARD, at the resolve sites).
Both use one factor read from properties of the two bodies, never a role, an occupation, a faction or a kind name:

    factor = clamp(opp_level / own_level, level_factor_min, level_factor_max) x clamp(band_weight[opp band] / band_weight[own band], band_factor_min, band_factor_max)

The band is the kind's species power (small/medium/large, data/content/living/species.yaml), looked up by the body's species id; an undeclared band on either side makes the
band term 1. A fight grant's factor sum is capped at fight_xp_max_factor_sum (null = no cap; TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL);
the kill bonus has no cap of its own. Every number is data (data/content/progression/progression_settings.yaml). A grant rounds half up once, and is at least 1 when its unrounded sum is above 0;
with a base of 0 (fight_xp_base or kill_xp_bonus, the data-only revert) the sum is 0, the grant is 0 and no transfer is emitted.
tests/unit/progression/test_fight_xp_correctness_bar.py scans this module for role and name reads (AC 3).
"""
from __future__ import annotations

import math
from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.progression_settings import ProgressionSettings, progression_settings
from src.core.species import species_of
from src.core.update_models.resources import XpGrant, XpGrantTerm

FIGHT = "FIGHT"
KILL = "KILL"


def power_band(entity: Any) -> Optional[str]:
    """The species power band of ``entity`` (its kind's ``power``), or None when the kind declares none or is not a species id."""
    species = warmed_catalog().get_species(species_of(entity))
    return getattr(species, "power", None) if species is not None else None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def level_factor(opp_level: int, own_level: int, s: ProgressionSettings) -> float:
    """clamp(opp_level / own_level) between the data's bounds; a level below 1 counts as 1."""
    return _clamp(max(1, opp_level) / max(1, own_level), s.level_factor_min, s.level_factor_max)


def band_factor(opp_band: Optional[str], own_band: Optional[str], s: ProgressionSettings) -> float:
    """clamp(band_weight[opp] / band_weight[own]) between the data's bounds; 1 when either band is undeclared."""
    if opp_band is None or own_band is None:
        return 1.0
    return _clamp(s.band_weight[opp_band] / s.band_weight[own_band], s.band_factor_min, s.band_factor_max)


def _round_grant(total: float) -> int:
    """Half up, once per grant; at least 1 when the unrounded total is above 0."""
    if total <= 0:
        return 0
    return max(1, math.floor(total + 0.5))


Side = Tuple[int, Optional[str]]
"""A body as the factor reads it: (level, power band)."""


def _term(opponent_id: int, opp: Side, own: Side, base: int, s: ProgressionSettings) -> XpGrantTerm:
    return XpGrantTerm(opponent_id=opponent_id, opponent_level=opp[0], opponent_band=opp[1],
                       level_factor=level_factor(opp[0], own[0], s), band_factor=band_factor(opp[1], own[1], s), base=base)


def grant_total(terms: Tuple[XpGrantTerm, ...], factor_sum_cap: Optional[float] = None) -> float:
    """The unrounded grant: sum(base x level_factor x band_factor), capped at factor_sum_cap x base when a cap is given (every term of one grant carries the
    same base). The trace recomputes an XpGrant's amount as _round_grant(grant_total(terms, factor_sum_cap))."""
    total = sum(t.base * t.level_factor * t.band_factor for t in terms)
    if factor_sum_cap is None or not terms:
        return total
    return min(total, factor_sum_cap * terms[0].base)


def _grant(kind: str, terms: Tuple[XpGrantTerm, ...], factor_sum_cap: Optional[float] = None) -> XpGrant:
    return XpGrant(kind=kind, terms=terms, amount=_round_grant(grant_total(terms, factor_sum_cap)), factor_sum_cap=factor_sum_cap)


def kill_xp(killer: Any, victim: Any, s: Optional[ProgressionSettings] = None) -> XpGrant:
    """The killer's kill bonus: kill_xp_bonus x factor(victim, killer), read from both bodies at the blow."""
    s = s or progression_settings()
    term = _term(victim.id, (victim.identity.evolution_level, power_band(victim)), (killer.identity.evolution_level, power_band(killer)), s.kill_xp_bonus, s)
    return _grant(KILL, (term,))


def fight_xp(record: Any, s: Optional[ProgressionSettings] = None) -> XpGrant:
    """A survived fight's grant: fight_xp_base x min(the sum of factors over the first fight_xp_max_opponents opponents (first-blow order), fight_xp_max_factor_sum),
    with no cap when the data says null. Every level and band is the record's snapshot from the first blow (FightOpponent for each opponent,
    FightRecord.own_level/own_band for the body), so the grant is "as the fight was"; rounded once."""
    s = s or progression_settings()
    counted = tuple(record.opponents)[: s.fight_xp_max_opponents]
    own = (record.own_level, record.own_band)
    return _grant(FIGHT, tuple(_term(o.opponent_id, (o.level, o.band), own, s.fight_xp_base, s) for o in counted), s.fight_xp_max_factor_sum)
