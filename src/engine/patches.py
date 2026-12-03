# Compliance IDs: PERF-015
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Self, Tuple, TYPE_CHECKING

from src.core.giveup_records import GIVEUP_RECORDS_CAP, GiveUpDropCounts, anchored_target
from src.core.service_refusals import SERVICE_REFUSALS_CAP
from src.core.navigation_experience import with_navigation_experience

if TYPE_CHECKING:
    from src.core.state import EntityState, IntentResult
    from src.core.updates import (
        EntityUpdate, InteractionUpdate, IdentityUpdate, NavigationUpdate,
        CombatUpdate, StaminaUpdate, InventoryUpdate, EquipmentUpdate,
        StrategicUpdate, QuestUpdate, SocialUpdate, TaskUpdate,
        AttributeUpdate, RewardUpdate, WoundUpdate
    )
    from src.core.update_models.resources import ResourceTransferIntent


@dataclass(frozen=True, slots=True)
class ComponentPatch:
    """
    Abstract base class for component-specific state deltas.
    Milestone 15: Component-Level Patch Model.
    """
    entity_id: int

    def is_noop(self) -> bool:
        """Returns True if this patch contains absolutely no changes."""
        raise NotImplementedError

    def merge(self, other: Self) -> Self:
        """Merges another patch of the same type into this one."""
        raise NotImplementedError

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        """Applies the patch deltas to the entity/changes dictionary."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True)
class KindPatch(ComponentPatch):
    kind_set: Optional[str] = None

    def is_noop(self) -> bool:
        return self.kind_set is None

    def merge(self, other: KindPatch) -> KindPatch:
        if not other or other.is_noop():
            return self
        return KindPatch(entity_id=self.entity_id, kind_set=other.kind_set if other.kind_set is not None else self.kind_set)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        if self.kind_set is not None and self.kind_set != entity.kind:
            changes["kind"] = self.kind_set


@dataclass(frozen=True, slots=True)
class LifecyclePatch(ComponentPatch):
    lifecycle: Optional[Any] = None # LifecycleUpdate
    active: Optional[bool] = None

    def is_noop(self) -> bool:
        return (self.lifecycle is None or self.lifecycle.is_noop()) and self.active is None

    def merge(self, other: LifecyclePatch) -> LifecyclePatch:
        if not other or other.is_noop():
            return self
        merged_life = self.lifecycle.merge(other.lifecycle) if self.lifecycle and other.lifecycle else (other.lifecycle or self.lifecycle)
        return LifecyclePatch(entity_id=self.entity_id, lifecycle=merged_life, active=other.active if other.active is not None else self.active)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        new_lifecycle = changes.get("lifecycle", entity.lifecycle)
        if self.active is not None and self.active != new_lifecycle.active:
            new_lifecycle = replace(new_lifecycle, active=self.active)
        if self.lifecycle:
            u_life = self.lifecycle
            new_heirlooms = list(new_lifecycle.heirlooms)
            new_heirlooms.extend(u_life.heirlooms_add)
            new_dependents = list(new_lifecycle.dependent_entity_ids)
            new_dependents.extend(u_life.dependent_entity_ids_add)
            new_lifecycle = replace(new_lifecycle,
                age_ticks=new_lifecycle.age_ticks + u_life.age_delta,
                is_permadeath=u_life.is_permadeath_set if u_life.is_permadeath_set is not None else new_lifecycle.is_permadeath,
                death_tick=u_life.death_tick_set if u_life.death_tick_set is not None else new_lifecycle.death_tick,
                death_reason=u_life.death_reason_set if u_life.death_reason_set is not None else new_lifecycle.death_reason,
                death_record=u_life.death_record_set if u_life.death_record_set is not None else new_lifecycle.death_record,
                heir_entity_id=u_life.heir_entity_id_set if u_life.heir_entity_id_set is not None else new_lifecycle.heir_entity_id,
                heirlooms=tuple(new_heirlooms),
                parent_a_entity_id=u_life.parent_a_entity_id_set if u_life.parent_a_entity_id_set is not None else new_lifecycle.parent_a_entity_id,
                parent_b_entity_id=u_life.parent_b_entity_id_set if u_life.parent_b_entity_id_set is not None else new_lifecycle.parent_b_entity_id,
                dependent_entity_ids=tuple(new_dependents),
                birth_tick=u_life.birth_tick_set if u_life.birth_tick_set is not None else new_lifecycle.birth_tick,
                birth_city_id=u_life.birth_city_id_set if u_life.birth_city_id_set is not None else new_lifecycle.birth_city_id,
                reproduction_cooldowns=(
                    {**{k: v for k, v in new_lifecycle.reproduction_cooldowns.items() if k not in u_life.reproduction_cooldowns_remove},
                     **u_life.reproduction_cooldowns_add}
                    if u_life.reproduction_cooldowns_add or u_life.reproduction_cooldowns_remove else new_lifecycle.reproduction_cooldowns
                ),
                genetic_profile=u_life.genetic_profile_set if u_life.genetic_profile_set is not None else new_lifecycle.genetic_profile,
                pregnancy=None if u_life.pregnancy_clear else (u_life.pregnancy_set if u_life.pregnancy_set is not None else new_lifecycle.pregnancy),
            )
            # A passive cause is only meaningful while no other death is recorded: once a different
            # death_reason lands (e.g. COMBAT on the same tick the passive write fired), the stale
            # cause is cleared so it never surfaces on that entity's record.
            stale_cause = new_lifecycle.passive_death_cause
            if (stale_cause is not None and new_lifecycle.death_reason is not None
                    and new_lifecycle.death_reason != stale_cause.value):
                new_lifecycle = replace(new_lifecycle, passive_death_cause=None, passive_death_cause_tick=None)
        if new_lifecycle is not entity.lifecycle:
            changes["lifecycle"] = new_lifecycle


@dataclass(frozen=True, slots=True)
class BiologicalPatch(ComponentPatch):
    biological: Optional[Any] = None # BiologicalUpdate

    def is_noop(self) -> bool:
        return self.biological is None or self.biological.is_noop()

    def merge(self, other: BiologicalPatch) -> BiologicalPatch:
        if not other or other.is_noop():
            return self
        merged_bio = self.biological.merge(other.biological) if self.biological and other.biological else (other.biological or self.biological)
        return BiologicalPatch(entity_id=self.entity_id, biological=merged_bio)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        if self.biological:
            u_bio = self.biological
            new_bio = changes.get("biological", entity.biological)
            changes["biological"] = replace(new_bio,
                sleep_debt=u_bio.sleep_debt_set if u_bio.sleep_debt_set is not None else max(0.0, min(100.0, new_bio.sleep_debt + u_bio.sleep_debt_delta)),
                hunger=u_bio.hunger_set if u_bio.hunger_set is not None else max(0.0, min(100.0, new_bio.hunger + u_bio.hunger_delta)),
                rest_pressure=new_bio.rest_pressure + u_bio.rest_pressure_delta,
                last_meal_tick=u_bio.last_meal_tick_set if u_bio.last_meal_tick_set is not None else new_bio.last_meal_tick,
                last_sleep_tick=u_bio.last_sleep_tick_set if u_bio.last_sleep_tick_set is not None else new_bio.last_sleep_tick,
                well_rested_until=u_bio.well_rested_until_set if u_bio.well_rested_until_set is not None else new_bio.well_rested_until
            )


@dataclass(frozen=True, slots=True)
class InteractionPatch(ComponentPatch):
    interaction: Optional[Any] = None # InteractionUpdate

    def is_noop(self) -> bool:
        return self.interaction is None or self.interaction.is_noop()

    def merge(self, other: InteractionPatch) -> InteractionPatch:
        if not other or other.is_noop():
            return self
        merged_int = self.interaction.merge(other.interaction) if self.interaction and other.interaction else (other.interaction or self.interaction)
        return InteractionPatch(entity_id=self.entity_id, interaction=merged_int)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        from src.core.state import InteractionComponent
        if self.interaction:
            u_int = self.interaction
            if u_int.reset:
                changes["interaction"] = InteractionComponent()
            else:
                new_int = changes.get("interaction", entity.interaction)
                changes["interaction"] = replace(new_int,
                    target_node_id=u_int.target_node_id if u_int.target_node_id is not None else new_int.target_node_id,
                    progress=new_int.progress + u_int.progress_delta,
                    kind=u_int.kind if u_int.kind is not None else new_int.kind
                )


@dataclass(frozen=True, slots=True)
class IdentityPatch(ComponentPatch):
    identity: Optional[Any] = None # IdentityUpdate
    group_id_set: Optional[int] = None
    intent_results: List[Any] = field(default_factory=list) # List[IntentResult]
    property_updates: Dict[str, Any] = field(default_factory=dict)

    def is_noop(self) -> bool:
        return ((self.identity is None or self.identity.is_noop()) and 
                self.group_id_set is None and not self.intent_results and not self.property_updates)

    def merge(self, other: IdentityPatch) -> IdentityPatch:
        if not other or other.is_noop():
            return self
        merged_id = self.identity.merge(other.identity) if self.identity and other.identity else (other.identity or self.identity)
        return IdentityPatch(
            entity_id=self.entity_id,
            identity=merged_id,
            group_id_set=other.group_id_set if other.group_id_set is not None else self.group_id_set,
            intent_results=self.intent_results + other.intent_results,
            property_updates={**self.property_updates, **other.property_updates}
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace, ApplyPath
        from src.core.state import ReadOnlyDict
        from src.progression.veterancy import VeterancyService
        
        new_id = changes.get("identity", entity.identity)
        rl = new_id.role
        fac = new_id.faction
        rec = set(new_id.known_recipes)
        tgt = new_id.craft_target
        lvl = new_id.evolution_level
        ep = new_id.evolution_points
        vp = new_id.veterancy_points
        vrank = new_id.veterancy_rank
        ap = new_id.unspent_ap
        tm = new_id.territory_maturity
        sk = set(new_id.learned_skills)
        tr = set(new_id.traits)
        brk = set(new_id.active_breakthroughs)
        cds = dict(new_id.cooldowns)
        ls = new_id.life_stage
        cls_id = new_id.class_id

        if self.identity:
            u_id = self.identity
            if u_id.role_set is not None: rl = u_id.role_set
            if u_id.faction_set is not None: fac = u_id.faction_set
            rec |= set(u_id.recipes_learned)
            if u_id.craft_target is not None: tgt = u_id.craft_target
            if u_id.evolution_level_set is not None: lvl = u_id.evolution_level_set
            if u_id.life_stage_set is not None: ls = u_id.life_stage_set
            if u_id.class_id_set is not None: cls_id = u_id.class_id_set
            ep += u_id.evolution_points_delta
            if u_id.veterancy_points_delta != 0:
                proc_id = VeterancyService.process_points(new_id, u_id.veterancy_points_delta)
                vp = proc_id.veterancy_points
                vrank = proc_id.veterancy_rank
            if u_id.unspent_ap_set is not None: ap = u_id.unspent_ap_set
            else: ap += u_id.unspent_ap_delta
            tm += u_id.territory_maturity_delta
            sk |= set(u_id.learned_skills)
            tr = (tr | set(u_id.traits_add)) - set(u_id.traits_remove)
            brk |= set(u_id.breakthroughs_add)
            cds.update(u_id.cooldown_updates)
            
        gid = new_id.group_id
        if self.group_id_set is not None:
            gid = None if self.group_id_set == -1 else self.group_id_set
        
        props = dict(new_id.properties)
        if self.property_updates:
            props.update(self.property_updates)
            
        intents = tuple(self.intent_results) if self.intent_results else new_id.latest_intent_results
        if not self.identity and self.group_id_set is None and not self.property_updates and self.intent_results:
            changes["identity"] = ApplyPath._fast_replace_identity(new_id, intents)
        else:
            changes["identity"] = replace(new_id, role=rl, faction=fac, known_recipes=frozenset(rec),
                                          craft_target=tgt, evolution_level=lvl, life_stage=ls, class_id=cls_id,
                                          evolution_points=ep,
                                          veterancy_points=vp, veterancy_rank=vrank, unspent_ap=ap,
                                          territory_maturity=tm, learned_skills=frozenset(sk),
                                          traits=frozenset(tr), active_breakthroughs=frozenset(brk),
                                          cooldowns=ReadOnlyDict(cds), group_id=gid, properties=ReadOnlyDict(props),
                                          latest_intent_results=intents)



def _target_and_path(u_nav: Any, stored_nav: Any) -> tuple:
    """The stored target and path a navigation update leaves: the anchor rule (`anchored_target`: the give-up record's anchor and the update's `target_clear_anchors` drop a same-update set near them and clear a stored target near them, with the
    path) and otherwise today's precedence (a set wins, else a clear clears, else the stored value stays)."""
    target, drop_path = anchored_target(u_nav.target_set, bool(u_nav.target_clear or u_nav.clear_target), stored_nav.target, u_nav.giveup_record_add, u_nav.target_clear_anchors)
    path = None if drop_path else u_nav.path_set if u_nav.path_set is not None else (None if u_nav.clear_path else stored_nav.path)
    return target, path


