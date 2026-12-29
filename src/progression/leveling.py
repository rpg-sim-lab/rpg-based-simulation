from __future__ import annotations
import math
from typing import Dict, Any, Optional, Set
from src.core.state import CombatComponent, AttributeComponent, EquipmentComponent, IdentityComponent
from src.core.updates import IdentityUpdate
from src.core.enums import EntityRole
from src.core.combat_constants import DEFAULT_READINESS_SPEED
from src.content.attribute_uses import attribute_uses
from src.content.progression_settings import ProgressionSettings, progression_settings
from src.content.skills import skill_row
from src.core.skills import SkillEffect


def _settings(settings: Optional[ProgressionSettings]) -> ProgressionSettings:
    """The given levelling values, else the warmed catalog's (data/content/progression/progression_settings.yaml; no code default)."""
    if settings is not None:
        return settings
    return progression_settings()


class LevelingService:
    @staticmethod
    def get_xp_required(level: int, settings: Optional[ProgressionSettings] = None) -> int:
        """
        Calculate XP required to REACH the next level.
        Formula: int(xp_curve_base * (level ** xp_curve_exponent)), data/content/progression/progression_settings.yaml
        VERIFIED v2: xp_threshold_formula
        """
        s = _settings(settings)
        if level <= 0:
            return s.xp_required_at_level_zero
        return int(s.xp_curve_base * (level ** s.xp_curve_exponent))

    @staticmethod
    def process_progression(identity: IdentityComponent, xp_gain: int) -> IdentityUpdate:
        """XP accumulation only. Levels are granted in one place, the evolution phase (EvolutionSystem.evaluate)."""
        if xp_gain <= 0:
            return IdentityUpdate()
        return IdentityUpdate(evolution_points_delta=xp_gain)

    @staticmethod
    def get_unlocked_skills(level: int, settings: Optional[ProgressionSettings] = None) -> list[str]:
        """Returns skills that unlock at a specific level (skill_unlocks, data/content/progression/progression_settings.yaml)."""
        return list(_settings(settings).skill_unlocks.get(level, ()))

    @staticmethod
    def recalculate_combat_stats(
        attributes: AttributeComponent,
        equipment: Optional[EquipmentComponent] = None,
        learned_skills: Optional[Set[str]] = None,
        traits: Optional[Set[str]] = None,
        current_role: str = "VANGUARD",
        base_hp: int = 100,
        base_atk: float = 10.0,
        base_def: float = 5.0,
        base_evasion: float = 0.05,
        permanent_max_hp_bonus: int = 0, base_range: int = 1
    ) -> Dict[str, Any]:
        """
        Derive combat stats from attributes, equipment, and passive skills.
        VERIFIED v2: stat_recalculation_parity
        HP: base_hp + attribute term + gear_hp + permanent_max_hp_bonus
        ATK: base_atk + attribute term + gear_atk
        DEF: base_def + attribute term + gear_def
        Evasion: base_evasion + attribute term + gear_evasion + skill_passive
        The attribute terms are the rows of data/content/progression/attribute_uses.yaml.
        """
        from src.core.items import ItemRegistry
        from src.core.state import EquipSlot
        
        # 1. Base from Attributes
        from src.core.derived_stats import attribute_stat_terms, without_float_noise
        hp_term, atk_term, def_term, evasion_term = attribute_stat_terms(attributes, attribute_uses())
        max_hp = base_hp + hp_term + permanent_max_hp_bonus
        atk = base_atk + atk_term
        def_stat = base_def + def_term
        evasion = base_evasion + evasion_term
        readiness_speed = max(1.0, DEFAULT_READINESS_SPEED + (attributes.agility - 5) * 1.0)
        atk_range = base_range  # the body's own reach; a worn, unbroken weapon replaces it below
        
        # 2. Add Equipment Bonuses
        # VERIFIED v2: equipment_bonus_application
        total_weight = 0.0
        if equipment:
            for slot, item_id in equipment.slots.items():
                if not item_id: continue
                defn = ItemRegistry.get(item_id)
                if not defn: continue
                
                # Phase 8: Durability Check (Broken equipment provides no bonuses)
                item_durability = equipment.durability.get(slot, 100.0)
                is_broken = item_durability <= 0
                
                if not is_broken:
                    atk += defn.properties.get("atk_bonus", 0)
                    def_stat += defn.properties.get("def_bonus", 0)
                    max_hp += defn.properties.get("hp_bonus", 0)
                    evasion += defn.properties.get("evasion_bonus", 0.0)
                    
                    # Main hand range overrides base range if it's a weapon
                    if slot == EquipSlot.MAIN_HAND and "range" in defn.properties:
                        atk_range = defn.properties["range"]
                
                total_weight += defn.weight

        # 3. Add Passive Skill Bonuses
        # VERIFIED v2: passive_skill_bonus_application
        if learned_skills:
            for skill_id in sorted(learned_skills):  # sorted: several rows may add, and a set's order must not decide a sum
                skill = skill_row(skill_id)
                if skill is not None and skill.effect is SkillEffect.EVASION:
                    evasion += skill.power
        
        # 3.1. Add Trait Bonuses (Task 6.3)
        if traits:
            # Simple mapping for now
            if "Tough" in traits:
                max_hp += 20
            if "Quick" in traits:
                evasion += 0.02
            if "Strong" in traits:
                atk += 3
        
        # 4. Movement Cost Scaling (PH8)
        # VERIFIED v2: encumbrance_movement_scaling
        move_cost = 10.0 + (total_weight / 5.0) - (attributes.agility * 0.1)
        move_cost = max(5.0, move_cost) # Minimum cost 5.0
        
        # 5. Tactical Role Derivation (Task 6.4)
        # Logic: Highest primary attribute defines role
        # Str -> VANGUARD, Agi -> SKIRMISHER, Vit -> PROTECTOR
        role_scores = {
            "VANGUARD": attributes.strength,
            "SKIRMISHER": attributes.agility,
            "PROTECTOR": attributes.vitality
        }
        # Get role with max score (deterministic fallback to VANGUARD)
        new_role = max(role_scores, key=role_scores.get)
        
        # Apply Hysteresis (Task 6.4)
        # Only switch if the new leader is at least 5 points ahead of current role's score
        current_role_score = role_scores.get(current_role, 0)
        if role_scores[new_role] <= current_role_score + 5:
            derived_role = current_role
        else:
            derived_role = new_role
            
        return {
            "max_hp": max_hp,
            "atk": without_float_noise(atk),
            "def_stat": without_float_noise(def_stat),
            "evasion": evasion,
            "range": atk_range,
            "move_cost": move_cost,
            "tactical_role": derived_role,
            "readiness_speed": readiness_speed
        }

