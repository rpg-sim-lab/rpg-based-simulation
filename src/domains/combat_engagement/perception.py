"""
src/domains/combat_engagement/perception.py
───────────────────────────────────────────────────────────────────────────────
Phase 4 — OpponentPerceptionService

Formulates the subjective opponent estimate. The power number is read from the one power judgement
(`PowerJudgement`): the actor's own true power, scaled by `band_step` to the band difference. Memory
and the actor's perception change how sure the estimate is, not what it says.
"""

from __future__ import annotations
from typing import Optional

from src.content.body_states import wounded_health_share
from src.content.power_settings import PowerSettings, power_settings
from src.core.state import EntityState
from src.domains.combat_engagement.schema import PerceivedOpponentEstimate, OpponentModel, PowerJudgement
from src.domains.combat_engagement.power import gap_uncertainty


class OpponentPerceptionService:
    """
    Constructs subjective opponent estimates. Strictly protects information opacity
    by avoiding hidden world truth variables.
    """

    @staticmethod
    def estimate(
        actor: EntityState,
        target: EntityState,
        judgement: PowerJudgement,
        memory: Optional[OpponentModel] = None,
        rules: Optional[PowerSettings] = None,
    ) -> PerceivedOpponentEstimate:
        """
        Produce a PerceivedOpponentEstimate from the judgement, visible cues and prior memory.

        One scale: the opponent is the actor's own true power times `band_step` to the band difference
        (Sec 13.2), so equal bands read as equal power. Uncertainty is read on the gap between the two.
        """
        rules = power_settings() if rules is None else rules
        visible_signals: list[str] = []
        unknown_factors: list[str] = []
        memory_used: list[str] = []

        opponent_power = judgement.own_power * rules.band_step ** (judgement.perceived_band - judgement.own_band)

        target_hp = target.combat.hp
        target_max_hp = max(1, target.combat.max_hp)
        hp_ratio = target_hp / target_max_hp
        if hp_ratio < 0.3:
            visible_signals.append("critical_health")
        elif hp_ratio < wounded_health_share():
            visible_signals.append("wounded")
        else:
            visible_signals.append("healthy")

        from src.core.models.inventory import EquipSlot
        target_equip = getattr(target, "equipment", None)
        has_weapon = False
        if target_equip and getattr(target_equip, "slots", None):
            if getattr(target_equip, "slots").get(EquipSlot.MAIN_HAND):
                visible_signals.append("armed")
                has_weapon = True
        if not has_weapon:
            visible_signals.append("unarmed")

        # Power-gap-driven uncertainty (Sec 13.3): confident at extremes, maximally uncertain at parity.
        attrs = getattr(actor, "attributes", None)
        perception = getattr(attrs, "perception", 5)

        uncertainty = gap_uncertainty(abs(judgement.own_power - opponent_power), perception)
        confidence = round(max(0.05, 1.0 - uncertainty), 2)

        # Memory changes how sure the estimate is, never the number.
        if memory:
            confidence = min(0.95, memory.confidence + 0.15)
            uncertainty = max(0.05, uncertainty - 0.15)
            memory_used.append(memory.subject_key)
        else:
            unknown_factors.append("unknown_history")

        if perception < 4:
            unknown_factors.append("poor_perception")

        bio = getattr(actor, "biological", None)
        rest_pressure = getattr(bio, "rest_pressure", 0.0)
        if rest_pressure > 70.0:
            uncertainty = min(0.95, uncertainty + 0.1)
            unknown_factors.append("fatigued")

        return PerceivedOpponentEstimate(
            target_id=target.id,
            estimated_power=round(opponent_power, 2),
            uncertainty=round(uncertainty, 2),
            confidence=round(confidence, 2),
            visible_signals=tuple(visible_signals),
            unknown_factors=tuple(unknown_factors),
            memory_used=tuple(memory_used),
        )
