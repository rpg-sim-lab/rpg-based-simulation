from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.health_rule import settle_health
from src.core.updates import CombatUpdate
from src.core.cognition_write import read_through_cognition
from src.domains.emotion.emotion_service import EmotionUpdateService

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate


def _hardening_eligible(combat_update: CombatUpdate, tick: int) -> bool:
    """
    False when the update cannot grant near-death hardening: it is REJECTED, or it records no
    combat hit taken this tick.

    The hit is the typed fact CombatPatch itself uses to write last_attacker_id / last_hit_tick:
    attacker_id set, damage_taken > 0, hit_tick_set == this tick. The sign of hp_delta is not the
    test: a hit and a heal that net to 0 still count. A heal, a hazard drain, or nothing, while at
    or under the line, grants nothing: a town heal or a hazard never does.
    """
    if combat_update.outcome_kind == "REJECTED":
        return False
    return (
        combat_update.attacker_id is not None
        and combat_update.damage_taken > 0
        and combat_update.hit_tick_set == tick
    )


class NearDeathHardeningPhase:
    """
    Applies authoritative near-death hardening after combat resolution.
    """

    @staticmethod
    def apply(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Apply near-death hardening after authoritative combat resolution.

        LAW:
            If an entity survives a combat hit with critically low remaining HP, it gains
            a small permanent max-HP increase in the same authoritative tick.

        Trigger:
            - entity has a CombatUpdate
            - the update is not REJECTED and records a combat hit taken this tick (see _hardening_eligible)
            - entity survives the hit
            - projected HP is > 0
            - projected HP is <= 10% of current max HP

        Effect:
            - CombatUpdate.max_hp_delta += 5 (applied to max_hp this tick)
            - CombatUpdate.permanent_max_hp_bonus_delta += 5 (durable grant accumulator, so a later
              stat derivation keeps the grant; both are maintained from the same +5)
            - EmotionalModel updated via EmotionUpdateService.update_on_event(..., "near_death")
              (fear/panic increase, confidence decreases), merged into the entity's
              cognition_bundle_set alongside any cognition changes already staged earlier
              in the same tick

        Why this runs in the pipeline:
            This is not a worker reward. It is an authoritative consequence of
            surviving a near-death combat event.
        """
        refined_entity_updates = dict(update.entity_updates)

        for entity_id in sorted(refined_entity_updates.keys()):
            entity_update = refined_entity_updates[entity_id]
            entity = state.entities.get(entity_id)

            if entity is None:
                continue

            combat_update = entity_update.combat

            if combat_update is None:
                continue

            if not _hardening_eligible(combat_update, state.tick):
                continue

            current_hp = entity.combat.hp
            current_max_hp = entity.combat.max_hp

            projected_hp = settle_health(current_hp, combat_update, current_max_hp + combat_update.max_hp_delta)

            survived = (
                projected_hp > 0
                and combat_update.alive_set is not False
            )

            if not survived:
                continue

            near_death_threshold = max(1, int(current_max_hp * 0.10))

            if projected_hp > near_death_threshold:
                continue

            hardened_combat = combat_update.merge(
                CombatUpdate(
                    max_hp_delta=5,
                    permanent_max_hp_bonus_delta=5,
                    trace={
                        "NEAR_DEATH_HARDENING": 5.0,
                        "NEAR_DEATH_PROJECTED_HP": float(projected_hp),
                        "NEAR_DEATH_THRESHOLD": float(near_death_threshold),
                    },
                )
            )

            base_cognition = read_through_cognition(entity.cognition, entity_update)
            updated_emotion = EmotionUpdateService.update_on_event(
                base_cognition.subjective.emotion, "near_death"
            )
            new_subjective = replace(base_cognition.subjective, emotion=updated_emotion)
            new_cognition = replace(base_cognition, subjective=new_subjective)

            refined_entity_updates[entity_id] = replace(
                entity_update,
                combat=hardened_combat,
                cognition_bundle_set=new_cognition,
            )

        return replace(
            update,
            entity_updates=refined_entity_updates,
        )
