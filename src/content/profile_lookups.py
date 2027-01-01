"""The by-id getters of the profile families (need, risen, reproduction, sense, drive, cognition, stats, normal attack, inventory, skill, body model), moved verbatim out of `CatalogRepository`
(code-health class-length ceiling; TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND). `CatalogRepository` inherits them and still owns and fills the index dicts.
Also here: `drive_level`, the number behind the level words the need and drive profiles are written in."""
from __future__ import annotations

from typing import Dict, Optional

from src.content.schema import (
    BodyModelDefinition,
    CognitionProfileDefinition,
    DriveProfileDefinition,
    InventoryProfileDefinition,
    NeedProfileDefinition,
    NormalAttackDefinition,
    ReproductionProfileDefinition,
    RisenProfileDefinition,
    SenseProfileDefinition,
    SkillProfileDefinition,
    StatsProfileDefinition,
)

_LEVEL_TO_FLOAT: Dict[str, float] = {
    "very_high": 1.0,
    "high": 0.9,
    "medium_high": 0.75,
    "medium": 0.6,
    "low_medium": 0.45,
    "low": 0.3,
    "very_low": 0.1,
    "none": 0.0,
}


def drive_level(word: Optional[str]) -> float:
    """The number (0 to 1) of a need or drive level word; 0 for none or an unknown word."""
    if word is None:
        return 0.0
    return _LEVEL_TO_FLOAT.get(word.lower().replace("-", "_"), 0.0)


class ProfileLookups:
    """The by-id profile getters; the index dicts they read are declared here and owned and filled by `CatalogRepository`."""

    body_models: Dict[str, BodyModelDefinition]
    need_profiles: Dict[str, NeedProfileDefinition]
    risen_profiles: Dict[str, RisenProfileDefinition]
    reproduction_profiles: Dict[str, ReproductionProfileDefinition]
    sense_profiles: Dict[str, SenseProfileDefinition]
    drive_profiles: Dict[str, DriveProfileDefinition]
    cognition_profiles: Dict[str, CognitionProfileDefinition]
    stats_profiles: Dict[str, StatsProfileDefinition]
    normal_attacks: Dict[str, NormalAttackDefinition]
    inventory_profiles: Dict[str, InventoryProfileDefinition]
    skill_profiles: Dict[str, SkillProfileDefinition]

    def get_body_model(self, def_id: str) -> Optional[BodyModelDefinition]:
        """The body model with this id, or None."""
        return self.body_models.get(def_id)

    def get_need_profile(self, def_id: str) -> Optional[NeedProfileDefinition]:
        """The need profile with this id, or None."""
        return self.need_profiles.get(def_id)

    def get_risen_profile(self, def_id: str) -> Optional[RisenProfileDefinition]:
        """The risen profile with this ID, or None."""
        return self.risen_profiles.get(def_id)

    def get_reproduction_profile(self, def_id: str) -> Optional[ReproductionProfileDefinition]:
        """The reproduction profile with this id, or None."""
        return self.reproduction_profiles.get(def_id)

    def get_sense_profile(self, def_id: str) -> Optional[SenseProfileDefinition]:
        """The sense profile with this id, or None."""
        return self.sense_profiles.get(def_id)

    def get_drive_profile(self, def_id: str) -> Optional[DriveProfileDefinition]:
        """The drive profile with this id, or None."""
        return self.drive_profiles.get(def_id)

    def get_cognition_profile(self, def_id: str) -> Optional[CognitionProfileDefinition]:
        """The cognition profile with this id, or None."""
        return self.cognition_profiles.get(def_id)

    def get_stats_profile(self, def_id: str) -> Optional[StatsProfileDefinition]:
        """The stats profile with this id, or None."""
        return self.stats_profiles.get(def_id)

    def get_normal_attack(self, def_id: str) -> Optional[NormalAttackDefinition]:
        """The normal attack row with this id, or None."""
        return self.normal_attacks.get(def_id)

    def get_inventory_profile(self, def_id: str) -> Optional[InventoryProfileDefinition]:
        """The inventory profile with this id, or None."""
        return self.inventory_profiles.get(def_id)

    def get_skill_profile(self, def_id: str) -> Optional[SkillProfileDefinition]:
        """The skill profile with this id, or None."""
        return self.skill_profiles.get(def_id)
