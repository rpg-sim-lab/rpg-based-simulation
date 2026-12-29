"""Combat-side update records: combat intents, damage, equipment, wounds, stamina and status effects."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.core.self_model import LearnedRating
from src.core.update_models.resources import ResourceTransferIntent
from src.core.update_models.social import SocialUpdate
from src.core.update_models.strategic import StrategicUpdate

if TYPE_CHECKING:
    from src.core.state import EquipSlot, ScarState, WoundState


@dataclass(frozen=True, slots=True)
class CombatIntent:
    """A single combat interaction intent within a tick."""
    attacker_id: int
    damage: int
    is_opportunity_attack: bool = False
    is_lethal: bool = True
    splash_radius: int = 0
    splash_damage: float = 0.0
    impact_pos: Optional[tuple[float, float]] = None


@dataclass(frozen=True, slots=True)
class EquipmentUpdate:
    """Updates to equipped items."""
    slot_updates: Dict[EquipSlot, str | None] = field(default_factory=dict)
    durability_delta: Dict[EquipSlot, float] = field(default_factory=dict)
    durability_set: Dict[EquipSlot, float] = field(default_factory=dict)
    wear: Dict[EquipSlot, str] = field(default_factory=dict)  # slot changes that take only if the item is in the bag when applied

    def is_noop(self) -> bool:
        """True when no slot change and no durability change is staged."""
        return not self.slot_updates and not self.durability_delta and not self.durability_set and not self.wear

    def merge(self, other: EquipmentUpdate) -> EquipmentUpdate:
        """Merge another EquipmentUpdate into this one."""
        if not other or other.is_noop():
            return self
        changes: Dict[str, Any] = {}
        if other.slot_updates:
            changes["slot_updates"] = {**self.slot_updates, **other.slot_updates}
        if other.durability_delta:
            new_deltas = dict(self.durability_delta)
            for s, d in other.durability_delta.items():
                new_deltas[s] = new_deltas.get(s, 0.0) + d
            changes["durability_delta"] = new_deltas
        if other.durability_set:
            changes["durability_set"] = {**self.durability_set, **other.durability_set}
        if other.wear:
            changes["wear"] = {**self.wear, **other.wear}
        return replace(self, **changes)


@dataclass(frozen=True, slots=True)
class FightBlow:
    """One damaging blow of a fight (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): who struck whom, the damage, the tick, and both
    bodies' level, species power band and species at the blow (band and species None when undeclared). The resolve sites put it on the DEFENDER's CombatUpdate; FightRecordPhase routes it to both
    bodies' EntityUpdate.fight_blows, and FightRecordPatch writes each side's FightRecord from that. Per tick only: the durable form is CombatComponent.fight_record."""
    attacker_id: int
    defender_id: int
    damage: int
    tick: int
    attacker_level: int
    attacker_band: Optional[str]
    defender_level: int
    defender_band: Optional[str]
    attacker_species: Optional[str] = None
    defender_species: Optional[str] = None
    skill_id: Optional[str] = None  # the skill the blow was struck with, None for a plain blow


@dataclass(frozen=True, slots=True)
class LearnedMove:
    """One decisive encounter's write (M1 item 2): the rating LearnedRatingPatch stores, and the level held before this fight's move, which FightRecordPatch
    keeps on the open fight. Per tick only, on EntityUpdate.learned_set."""
    rating: LearnedRating
    level_before: str


@dataclass(frozen=True, slots=True)
class CombatUpdate:
    """Authoritative combat interaction results."""
    damage_taken: int = 0
    hp_delta: int = 0
    attacker_id: Optional[int] = None
    hit_tick_set: Optional[int] = None  # the tick a damaging hit took hp; CombatPatch writes it to CombatComponent.last_hit_tick with attacker_id
    hit_damage_set: Optional[int] = None  # the damage of that same hit; CombatPatch writes it to CombatComponent.last_hit_damage with attacker_id
    hit_attackers_set: Optional[Tuple[int, ...]] = None  # every attacker of that same hit, in attacker-list order; CombatPatch writes it to CombatComponent.last_hit_attackers with attacker_id
    hit_damages_set: Optional[Tuple[int, ...]] = None  # the share each of those attackers took, parallel to hit_attackers_set; CombatPatch writes it to CombatComponent.last_hit_damages
    is_opportunity_attack: bool = False
    alive_set: Optional[bool] = None
    # Regional hazard drain applied this tick, carried independently of `outcome_kind` so a hazard that lands on an entity combat already resolved stays
    # observable (hazard_drain_applied) without overwriting the combat outcome. Not a death cause; see Mechanics Bible 01 §4.
    hazard_damage: int = 0
    outcome_kind: str = "SURVIVE" # SURVIVE, DEFEAT, KILL, REJECTED
    is_lethal: bool = False
    failure_reason: Optional[str] = None
    max_hp_delta: int = 0
    permanent_max_hp_bonus_delta: int = 0 # Durable grant accumulator (CombatComponent.permanent_max_hp_bonus)
    atk_delta: int = 0
    def_delta: int = 0
    speed_delta: int = 0
    simultaneous_intents: List[CombatIntent] = field(default_factory=list)
    resource_transfers: List[ResourceTransferIntent] = field(default_factory=list)
    equipment_upd: Optional[EquipmentUpdate] = None # For defender
    attacker_equipment_upd: Optional[EquipmentUpdate] = None
    wound_update: Optional[WoundUpdate] = None
    social_upd: Optional[SocialUpdate] = None
    strategic_upd: Optional[StrategicUpdate] = None
    trace: Dict[str, float] = field(default_factory=dict) # Breakdown of modifiers
    # Fight XP (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): the resolve site's output, every damaging blow this defender took,
    # concatenated in merge (the hit_* fields keep only the last hit). Read only by FightRecordPhase, which routes each blow to BOTH bodies' EntityUpdate.fight_blows, the one
    # carrier FightRecordPatch writes the record from; CombatPatch does not read it.
    fight_blows: Tuple[FightBlow, ...] = ()

    def is_noop(self) -> bool:
        """True when no damage, hp, stat, hazard, intent or resource-transfer change is staged."""
        return (self.damage_taken == 0 and self.hp_delta == 0 and self.attacker_id is None and 
                self.alive_set is None and self.hazard_damage == 0 and self.max_hp_delta == 0 and self.permanent_max_hp_bonus_delta == 0 and self.atk_delta == 0 and 
                self.def_delta == 0 and self.speed_delta == 0 and 
                not self.simultaneous_intents and not self.resource_transfers and not self.fight_blows)

    def merge(self, other: CombatUpdate) -> CombatUpdate:
        """Merges another CombatUpdate into this one, aggregating results."""
        if not other or other.is_noop():
            return self
        changes: Dict[str, Any] = {}
        if other.damage_taken != 0: changes["damage_taken"] = self.damage_taken + other.damage_taken
        if other.hp_delta != 0: changes["hp_delta"] = self.hp_delta + other.hp_delta
        if other.attacker_id is not None: changes.update(attacker_id=other.attacker_id, hit_tick_set=self.hit_tick_set if other.hit_tick_set is None else other.hit_tick_set, hit_damage_set=self.hit_damage_set if other.hit_damage_set is None else other.hit_damage_set, hit_attackers_set=other.hit_attackers_set, hit_damages_set=other.hit_damages_set)  # the later hit replaces the whole set: its attackers and shares go together, never mixed with an earlier hit's
        if other.is_opportunity_attack: changes["is_opportunity_attack"] = True
        if other.alive_set is not None: changes["alive_set"] = other.alive_set
        if other.hazard_damage != 0: changes["hazard_damage"] = self.hazard_damage + other.hazard_damage
        if other.outcome_kind != "SURVIVE":
             changes["outcome_kind"] = other.outcome_kind if (self.outcome_kind == "SURVIVE" or other.outcome_kind == "KILL") else self.outcome_kind
        if other.is_lethal: changes["is_lethal"] = True
        if other.max_hp_delta != 0: changes["max_hp_delta"] = self.max_hp_delta + other.max_hp_delta
        if other.permanent_max_hp_bonus_delta != 0: changes["permanent_max_hp_bonus_delta"] = self.permanent_max_hp_bonus_delta + other.permanent_max_hp_bonus_delta
        if other.atk_delta != 0: changes["atk_delta"] = self.atk_delta + other.atk_delta
        if other.def_delta != 0: changes["def_delta"] = self.def_delta + other.def_delta
        if other.speed_delta != 0: changes["speed_delta"] = self.speed_delta + other.speed_delta
        if other.simultaneous_intents: changes["simultaneous_intents"] = self.simultaneous_intents + other.simultaneous_intents
        if other.resource_transfers: changes["resource_transfers"] = self.resource_transfers + other.resource_transfers
        if other.equipment_upd: changes["equipment_upd"] = other.equipment_upd
        if other.attacker_equipment_upd: changes["attacker_equipment_upd"] = other.attacker_equipment_upd
        if other.wound_update: changes["wound_update"] = other.wound_update
        if other.social_upd: changes["social_upd"] = self.social_upd.merge(other.social_upd) if self.social_upd else other.social_upd
        if other.strategic_upd: changes["strategic_upd"] = self.strategic_upd.merge(other.strategic_upd) if self.strategic_upd else other.strategic_upd
        if other.trace: changes["trace"] = {**self.trace, **other.trace}
        if other.fight_blows: changes["fight_blows"] = self.fight_blows + other.fight_blows
        return replace(self, **changes)


@dataclass(frozen=True, slots=True)
class WoundUpdate:
    """New wounds and scar transitions."""
    wounds_add: List[WoundState] = field(default_factory=list)
    wounds_heal: List[str] = field(default_factory=list)  # wound IDs to heal
    scars_add: List[ScarState] = field(default_factory=list)

    def is_noop(self) -> bool:
        """True when no wound is added or healed and no scar is added."""
        return not self.wounds_add and not self.wounds_heal and not self.scars_add

    def merge(self, other: WoundUpdate) -> WoundUpdate:
        """Fold `other` in: the wound and scar lists concatenate."""
        if not other or other.is_noop():
            return self
        changes: Dict[str, Any] = {}
        if other.wounds_add: changes["wounds_add"] = self.wounds_add + other.wounds_add
        if other.wounds_heal: changes["wounds_heal"] = self.wounds_heal + other.wounds_heal
        if other.scars_add: changes["scars_add"] = self.scars_add + other.scars_add
        return replace(self, **changes)


@dataclass(frozen=True, slots=True)
class StaminaUpdate:
    """Updates to stamina resource."""
    current_delta: float = 0.0
    current_set: Optional[float] = None
    max_stamina_set: Optional[float] = None

    def is_noop(self) -> bool:
        """True when no stamina delta, current value or maximum is staged."""
        return self.current_delta == 0.0 and self.current_set is None and self.max_stamina_set is None

    def merge(self, other: StaminaUpdate) -> StaminaUpdate:
        """Fold `other` in: the current delta adds, a staged current or maximum from `other` wins."""
        if not other or other.is_noop():
            return self
        changes: Dict[str, Any] = {}
        if other.current_delta != 0.0: changes["current_delta"] = self.current_delta + other.current_delta
        if other.current_set is not None: changes["current_set"] = other.current_set
        if other.max_stamina_set is not None: changes["max_stamina_set"] = other.max_stamina_set
        return replace(self, **changes)
