"""A judgement context for a test that states only its clock: the engine reads night and the tick from the state, never from a caller."""
from __future__ import annotations

from typing import Mapping, Optional

from src.core.state import AuthoritativeState, EntityState

DAY_WORLD_TIME = 1000
NIGHT_WORLD_TIME = 0


def clock(night: bool = False, tick: Optional[int] = None, entities: Optional[Mapping[int, EntityState]] = None) -> AuthoritativeState:
    """A state at day or night and at ``tick`` (None: no tick, so no signal is dated and no hit is recent)."""
    return AuthoritativeState(tick=tick, seed=0, world_time=NIGHT_WORLD_TIME if night else DAY_WORLD_TIME, entities=dict(entities or {}))


def with_kind_band(entity: EntityState) -> EntityState:
    """``entity`` with an attack that puts its true power in the band its kind's declared ``power`` names (a hand-built body has no stats of its own, and the power judgement reads stats, not the declared property)."""
    from dataclasses import replace

    from src.content.power_settings import power_settings
    from src.content.schema import PROPERTY_BANDS
    from src.core.species import species_of
    from src.domains.combat_engagement.power import TRUE_POWER_DEF_WEIGHT, TRUE_POWER_MAX_HP_WEIGHT
    from src.engine.behavior_consumers import get_kind_properties

    species, _ = get_kind_properties(species_of(entity))
    band = PROPERTY_BANDS.index(species.power) if species is not None and species.power is not None else 0
    cuts = power_settings().band_cuts
    rest = entity.combat.def_stat * TRUE_POWER_DEF_WEIGHT + entity.combat.max_hp * TRUE_POWER_MAX_HP_WEIGHT
    atk = 0.0 if band == 0 else max(0.0, cuts[band - 1] - rest)
    return replace(entity, combat=replace(entity.combat, atk=atk))


def fixed_judgement(own_power: float, opponent_power: float):
    """A hand-built ``PowerJudgement`` for a test that states the two powers and not two bodies: the opponent sits ``round(log_step(opponent/own))`` bands from the observer, on the data's own ``band_step``."""
    import math

    from src.content.power_settings import power_settings
    from src.domains.combat_engagement.schema import PowerBasis, PowerJudgement

    step = power_settings().band_step
    diff = round(math.log(max(opponent_power, 1e-9) / max(own_power, 1e-9), step))
    return PowerJudgement(
        perceived_band=max(0, diff), own_band=max(0, -diff), can_overcome=diff <= 0, basis=PowerBasis.OBSERVED, confidence=1.0, own_power=own_power,
    )