def _purpose_and_gate(u_nav: Any, stored_nav: Any, final_target: Any) -> tuple:
    """The stored target's purpose and gate flag after a navigation update (the #996 rework, design section 4): they are written ONLY together with the target the patch keeps.
    A cleared target takes neither; a target that is not the stored one takes the update's own (a write with no purpose stores None and False); the target that stays the stored one keeps the stored pair,
    unless the update re-emits that same target and names them. So when `anchored_target` DROPS the update's set and keeps the stored target, the dropped write's purpose and flag are dropped with it."""
    if final_target is None:
        return None, False
    if final_target != stored_nav.target:
        return u_nav.target_purpose_set, bool(u_nav.target_gated_set)
    if u_nav.target_set is not None and final_target == u_nav.target_set:
        purpose = u_nav.target_purpose_set if u_nav.target_purpose_set is not None else stored_nav.target_purpose
        gated = u_nav.target_gated_set if u_nav.target_gated_set is not None else stored_nav.target_gated
        return purpose, gated
    return stored_nav.target_purpose, stored_nav.target_gated


def _arrived_flag(u_nav: Any, stored_nav: Any, final_target: Any) -> bool:
    """The arrived-this-attempt flag a navigation update leaves (ruling 476631fe, owner #715 7130852946): it belongs to the target the patch KEEPS, decided here next to `_purpose_and_gate` from ``final_target``. No target
    kept: False. A kept target that is not the stored one (a new value, or the update's set replacing it): False, so a True measured on the old target is dropped with it (safe: the next resolve measures again). The target that
    stays the stored one keeps the stored flag, or takes True when movement measured the arrival in this update. Covers target_clear, clear_target, the give-up drops, the A'' anchor clears and lodging's `_without_walk` in one place."""
    if final_target is None or final_target != stored_nav.target:
        return False
    return bool(stored_nav.arrived_this_attempt or u_nav.arrived_this_attempt_set)


@dataclass(frozen=True, slots=True)
class NavigationPatch(ComponentPatch):
    navigation: Optional[Any] = None # NavigationUpdate
    new_position: Optional[tuple[float, float]] = None
    moved_this_tick: bool = False

    def is_noop(self) -> bool:
        return (self.navigation is None or self.navigation.is_noop()) and self.new_position is None and not self.moved_this_tick

    @staticmethod
    def _apply_service_refusals(new_nav: Any, u_nav: Any, replace: Any) -> Any:
        """K2 fix B: the typed service refusals. The clear (that (action, building) was delivered) is applied first, then an append of the same update; the oldest past SERVICE_REFUSALS_CAP is dropped."""
        if u_nav.service_refusal_clear is not None:
            cleared = u_nav.service_refusal_clear
            new_nav = replace(new_nav, service_refusals=tuple(r for r in new_nav.service_refusals if (r.action, r.building) != cleared))
        if u_nav.service_refusal_add is not None:
            new_nav = replace(new_nav, service_refusals=(*new_nav.service_refusals, u_nav.service_refusal_add)[-SERVICE_REFUSALS_CAP:])
        return new_nav

    def merge(self, other: NavigationPatch) -> NavigationPatch:
        if not other or other.is_noop():
            return self
        merged_nav = self.navigation.merge(other.navigation) if self.navigation and other.navigation else (other.navigation or self.navigation)
        return NavigationPatch(
            entity_id=self.entity_id,
            navigation=merged_nav,
            new_position=other.new_position if other.new_position is not None else self.new_position,
            moved_this_tick=self.moved_this_tick or other.moved_this_tick
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace, ApplyPath
        new_nav = changes.get("navigation", entity.navigation)
        if self.navigation:
            u_nav = self.navigation
            final_target, final_path = _target_and_path(u_nav, new_nav)  # F2 v2.2a A'': an anchor (the give-up's, or the strategic pass's) drops a same-update set near it and clears a stored target near it (the path with it); anywhere else today's precedence
            final_purpose, final_gated = _purpose_and_gate(u_nav, new_nav, final_target)
            new_nav = replace(
                new_nav,
                target=final_target,
                target_purpose=final_purpose,
                target_gated=final_gated,
                arrived_this_attempt=_arrived_flag(u_nav, new_nav, final_target),
                movement_mode=u_nav.movement_mode_set if u_nav.movement_mode_set is not None else new_nav.movement_mode,
                path=final_path,
                moved_recently=u_nav.moved_recently_set if u_nav.moved_recently_set is not None else new_nav.moved_recently,
                # last_failure_reason is the outcome of the LAST step: codes come from any action writer, ONLY a successful movement step clears it with the typed `failure_reason_clear`, and a bare None
                # (a held step) leaves it as it was. A code set in the same update wins over the clear.
                last_failure_reason=u_nav.failure_reason if u_nav.failure_reason is not None else (None if u_nav.failure_reason_clear else new_nav.last_failure_reason),
                region_id=u_nav.region_id_set if u_nav.region_id_set is not None else new_nav.region_id,
                wait_count=new_nav.wait_count + u_nav.wait_count_delta,
                oscillation_count=new_nav.oscillation_count + u_nav.oscillation_count_delta,
                last_position=u_nav.last_position_set if u_nav.last_position_set is not None else new_nav.last_position,
                step_ready_tick=u_nav.step_ready_tick_set if u_nav.step_ready_tick_set is not None else new_nav.step_ready_tick,
                lodged_in=None if u_nav.lodged_in_clear else (u_nav.lodged_in_set if u_nav.lodged_in_set is not None else new_nav.lodged_in),
                last_moved_tick=u_nav.last_moved_tick_set if u_nav.last_moved_tick_set is not None else new_nav.last_moved_tick,
            )
            # 2.213 (COMB-356, F1): the way-round count belongs to the pursuit, not to one stored tile. Only the give-up (wayround_clear) ends it here; a target re-write or a clear does not,
            # and resolve_move's anchor and quiet tests at the next event decide whether the count continues. The movement update's count, best distance, anchor and tick land.
            if u_nav.wayround_clear:
                new_nav = replace(new_nav, wayround_count=0, wayround_best_distance=None, wayround_anchor=None, wayround_last_tick=None)
            elif u_nav.wayround_count_set is not None:
                new_nav = replace(new_nav, wayround_count=u_nav.wayround_count_set, wayround_best_distance=u_nav.wayround_best_distance_set,
                                  wayround_anchor=u_nav.wayround_anchor_set, wayround_last_tick=u_nav.wayround_last_tick_set)
            # F2: the typed give-up records. The clear (the strategic pass consumed them) is applied first, then an append of the same update (a new give-up this tick survives a clear); a record
            # past GIVEUP_RECORDS_CAP drops the oldest and is counted (observability only).
            if u_nav.giveup_records_clear:
                new_nav = replace(new_nav, giveup_records=())
            if u_nav.giveup_record_add is not None:
                held = (*new_nav.giveup_records, u_nav.giveup_record_add)
                for _ in range(max(0, len(held) - GIVEUP_RECORDS_CAP)):
                    GiveUpDropCounts.note()
                new_nav = replace(new_nav, giveup_records=held[-GIVEUP_RECORDS_CAP:])
            new_nav = NavigationPatch._apply_service_refusals(new_nav, u_nav, replace)  # K2 fix B (the same statements, extracted; `replace` is this method's own)
        if self.new_position:
            if self.new_position != entity.navigation.position:
                new_nav = ApplyPath._fast_replace_navigation(new_nav, self.new_position, None)
        
        if new_nav is not entity.navigation:
            changes["navigation"] = new_nav


def _hit_attackers_and_damages(u_com: Any) -> tuple:
    """The attackers of a hit and the share each took, from a CombatUpdate: the group fields when set, else one attacker holding the whole damage (none when the update names no attacker)."""
    attackers = u_com.hit_attackers_set
    if attackers is None:
        attackers = (u_com.attacker_id,) if u_com.attacker_id is not None else ()
    damages = u_com.hit_damages_set
    if damages is None:
        whole = u_com.hit_damage_set if u_com.hit_damage_set is not None else u_com.damage_taken
        damages = (whole,) if u_com.attacker_id is not None else ()
    return attackers, damages


@dataclass(frozen=True, slots=True)
class CombatPatch(ComponentPatch):
    combat: Optional[Any] = None # CombatUpdate
    readiness_delta: float = 0.0

    def is_noop(self) -> bool:
        return (self.combat is None or self.combat.is_noop()) and self.readiness_delta == 0.0

    def merge(self, other: CombatPatch) -> CombatPatch:
        if not other or other.is_noop():
            return self
        merged_com = self.combat.merge(other.combat) if self.combat and other.combat else (other.combat or self.combat)
        return CombatPatch(
            entity_id=self.entity_id,
            combat=merged_com,
            readiness_delta=self.readiness_delta + other.readiness_delta
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        new_combat = changes.get("combat", entity.combat)
        if self.combat:
            u_com = self.combat
            new_max_hp = new_combat.max_hp + u_com.max_hp_delta
            new_hp = min(new_max_hp, max(0, new_combat.hp + u_com.hp_delta))  # health never exceeds max_hp: the one point every CombatUpdate goes through
            # The last body to take hp from this one by a hit (a damaging resolution only: a hazard drain carries no attacker).
            last_attacker = u_com.attacker_id if (u_com.attacker_id is not None and u_com.damage_taken > 0) else new_combat.last_attacker_id
            # The tick of that same hit, so (last_attacker_id, last_hit_tick) always name one hit; a hit that carries no tick leaves it as it was.
            hit_landed = u_com.attacker_id is not None and u_com.damage_taken > 0 and u_com.hit_tick_set is not None
            # The attackers of that hit and the share each took: a hit that names no group is one attacker holding the whole damage, so every landed hit leaves the pair in step with last_attacker_id / last_hit_damage.
            hit_attackers, hit_damages = _hit_attackers_and_damages(u_com)
            new_combat = replace(new_combat, 
                hp=new_hp, 
                max_hp=new_max_hp,
                last_attacker_id=last_attacker,
                last_hit_tick=u_com.hit_tick_set if hit_landed else new_combat.last_hit_tick,
                last_hit_damage=u_com.hit_damage_set if (hit_landed and u_com.hit_damage_set is not None) else new_combat.last_hit_damage,
                last_hit_attackers=hit_attackers if hit_landed else new_combat.last_hit_attackers,
                last_hit_damages=hit_damages if hit_landed else new_combat.last_hit_damages,
                permanent_max_hp_bonus=new_combat.permanent_max_hp_bonus + u_com.permanent_max_hp_bonus_delta,
                alive=(new_combat.alive and new_hp > 0) if u_com.alive_set is None else u_com.alive_set,  # a dead body is not read alive by a bare hp_delta (explicit alive_set unchanged)
                atk=new_combat.atk + u_com.atk_delta,
                def_stat=new_combat.def_stat + u_com.def_delta,
                speed=new_combat.speed + u_com.speed_delta,
            )
        if self.readiness_delta != 0.0:
            new_combat = replace(new_combat, readiness=max(0.0, min(100.0, new_combat.readiness + self.readiness_delta)))
        
        if new_combat is not entity.combat:
            changes["combat"] = new_combat


@dataclass(frozen=True, slots=True)
class StaminaPatch(ComponentPatch):
    stamina_update: Optional[Any] = None # StaminaUpdate

    def is_noop(self) -> bool:
        return self.stamina_update is None or self.stamina_update.is_noop()

    def merge(self, other: StaminaPatch) -> StaminaPatch:
        if not other or other.is_noop():
            return self
        merged_stam = self.stamina_update.merge(other.stamina_update) if self.stamina_update and other.stamina_update else (other.stamina_update or self.stamina_update)
        return StaminaPatch(entity_id=self.entity_id, stamina_update=merged_stam)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import ApplyPath
        if self.stamina_update:
            u_stam = self.stamina_update
            new_stamina = changes.get("stamina", entity.stamina)
            new_stamina = ApplyPath._fast_replace_stamina(
                new_stamina,
                max(0.0, min(u_stam.max_stamina_set or new_stamina.max_stamina, (u_stam.current_set if u_stam.current_set is not None else new_stamina.current) + u_stam.current_delta)),
                u_stam.max_stamina_set
            )
            if new_stamina is not entity.stamina:
                changes["stamina"] = new_stamina


@dataclass(frozen=True, slots=True)
class InventoryPatch(ComponentPatch):
    inventory: Optional[Any] = None # InventoryUpdate
    resource_transfers: List[Any] = field(default_factory=list) # List[ResourceTransferIntent]

    def is_noop(self) -> bool:
        return (self.inventory is None or self.inventory.is_noop()) and not self.resource_transfers

    def merge(self, other: InventoryPatch) -> InventoryPatch:
        if not other or other.is_noop():
            return self
        merged_inv = self.inventory.merge(other.inventory) if self.inventory and other.inventory else (other.inventory or self.inventory)
        return InventoryPatch(
            entity_id=self.entity_id,
            inventory=merged_inv,
            resource_transfers=self.resource_transfers + other.resource_transfers
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.core.inventory import InventoryService
        new_inv = changes.get("inventory", entity.inventory)
        if self.inventory:
            new_inv = InventoryService.apply_update(new_inv, self.inventory)
        if self.resource_transfers:
            for transfer in self.resource_transfers:
                new_inv = InventoryService.apply_transfer(new_inv, transfer)
        
        if new_inv is not entity.inventory:
            changes["inventory"] = new_inv


@dataclass(frozen=True, slots=True)
class EquipmentPatch(ComponentPatch):
    equipment: Optional[Any] = None # EquipmentUpdate

    def is_noop(self) -> bool:
        return self.equipment is None or self.equipment.is_noop()

    def merge(self, other: EquipmentPatch) -> EquipmentPatch:
        if not other or other.is_noop():
            return self
        merged_eq = self.equipment.merge(other.equipment) if self.equipment and other.equipment else (other.equipment or self.equipment)
        return EquipmentPatch(entity_id=self.entity_id, equipment=merged_eq)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        from src.core.state import ReadOnlyDict
        if self.equipment:
            u_eq = self.equipment
            new_eq = changes.get("equipment", entity.equipment)
            new_slots = dict(new_eq.slots)
            new_slots.update(u_eq.slot_updates)
            
            new_durability = dict(new_eq.durability)
            for slot, delta in u_eq.durability_delta.items():
                new_durability[slot] = max(0.0, min(100.0, new_durability.get(slot, 100.0) + delta))
            for slot, val in u_eq.durability_set.items():
                new_durability[slot] = max(0.0, min(100.0, val))
                
            changes["equipment"] = replace(new_eq, slots=ReadOnlyDict(new_slots), durability=ReadOnlyDict(new_durability))


@dataclass(frozen=True, slots=True)
class StrategicPatch(ComponentPatch):
    strategic: Optional[Any] = None # StrategicUpdate

    def is_noop(self) -> bool:
        return self.strategic is None or self.strategic.is_noop()

    def merge(self, other: StrategicPatch) -> StrategicPatch:
        if not other or other.is_noop():
            return self
        merged_strat = self.strategic.merge(other.strategic) if self.strategic and other.strategic else (other.strategic or self.strategic)
        return StrategicPatch(entity_id=self.entity_id, strategic=merged_strat)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace, shallow_freeze
        if self.strategic:
            u_strat = self.strategic
            new_strat = changes.get("strategic", entity.strategic)
            
            def merge_dict(current_dict, add_list, remove_list):
                if not add_list and not remove_list:
                    return current_dict
                res = dict(current_dict)
                for item in add_list:
                    res[item.id] = item
                for item_id in remove_list:
                    res.pop(item_id, None)
                return res

            def merge_committed_intentions(current_tuple, add_list, remove_list):
                if not add_list and not remove_list:
                    return current_tuple
                by_id = {ci.intention_id: ci for ci in current_tuple}
                for item in add_list:
                    by_id[item.intention_id] = item
                for item_id in remove_list:
                    by_id.pop(item_id, None)
                return tuple(sorted(by_id.values(), key=lambda ci: ci.sequence_index))

            nb = merge_dict(new_strat.blockers, u_strat.blockers_add_or_update, u_strat.blockers_remove)
            nl = merge_dict(new_strat.leads, u_strat.leads_add_or_update, u_strat.leads_remove)
            nd = merge_dict(new_strat.directives, u_strat.directives_add_or_update, u_strat.directives_remove)
            np = merge_dict(new_strat.projects, u_strat.projects_add_or_update, u_strat.projects_remove)
            nc = merge_dict(new_strat.concerns, u_strat.concerns_add_or_update, u_strat.concerns_remove)
            ncz = merge_dict(new_strat.candidate_zones, u_strat.candidate_zones_add_or_update, u_strat.candidate_zones_remove)
            nh = merge_dict(new_strat.hypotheses, u_strat.hypotheses_add_or_update, u_strat.hypotheses_remove)
            ncon = merge_dict(new_strat.contracts, u_strat.contracts_add_or_update, u_strat.contracts_remove)
            nmar = merge_dict(new_strat.marriages, u_strat.marriages_add_or_update, u_strat.marriages_remove)
            nbel = merge_dict(new_strat.beliefs, u_strat.beliefs_add_or_update, u_strat.beliefs_remove)
            ntp = list(new_strat.turning_points) + u_strat.turning_points_add
            
            max_tps = getattr(new_strat.profile, "max_turning_points", 20)
            if len(ntp) > max_tps:
                ntp = ntp[-max_tps:]
                
            nbor = new_strat.boredom
            if u_strat.boredom_delta:
                nbor = dict(nbor)
                for k, d in u_strat.boredom_delta.items():
                    nbor[k] = nbor.get(k, 0.0) + d

            ntrust = new_strat.source_trust
            if u_strat.source_trust_updates:
                ntrust = dict(ntrust)
                for entry in u_strat.source_trust_updates:
                    ntrust[entry.entity_id] = entry

            nci = merge_committed_intentions(new_strat.committed_intentions, u_strat.committed_intentions_add_or_update, u_strat.committed_intentions_remove)

            new_strat = replace(new_strat,
                blockers=shallow_freeze(nb), leads=shallow_freeze(nl), directives=shallow_freeze(nd),
                projects=shallow_freeze(np), concerns=shallow_freeze(nc), candidate_zones=shallow_freeze(ncz),
                hypotheses=shallow_freeze(nh), contracts=shallow_freeze(ncon), marriages=shallow_freeze(nmar), turning_points=tuple(ntp),
                boredom=shallow_freeze(nbor), source_trust=shallow_freeze(ntrust), beliefs=shallow_freeze(nbel),
                committed_intentions=nci,
                current_project_id=u_strat.current_project_id_set if u_strat.current_project_id_set is not None else new_strat.current_project_id,
                current_objective_id=u_strat.current_objective_id_set if u_strat.current_objective_id_set is not None else new_strat.current_objective_id,
                # Idea 59/65: intentionally the REVERSE of every other _set field above -- an
                # already-set home_region_id always wins over a proposed update. A refugee's
                # home_region_id must keep pointing at their *original* home through displacement;
                # only a still-unset home_region_id (a fresh birth, or an entity displaced before
                # ever having one) accepts the proposed value.
                home_region_id=new_strat.home_region_id if new_strat.home_region_id is not None else u_strat.home_region_id_set
            )
            changes["strategic"] = new_strat


@dataclass(frozen=True, slots=True)
class QuestPatch(ComponentPatch):
    quest: Optional[Any] = None # QuestUpdate

    def is_noop(self) -> bool:
        return self.quest is None or self.quest.is_noop()

    def merge(self, other: QuestPatch) -> QuestPatch:
        if not other or other.is_noop():
            return self
        merged_q = self.quest.merge(other.quest) if self.quest and other.quest else (other.quest or self.quest)
        return QuestPatch(entity_id=self.entity_id, quest=merged_q)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace, shallow_freeze
        from src.core.quests import QuestState
        from src.quests.service import QuestService
        if self.quest:
            new_strat = changes.get("strategic", entity.strategic)
            np = dict(new_strat.projects)
            q_updates = self.quest.multi_updates if self.quest.multi_updates else [self.quest]
            for qu in q_updates:
                q_id = qu.quest_id
                project = np.get(q_id)
                if project and isinstance(project, QuestState):
                    updated_quest = QuestService.add_progress(project, qu.progress_delta)
                    if qu.status_set is not None:
                        updated_quest = replace(updated_quest, quest_status=qu.status_set)
                    np[q_id] = updated_quest
            changes["strategic"] = replace(new_strat, projects=shallow_freeze(np))


@dataclass(frozen=True, slots=True)
class SocialPatch(ComponentPatch):
    social: Optional[Any] = None # SocialUpdate

    def is_noop(self) -> bool:
        return self.social is None or self.social.is_noop()

    def merge(self, other: SocialPatch) -> SocialPatch:
        if not other or other.is_noop():
            return self
        merged_soc = self.social.merge(other.social) if self.social and other.social else (other.social or self.social)
        return SocialPatch(entity_id=self.entity_id, social=merged_soc)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.systems.social_systems.relationships import RelationshipService
        if self.social:
            changes["social"] = RelationshipService.process_update(changes.get("social", entity.social), self.social)


@dataclass(frozen=True, slots=True)
class TaskPatch(ComponentPatch):
    task: Optional[Any] = None # TaskUpdate

    def is_noop(self) -> bool:
        return self.task is None or self.task.is_noop()

    def merge(self, other: TaskPatch) -> TaskPatch:
        if not other or other.is_noop():
            return self
        merged_task = self.task.merge(other.task) if self.task and other.task else (other.task or self.task)
        return TaskPatch(entity_id=self.entity_id, task=merged_task)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        if self.task:
            new_task = replace(entity.task, 
                work_kind=self.task.work_kind_set if self.task.work_kind_set is not None else entity.task.work_kind,
                payload=self.task.payload_set if self.task.payload_set is not None else entity.task.payload
            )
            if new_task != entity.task:
                changes["task"] = new_task


@dataclass(frozen=True, slots=True)
class AttributePatch(ComponentPatch):
    attributes: Optional[Any] = None # AttributeUpdate

    def is_noop(self) -> bool:
        return self.attributes is None or self.attributes.is_noop()

    def merge(self, other: AttributePatch) -> AttributePatch:
        if not other or other.is_noop():
            return self
        merged_att = self.attributes.merge(other.attributes) if self.attributes and other.attributes else (other.attributes or self.attributes)
        return AttributePatch(entity_id=self.entity_id, attributes=merged_att)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        from src.engine.rpg_depth import enforce_attribute_caps
        if self.attributes:
            u_att = self.attributes
            new_att = changes.get("attributes", entity.attributes)
            raw_att = replace(new_att,
                strength=new_att.strength + u_att.strength_delta,
                agility=new_att.agility + u_att.agility_delta,
                vitality=new_att.vitality + u_att.vitality_delta,
                endurance=new_att.endurance + u_att.endurance_delta,
                intelligence=new_att.intelligence + u_att.intelligence_delta,
                spirit=new_att.spirit + u_att.spirit_delta,
                wisdom=new_att.wisdom + u_att.wisdom_delta,
                perception=new_att.perception + u_att.perception_delta,
                charisma=new_att.charisma + u_att.charisma_delta
            )
            cap_deltas = enforce_attribute_caps(raw_att)
            if cap_deltas:
                raw_att = replace(raw_att, **{
                    attr_name: getattr(raw_att, attr_name) + delta
                    for attr_name, delta in (
                        (key[: -len("_delta")], val) for key, val in cap_deltas.items()
                    )
                })
            changes["attributes"] = raw_att


@dataclass(frozen=True, slots=True)
class RewardPatch(ComponentPatch):
    reward: Optional[Any] = None # RewardUpdate

    def is_noop(self) -> bool:
        return self.reward is None or self.reward.is_noop()

    def merge(self, other: RewardPatch) -> RewardPatch:
        if not other or other.is_noop():
            return self
        merged_rew = self.reward.merge(other.reward) if self.reward and other.reward else (other.reward or self.reward)
        return RewardPatch(entity_id=self.entity_id, reward=merged_rew)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        from src.progression.leveling import LevelingService
        if self.reward and self.reward.xp_gain > 0:
            new_id = changes.get("identity", entity.identity)
            prog_upd = LevelingService.process_progression(new_id, self.reward.xp_gain)
            changes["identity"] = replace(new_id,
                evolution_level=prog_upd.evolution_level_set if prog_upd.evolution_level_set is not None else new_id.evolution_level,
                evolution_points=new_id.evolution_points + prog_upd.evolution_points_delta,
                unspent_ap=new_id.unspent_ap + prog_upd.unspent_ap_delta
            )


@dataclass(frozen=True, slots=True)
class WoundPatch(ComponentPatch):
    wound_update: Optional[Any] = None # WoundUpdate

    def is_noop(self) -> bool:
        return self.wound_update is None or self.wound_update.is_noop()

    def merge(self, other: WoundPatch) -> WoundPatch:
        if not other or other.is_noop():
            return self
        merged_w = self.wound_update.merge(other.wound_update) if self.wound_update and other.wound_update else (other.wound_update or self.wound_update)
        return WoundPatch(entity_id=self.entity_id, wound_update=merged_w)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        if self.wound_update:
            new_com = changes.get("combat", entity.combat)
            new_wounds = list(new_com.wounds)
            new_scars = list(new_com.scars)
            new_wounds.extend(self.wound_update.wounds_add)
            new_scars.extend(self.wound_update.scars_add)
            if self.wound_update.wounds_heal:
                new_wounds = [w if w.id not in self.wound_update.wounds_heal else replace(w, healed=True) for w in new_wounds]
            new_com = replace(new_com, wounds=tuple(new_wounds), scars=tuple(new_scars))
            changes["combat"] = new_com


@dataclass(frozen=True, slots=True)
class StatusEffectPatch(ComponentPatch):
    status_effect_update: Optional[Any] = None  # StatusEffectUpdate

    def is_noop(self) -> bool:
        return self.status_effect_update is None or self.status_effect_update.is_noop()

    def merge(self, other: StatusEffectPatch) -> StatusEffectPatch:
        if not other or other.is_noop():
            return self
        merged = (self.status_effect_update.merge(other.status_effect_update)
                  if self.status_effect_update and other.status_effect_update
                  else (other.status_effect_update or self.status_effect_update))
        return StatusEffectPatch(entity_id=self.entity_id, status_effect_update=merged)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.engine.apply import replace
        if self.status_effect_update:
            new_com = changes.get("combat", entity.combat)
            new_effects = list(new_com.status_effects)
            if self.status_effect_update.effects_remove:
                new_effects = [e for e in new_effects if e.kind not in self.status_effect_update.effects_remove]
            new_effects.extend(self.status_effect_update.effects_add)
            new_com = replace(new_com, status_effects=tuple(new_effects))
            changes["combat"] = new_com


@dataclass(frozen=True, slots=True)
class FightRecordPatch(ComponentPatch):
    """Writes CombatComponent.fight_record from EntityUpdate.fight_blows / fight_record_clear (levelling step 2,
    TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES). Its own patch, not CombatPatch, so a blow's attacker gets no CombatUpdate
    (dirty marking, the hostile cache and the event shapers read `combat is not None`). The clear first (a grant or a death), then each blow this body dealt or took, in update
    order: a new opponent is appended with its level and band from the blow; the record opens at the first blow's tick with this body's own level and band from that blow
    (the grant is "as the fight was"), and last_blow_tick is the latest blow's."""
    fight_blows: Tuple[Any, ...] = ()
    fight_record_clear: bool = False

    def is_noop(self) -> bool:
        return not self.fight_blows and not self.fight_record_clear

    def merge(self, other: FightRecordPatch) -> FightRecordPatch:
        if not other or other.is_noop():
            return self
        return FightRecordPatch(entity_id=self.entity_id, fight_blows=self.fight_blows + other.fight_blows,
                                fight_record_clear=self.fight_record_clear or other.fight_record_clear)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        from src.core.state import FightOpponent, FightRecord
        from src.engine.apply import replace
        combat = changes.get("combat", entity.combat)
        record = None if self.fight_record_clear else combat.fight_record
        me = self.entity_id
        for blow in self.fight_blows:
            if blow.defender_id == me:
                opp_id, opp_level, opp_band, own_level, own_band, dealt, taken = (blow.attacker_id, blow.attacker_level, blow.attacker_band,
                                                                                  blow.defender_level, blow.defender_band, 0, blow.damage)
            elif blow.attacker_id == me:
                opp_id, opp_level, opp_band, own_level, own_band, dealt, taken = (blow.defender_id, blow.defender_level, blow.defender_band,
                                                                                  blow.attacker_level, blow.attacker_band, blow.damage, 0)
            else:
                continue
            if record is None:
                record = FightRecord(opponents=(), started_tick=blow.tick, last_blow_tick=blow.tick, own_level=own_level, own_band=own_band)
            opponents = list(record.opponents)
            index = next((i for i, o in enumerate(opponents) if o.opponent_id == opp_id), None)
            if index is None:
                opponents.append(FightOpponent(opponent_id=opp_id, level=opp_level, band=opp_band, dealt=dealt, taken=taken))
            else:
                o = opponents[index]
                opponents[index] = FightOpponent(opponent_id=o.opponent_id, level=o.level, band=o.band, dealt=o.dealt + dealt, taken=o.taken + taken)
            record = FightRecord(opponents=tuple(opponents), started_tick=record.started_tick, last_blow_tick=max(record.last_blow_tick, blow.tick),
                                 own_level=record.own_level, own_band=record.own_band)
        if record is not combat.fight_record:
            changes["combat"] = replace(combat, fight_record=record)


@dataclass(frozen=True, slots=True)
class SelfModelPatch(ComponentPatch):
    self_model_bundle_set: Optional[Any] = None  # SelfModelBundle

    def is_noop(self) -> bool:
        return self.self_model_bundle_set is None

    def merge(self, other: SelfModelPatch) -> SelfModelPatch:
        if not other or other.is_noop():
            return self
        return SelfModelPatch(
            entity_id=self.entity_id,
            self_model_bundle_set=other.self_model_bundle_set if other.self_model_bundle_set is not None else self.self_model_bundle_set,
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        if self.self_model_bundle_set is not None:
            changes["self_model"] = self.self_model_bundle_set


@dataclass(frozen=True, slots=True)
class CognitionPatch(ComponentPatch):
    # TCK-20260914-COGNITION-BUNDLE-SET-WHOLE-OBJECT-REPLACE-HAZARD: this merge() reproduces the
    # identical whole-object-replace pattern as EntityUpdate.merge()'s own cognition_bundle_set
    # field (src/core/updates.py) -- a second instance of the same shape. Not a live collision site
    # today: extract_patches() is only ever called on a single, already-fully-merged EntityUpdate
    # (src/engine/apply.py::_apply_entity_update_to_dict), so this merge() is never exercised
    # against two colliding CognitionPatch objects in the current call graph. Left as-is (see that
    # ticket's own investigation for why); noted here so a future reader debugging a
    # CognitionPatch-level issue isn't surprised to find the same shape twice.
    cognition_bundle_set: Optional[Any] = None  # CognitionModel

    def is_noop(self) -> bool:
        return self.cognition_bundle_set is None

    def merge(self, other: CognitionPatch) -> CognitionPatch:
        if not other or other.is_noop():
            return self
        return CognitionPatch(
            entity_id=self.entity_id,
            cognition_bundle_set=other.cognition_bundle_set if other.cognition_bundle_set is not None else self.cognition_bundle_set,
        )

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        if self.cognition_bundle_set is not None:
            changes["cognition"] = self.cognition_bundle_set


@dataclass(frozen=True, slots=True)
class NavigationExperiencePatch(ComponentPatch):
    """The subject's navigation experience update (the #996 rework): rebuilds ``cognition.memory.navigation`` through `apply_experience_update`. It layers on whatever cognition the same update already
    stages (it reads ``changes["cognition"]`` first), so a whole-object `CognitionPatch` of the memory phase and this patch compose in either order of arrival."""
    navigation_experience: Optional[Any] = None  # NavigationExperienceUpdate

    def is_noop(self) -> bool:
        """True when there is no update, or it holds no review, upsert or eviction."""
        return self.navigation_experience is None or self.navigation_experience.is_noop()

    def merge(self, other: NavigationExperiencePatch) -> NavigationExperiencePatch:
        """The two updates merged (reviews and upserts concatenated, evictions a sorted union)."""
        if not other or other.is_noop():
            return self
        merged = self.navigation_experience.merge(other.navigation_experience) if self.navigation_experience is not None else other.navigation_experience
        return NavigationExperiencePatch(entity_id=self.entity_id, navigation_experience=merged)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        """Stage the cognition with its navigation experiences updated, on top of any cognition the same update already staged."""
        update = self.navigation_experience
        if update is None or self.is_noop():
            return
        changes["cognition"] = with_navigation_experience(changes.get("cognition", entity.cognition), update)


def _experience_patches(entity_id: int, update: EntityUpdate) -> List[ComponentPatch]:
    """The navigation experience patch of ``update`` (one, or none when it carries no experience update or an empty one)."""
    patch = NavigationExperiencePatch(entity_id, navigation_experience=update.navigation_experience)
    return [] if patch.is_noop() else [patch]


def extract_patches(entity_id: int, update: EntityUpdate) -> List[ComponentPatch]:
    """
    Extracts all active component patches from a monolithic EntityUpdate.
    Preserves precise evaluation order for derived stats calculation.
    """
    patches: List[ComponentPatch] = []
    if update.kind_set is not None:
        patches.append(KindPatch(entity_id, kind_set=update.kind_set))
    if update.lifecycle is not None or update.active is not None:
        p = LifecyclePatch(entity_id, lifecycle=update.lifecycle, active=update.active)
        if not p.is_noop(): patches.append(p)
    if update.biological is not None:
        p = BiologicalPatch(entity_id, biological=update.biological)
        if not p.is_noop(): patches.append(p)
    if update.interaction is not None:
        p = InteractionPatch(entity_id, interaction=update.interaction)
        if not p.is_noop(): patches.append(p)
    if update.identity is not None or update.group_id_set is not None or update.intent_results or update.property_updates:
        p = IdentityPatch(entity_id, identity=update.identity, group_id_set=update.group_id_set, intent_results=list(update.intent_results), property_updates=dict(update.property_updates))
        if not p.is_noop(): patches.append(p)
    if update.navigation is not None or update.new_position is not None or update.moved_this_tick:
        p = NavigationPatch(entity_id, navigation=update.navigation, new_position=update.new_position, moved_this_tick=update.moved_this_tick)
        if not p.is_noop(): patches.append(p)
    if update.combat is not None or update.readiness_delta != 0.0:
        p = CombatPatch(entity_id, combat=update.combat, readiness_delta=update.readiness_delta)
        if not p.is_noop(): patches.append(p)
    if update.fight_blows or update.fight_record_clear:  # after CombatPatch: it reads the staged combat component
        patches.append(FightRecordPatch(entity_id, fight_blows=tuple(update.fight_blows), fight_record_clear=update.fight_record_clear))
    if update.stamina_update is not None:
        p = StaminaPatch(entity_id, stamina_update=update.stamina_update)
        if not p.is_noop(): patches.append(p)
    if update.inventory is not None or update.resource_transfers:
        p = InventoryPatch(entity_id, inventory=update.inventory, resource_transfers=list(update.resource_transfers))
        if not p.is_noop(): patches.append(p)
    if update.equipment is not None:
        p = EquipmentPatch(entity_id, equipment=update.equipment)
        if not p.is_noop(): patches.append(p)
    if update.strategic is not None:
        p = StrategicPatch(entity_id, strategic=update.strategic)
        if not p.is_noop(): patches.append(p)
    if update.quest is not None:
        p = QuestPatch(entity_id, quest=update.quest)
        if not p.is_noop(): patches.append(p)
    if update.social is not None:
        p = SocialPatch(entity_id, social=update.social)
        if not p.is_noop(): patches.append(p)
    if update.task is not None:
        p = TaskPatch(entity_id, task=update.task)
        if not p.is_noop(): patches.append(p)
    if update.attributes is not None:
        p = AttributePatch(entity_id, attributes=update.attributes)
        if not p.is_noop(): patches.append(p)
    if update.reward is not None:
        p = RewardPatch(entity_id, reward=update.reward)
        if not p.is_noop(): patches.append(p)
    if update.wound_update is not None:
        p = WoundPatch(entity_id, wound_update=update.wound_update)
        if not p.is_noop(): patches.append(p)
    if update.status_effect_update is not None:
        p = StatusEffectPatch(entity_id, status_effect_update=update.status_effect_update)
        if not p.is_noop(): patches.append(p)
    if update.self_model_bundle_set is not None:
        p = SelfModelPatch(entity_id, self_model_bundle_set=update.self_model_bundle_set)
        if not p.is_noop(): patches.append(p)
    if update.cognition_bundle_set is not None:
        p = CognitionPatch(entity_id, cognition_bundle_set=update.cognition_bundle_set)
        if not p.is_noop(): patches.append(p)
    patches.extend(_experience_patches(entity_id, update))  # last: after the cognition bundle, so it layers on whatever cognition is staged
    return patches
