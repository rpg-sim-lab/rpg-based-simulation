# Compliance IDs: DATA-092
# Compliance IDs: PROG-085, SUB-007
from __future__ import annotations

from dataclasses import fields, is_dataclass, replace
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    Set,
    Tuple,
)

from src.core.cognition import CognitionModel
from src.core.derived_stats import AttributeUse
from src.core.enums import EntityRole, Faction, PassiveDeathCause
from src.core.life_span import LifeStart
from src.core.movement_modes import MovementMode
from src.core.self_model import SelfModelBundle
from src.core.state import (
    AptitudeComponent,
    AttributeComponent,
    BiologicalComponent,
    CombatComponent,
    EntityState,
    EquipmentComponent,
    EquipSlot,
    IdentityComponent,
    InteractionComponent,
    InventoryComponent,
    ItemStack,
    LifecycleComponent,
    LifeStage,
    NavigationComponent,
    PersonalityComponent,
    ScarState,
    SocialBond,
    SocialComponent,
    StaminaComponent,
    TaskComponent,
    WoundState,
)
from src.core.strategic import (
    BlockerState,
    CognitionProfile,
    CommittedIntention,
    ConcernState,
    ContractState,
    DirectiveState,
    LeadState,
    ProjectState,
    SourceTrustEntry,
    StrategicComponent,
    TurningPointState,
)
from src.core.updates import EntityUpdate, SocialBondUpdate, SocialUpdate
from src.systems.lifecycle_systems.genetics import GeneticProfile, GeneticsSystem
from src.systems.social_systems.reputation import ReputationService


def _component(cls: type, **kwargs):
    """
    Build a dataclass component using only fields supported by the current model.
    """
    if not is_dataclass(cls):
        raise TypeError(f"{cls!r} is not a dataclass component")

    valid_fields = {f.name for f in fields(cls) if f.init}
    filtered = {k: v for k, v in kwargs.items() if k in valid_fields}
    return cls(**filtered)


def _copy_dict(value: Optional[Mapping]) -> dict:
    return dict(value) if value is not None else {}


def _copy_list(value: Optional[Iterable]) -> list:
    return list(value) if value is not None else []


def _copy_set(value: Optional[Iterable]) -> set:
    return set(value) if value is not None else set()


# Mixes the world seed into the genetics combination seed; a prime far above any id or tick product, so two world seeds do not alias.
_WORLD_SEED_COMBO_STRIDE = 2_147_483_647


def _combined_genetics(
    parent_ids: tuple, profiles: tuple, birth_tick: int, world_seed: Optional[int],
) -> GeneticProfile:
    """The child's profile: both parents' (a missing one falls back to an id-derived profile), combined with a seed from the ids and the birth tick, plus the world seed when one is given."""
    a_profile = profiles[0] or GeneticsSystem.generate_profile_from_seed(parent_ids[0] or 0)
    b_profile = profiles[1] or GeneticsSystem.generate_profile_from_seed(parent_ids[1] or 0)
    combo_seed = (parent_ids[0] or 0) * 1_000_003 + (parent_ids[1] or 0) * 97 + birth_tick
    if world_seed is not None:
        combo_seed += world_seed * _WORLD_SEED_COMBO_STRIDE
    return GeneticsSystem.combine_profiles(a_profile, b_profile, seed=combo_seed)


def _with_float_attack_and_defence(combat: CombatComponent) -> CombatComponent:
    """``combat`` with attack, defence and their base terms as floats."""
    from src.core.derived_stats import without_float_noise
    return replace(
        combat, atk=without_float_noise(combat.atk), def_stat=without_float_noise(combat.def_stat),
        base_atk=without_float_noise(combat.base_atk), base_def=without_float_noise(combat.base_def),
    )


def _with_residual_base_terms(combat: CombatComponent, attributes: AttributeComponent, uses: Sequence[AttributeUse]) -> CombatComponent:
    """``combat`` with the base terms that, with ``attributes`` and the rows of what a point gives, give its combat values back.

    Profile-driven spawn is the sole writer of the combat-stat base terms. A stat profile declares FINAL spawned values (not base terms), so when the
    spawn path opted in via .spawn_combat_stats_are_final(uses) the residual against the entity's own attributes is recorded. Without the opt-in (tests,
    scenarios, generators) the combat values are base terms and the CombatComponent's generic baseline stays."""
    from src.core.derived_stats import residual_base_terms
    b_hp, b_atk, b_def, b_eva = residual_base_terms(combat, attributes, uses)
    return replace(combat, base_hp=b_hp, base_atk=b_atk, base_def=b_def, base_evasion=b_eva, base_range=combat.range)


class V2EntityBuilder:
    """
    Fresh V2 entity builder.

    Rules:
    - component methods construct component state from explicit fields
    - replace_* methods inject exact existing components
    - no legacy aliases
    - no hidden conversion of ItemStack into plain strings
    """

    def __init__(self, entity_id: int) -> None:
        self._entity_id = entity_id
        self._kind = "hero"

        self._location = (0.0, 0.0)

        self._identity = IdentityComponent()
        self._inventory = InventoryComponent()
        self._combat = CombatComponent()
        self._final_stat_uses: Optional[Sequence[AttributeUse]] = None
        self._largest_stamina_rule: Optional[Callable[[int], float]] = None
        self._readiness_gain_rule: Optional[Callable[[AttributeComponent], float]] = None
        self._graze_rule: Optional[Callable[..., Tuple[float, float]]] = None
        self._navigation = NavigationComponent()
        self._strategic = StrategicComponent()
        self._social = SocialComponent()
        self._biological = BiologicalComponent()
        self._lifecycle = LifecycleComponent()
        self._attributes = AttributeComponent()
        self._aptitude = AptitudeComponent()
        self._equipment = EquipmentComponent()
        self._interaction = InteractionComponent()
        self._task = TaskComponent()
        self._stamina = StaminaComponent()
        self._self_model = SelfModelBundle()
        self._cognition = CognitionModel()

    def kind(self, value: str) -> V2EntityBuilder:
        self._kind = value
        return self
 
    def location(self, x: float, y: float) -> V2EntityBuilder:
        self._location = (float(x), float(y))
 
        self._navigation = _component(
            NavigationComponent,
            **{
                **self._navigation_to_dict(),
                "position": self._location,
            },
        )
        return self

    def replace_cognition(self, component: CognitionModel) -> V2EntityBuilder:
        self._cognition = component
        return self

    def spawn_combat_stats_are_final(self, uses: Sequence[AttributeUse],
                                     largest_stamina: Optional[Callable[[int], float]] = None,
                                     readiness_gain: Optional[Callable[[AttributeComponent], float]] = None,
                                     graze_rule: Optional[Callable[..., Tuple[float, float]]] = None) -> V2EntityBuilder:
        """Mark the combat stats as FINAL spawned values from a stat profile (see build()); ``uses`` are the rows of what an attribute point gives.
        ``largest_stamina`` is the rule for the body's largest stamina from its endurance: with it, the body starts full at that maximum.
        ``readiness_gain`` is the rule for the readiness a body gains a tick from its attributes: with it, the body is as quick from its first tick as after any later derivation.
        ``graze_rule`` is the rule for the chance to be only grazed, called with attributes, equipment, learned skills and traits, answering (first chance, chance): with it, they are
        the stored ``base_evasion`` and ``evasion``, so no attribute term is taken out of the base as a residual."""
        self._final_stat_uses = uses
        self._largest_stamina_rule = largest_stamina
        self._readiness_gain_rule = readiness_gain
        self._graze_rule = graze_rule
        return self

    def build(self) -> EntityState:
        # Done here, not in .combat(), so it is independent of call order.
        # Attack and defence are floats whatever the caller handed, so a body spawned with 10 and one derived to 10.0 hash alike.
        self._combat = _with_float_attack_and_defence(self._combat)
        if self._final_stat_uses is not None:
            self._combat = _with_residual_base_terms(self._combat, self._attributes, self._final_stat_uses)
        if self._largest_stamina_rule is not None:
            largest = self._largest_stamina_rule(self._attributes.endurance)
            self._stamina = replace(self._stamina, current=largest, max_stamina=largest)
        if self._readiness_gain_rule is not None:
            self._combat = replace(self._combat, readiness_speed=self._readiness_gain_rule(self._attributes))
        if self._graze_rule is not None:
            first, chance = self._graze_rule(self._attributes, self._equipment, self._identity.learned_skills, self._identity.traits)
            self._combat = replace(self._combat, evasion=chance, base_evasion=first)
        navigation = _component(
            NavigationComponent,
            **{
                **self._navigation_to_dict(),
                "position": self._location,
            },
        )

        return EntityState(
            id=self._entity_id,
            kind=self._kind,
            interaction=self._interaction,
            identity=self._identity,
            attributes=self._attributes,
            inventory=self._inventory,
            strategic=self._strategic,
            social=self._social,
            biological=self._biological,
            lifecycle=self._lifecycle,
            aptitude=self._aptitude,
            combat=self._combat,
            equipment=self._equipment,
            navigation=navigation,
            task=self._task,
            stamina=self._stamina,
            self_model=self._self_model,
            cognition=self._cognition,
        )


    def identity(
        self,
        *,
        role: int | EntityRole | None = None,
        faction: int | Faction | None = None,
        known_recipes: Optional[Set[str]] = None,
        craft_target: Optional[str] = None,
        evolution_level: Optional[int] = None,
        evolution_points: Optional[int] = None,
        veterancy_points: Optional[int] = None,
        veterancy_rank: Optional[int] = None,
        unspent_ap: Optional[int] = None,
        class_id: Optional[str] = None,
        learned_skills: Optional[Set[str]] = None,
        traits: Optional[Set[str]] = None,
        active_breakthroughs: Optional[Set[str]] = None,
        cooldowns: Optional[Dict[str, int]] = None,
        personality: Optional[PersonalityComponent] = None,
        life_stage: Optional[LifeStage] = None,
        group_id: Optional[int] = None,
        properties: Optional[Dict[str, Any]] = None,
        occupation: Optional[str] = None,
    ) -> V2EntityBuilder:
        current = self._identity_to_dict()

        updates = {
            "role": role,
            "faction": faction,
            "known_recipes": _copy_set(known_recipes) if known_recipes is not None else None,
            "craft_target": craft_target,
            "evolution_level": evolution_level,
            "evolution_points": evolution_points,
            "veterancy_points": veterancy_points,
            "veterancy_rank": veterancy_rank,
            "unspent_ap": unspent_ap,
            "class_id": class_id,
            "learned_skills": _copy_set(learned_skills) if learned_skills is not None else None,
            "traits": _copy_set(traits) if traits is not None else None,
            "active_breakthroughs": _copy_set(active_breakthroughs) if active_breakthroughs is not None else None,
            "cooldowns": _copy_dict(cooldowns) if cooldowns is not None else None,
            "personality": personality,
            "life_stage": life_stage,
            "group_id": group_id,
            "properties": _copy_dict(properties) if properties is not None else None,
            "occupation": occupation,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._identity = _component(IdentityComponent, **current)
        return self

    def inventory(
        self,
        *,
        items: Optional[List[ItemStack]] = None,
        gold: Optional[int] = None,
        max_slots: Optional[int] = None,
        max_weight: Optional[float] = None,
    ) -> V2EntityBuilder:
        current = self._inventory_to_dict()

        if items is not None:
            current["items"] = list(items)
        if gold is not None:
            current["gold"] = int(gold)
        if max_slots is not None:
            current["max_slots"] = int(max_slots)
        if max_weight is not None:
            current["max_weight"] = float(max_weight)

        self._inventory = _component(InventoryComponent, **current)
        return self

    def combat(
        self,
        *,
        hp: Optional[int] = None,
        max_hp: Optional[int] = None,
        atk: Optional[float] = None,
        def_stat: Optional[float] = None,
        speed: Optional[int] = None,
        attack_range: Optional[int] = None,
        evasion: Optional[float] = None,
        move_cost: Optional[float] = None,
        tactical_role: Optional[str] = None,
        action_style: Optional[int] = None,
        alive: Optional[bool] = None,
        readiness: Optional[float] = None,
        readiness_speed: Optional[float] = None,
        wounds: Optional[List[WoundState]] = None,
        scars: Optional[List[ScarState]] = None,
    ) -> V2EntityBuilder:
        current = self._combat_to_dict()

        updates = {
            "hp": hp,
            "max_hp": max_hp,
            "atk": atk,
            "def_stat": def_stat,
            "speed": speed,
            "range": attack_range,
            "evasion": evasion,
            "move_cost": move_cost,
            "tactical_role": tactical_role,
            "action_style": action_style,
            "alive": alive,
            "readiness": readiness,
            "readiness_speed": readiness_speed,
            "wounds": list(wounds) if wounds is not None else None,
            "scars": list(scars) if scars is not None else None,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._combat = _component(CombatComponent, **current)
        return self

    def attributes(
        self,
        *,
        strength: Optional[int] = None,
        agility: Optional[int] = None,
        vitality: Optional[int] = None,
        endurance: Optional[int] = None,
        intelligence: Optional[int] = None,
        spirit: Optional[int] = None,
        wisdom: Optional[int] = None,
        perception: Optional[int] = None,
        charisma: Optional[int] = None,
    ) -> V2EntityBuilder:
        current = self._attributes_to_dict()

        updates = {
            "strength": strength,
            "agility": agility,
            "vitality": vitality,
            "endurance": endurance,
            "intelligence": intelligence,
            "spirit": spirit,
            "wisdom": wisdom,
            "perception": perception,
            "charisma": charisma,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = int(value)

        self._attributes = _component(AttributeComponent, **current)
        return self

    def aptitude(
        self,
        *,
        learning_rate: Optional[float] = None,
        stamina_efficiency: Optional[float] = None,
        str_apt: Optional[float] = None,
        agi_apt: Optional[float] = None,
        vit_apt: Optional[float] = None,
        end_apt: Optional[float] = None,
        int_apt: Optional[float] = None,
        spi_apt: Optional[float] = None,
        wis_apt: Optional[float] = None,
        per_apt: Optional[float] = None,
        cha_apt: Optional[float] = None,
    ) -> V2EntityBuilder:
        current = self._aptitude_to_dict()

        updates = {
            "learning_rate": learning_rate,
            "stamina_efficiency": stamina_efficiency,
            "str_apt": str_apt,
            "agi_apt": agi_apt,
            "vit_apt": vit_apt,
            "end_apt": end_apt,
            "int_apt": int_apt,
            "spi_apt": spi_apt,
            "wis_apt": wis_apt,
            "per_apt": per_apt,
            "cha_apt": cha_apt,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = float(value)

        self._aptitude = _component(AptitudeComponent, **current)
        return self

    def navigation(
        self,
        *,
        position: Optional[tuple[float, float]] = None,
        target: Optional[tuple[float, float]] = None,
        path: Optional[List[tuple[float, float]]] = None,
        moved_recently: Optional[bool] = None,
        movement_mode: Optional[MovementMode] = None,
        last_failure_reason: Optional[str] = None,
        wait_count: Optional[int] = None,
        oscillation_count: Optional[int] = None,
        last_position: Optional[tuple[float, float]] = None,
        home_position: Optional[tuple[float, float]] = None,
        leash_radius: Optional[float] = None,
        chase_ticks: Optional[int] = None,
        max_chase_ticks: Optional[int] = None,
        returning_home: Optional[bool] = None,
        region_id: Optional[str] = None,
    ) -> V2EntityBuilder:
        current = self._navigation_to_dict()

        updates = {
            "position": position,
            "target": target,
            "path": list(path) if path is not None else None,
            "moved_recently": moved_recently,
            "movement_mode": movement_mode,
            "last_failure_reason": last_failure_reason,
            "wait_count": wait_count,
            "oscillation_count": oscillation_count,
            "last_position": last_position,
            "home_position": home_position,
            "leash_radius": leash_radius,
            "chase_ticks": chase_ticks,
            "max_chase_ticks": max_chase_ticks,
            "returning_home": returning_home,
            "region_id": region_id,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._navigation = _component(NavigationComponent, **current)

        if position is not None:
            self._location = (float(position[0]), float(position[1]))

        return self

    def cognition(
        self,
        *,
        max_active_projects: Optional[int] = None,
        max_leads: Optional[int] = None,
        max_concerns: Optional[int] = None,
        interruption_resistance: Optional[float] = None,
        detour_breadth: Optional[int] = None,
    ) -> V2EntityBuilder:
        current = self._cognition_to_dict(self._strategic.profile)

        updates = {
            "max_active_projects": max_active_projects,
            "max_leads": max_leads,
            "max_concerns": max_concerns,
            "interruption_resistance": interruption_resistance,
            "detour_breadth": detour_breadth,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        profile = _component(CognitionProfile, **current)

        self._strategic = _component(
            StrategicComponent,
            **{
                **self._strategic_to_dict(),
                "profile": profile,
            },
        )
        return self

    def strategic(
        self,
        *,
        home_region_id: Optional[str] = None,
        blockers: Optional[Dict[str, BlockerState]] = None,
        leads: Optional[Dict[str, LeadState]] = None,
        directives: Optional[Dict[str, DirectiveState]] = None,
        projects: Optional[Dict[str, ProjectState]] = None,
        concerns: Optional[Dict[str, ConcernState]] = None,
        source_trust: Optional[Dict[int, SourceTrustEntry]] = None,
        contracts: Optional[Dict[str, ContractState]] = None,
        turning_points: Optional[List[TurningPointState]] = None,
        current_project_id: Optional[str] = None,
        current_objective_id: Optional[str] = None,
        primary_overload_source: Optional[str] = None,
        last_overload_tick: Optional[int] = None,
        boredom: Optional[Dict[str, float]] = None,
        committed_intentions: Optional[Tuple[CommittedIntention, ...]] = None,
    ) -> V2EntityBuilder:
        current = self._strategic_to_dict()

        updates = {
            "home_region_id": home_region_id,
            "blockers": _copy_dict(blockers) if blockers is not None else None,
            "leads": _copy_dict(leads) if leads is not None else None,
            "directives": _copy_dict(directives) if directives is not None else None,
            "projects": _copy_dict(projects) if projects is not None else None,
            "concerns": _copy_dict(concerns) if concerns is not None else None,
            "source_trust": _copy_dict(source_trust) if source_trust is not None else None,
            "contracts": _copy_dict(contracts) if contracts is not None else None,
            "turning_points": _copy_list(turning_points) if turning_points is not None else None,
            "current_project_id": current_project_id,
            "current_objective_id": current_objective_id,
            "primary_overload_source": primary_overload_source,
            "last_overload_tick": last_overload_tick,
            "boredom": _copy_dict(boredom) if boredom is not None else None,
            "committed_intentions": tuple(committed_intentions) if committed_intentions is not None else None,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._strategic = _component(StrategicComponent, **current)
        return self

    def social(
        self,
        *,
        trust_history: Optional[Dict[int, float]] = None,
        familiarity_history: Optional[Dict[int, float]] = None,
        grudge_history: Optional[Dict[int, float]] = None,
        bonds: Optional[Dict[int, SocialBond]] = None,
        nemesis_ids: Optional[Set[int]] = None,
        betrayal_count: Optional[int] = None,
        public_reputation: Optional[float] = None,
        heroism_score: Optional[float] = None,
        notoriety_score: Optional[float] = None,
        last_offer_tick: Optional[int] = None,
        rejection_count: Optional[Dict[int, int]] = None,
        combat_loss_counts: Optional[Dict[int, int]] = None,
    ) -> V2EntityBuilder:
        current = self._social_to_dict()

        updates = {
            "trust_history": _copy_dict(trust_history) if trust_history is not None else None,
            "familiarity_history": _copy_dict(familiarity_history) if familiarity_history is not None else None,
            "grudge_history": _copy_dict(grudge_history) if grudge_history is not None else None,
            "bonds": _copy_dict(bonds) if bonds is not None else None,
            "nemesis_ids": _copy_set(nemesis_ids) if nemesis_ids is not None else None,
            "betrayal_count": betrayal_count,
            "public_reputation": public_reputation,
            "heroism_score": heroism_score,
            "notoriety_score": notoriety_score,
            "last_offer_tick": last_offer_tick,
            "rejection_count": _copy_dict(rejection_count) if rejection_count is not None else None,
            "combat_loss_counts": _copy_dict(combat_loss_counts) if combat_loss_counts is not None else None,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._social = _component(SocialComponent, **current)
        return self

    def biological(
        self,
        *,
        sleep_debt: Optional[float] = None,
        hunger: Optional[float] = None,
        rest_pressure: Optional[float] = None,
        last_meal_tick: Optional[int] = None,
        last_sleep_tick: Optional[int] = None,
        well_rested_until: Optional[int] = None,
    ) -> V2EntityBuilder:
        current = self._biological_to_dict()

        updates = {
            "sleep_debt": sleep_debt,
            "hunger": hunger,
            "rest_pressure": rest_pressure,
            "last_meal_tick": last_meal_tick,
            "last_sleep_tick": last_sleep_tick,
            "well_rested_until": well_rested_until,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._biological = _component(BiologicalComponent, **current)
        return self

    def lifecycle(
        self,
        *,
        active: Optional[bool] = None,
        age_ticks: Optional[int] = None,
        max_age_ticks: Optional[int] = None,
        is_permadeath: Optional[bool] = None,
        death_tick: Optional[int] = None,
        death_reason: Optional[str] = None,
        passive_death_cause: Optional[PassiveDeathCause] = None,
        passive_death_cause_tick: Optional[int] = None,
        heir_entity_id: Optional[int] = None,
        heirlooms: Optional[List[str]] = None,
        parent_a_entity_id: Optional[int] = None,
        parent_b_entity_id: Optional[int] = None,
        dependent_entity_ids: Optional[List[int]] = None,
        birth_tick: Optional[int] = None,
        birth_city_id: Optional[int] = None,
        reproduction_cooldowns: Optional[Dict[int, int]] = None,
        genetic_profile: Optional[GeneticProfile] = None,
    ) -> V2EntityBuilder:
        current = self._lifecycle_to_dict()

        updates = {
            "active": active,
            "age_ticks": age_ticks,
            "max_age_ticks": max_age_ticks,
            "is_permadeath": is_permadeath,
            "death_tick": death_tick,
            "death_reason": death_reason,
            "passive_death_cause": passive_death_cause,
            "passive_death_cause_tick": passive_death_cause_tick,
            "heir_entity_id": heir_entity_id,
            "heirlooms": _copy_list(heirlooms) if heirlooms is not None else None,
            "parent_a_entity_id": parent_a_entity_id,
            "parent_b_entity_id": parent_b_entity_id,
            "dependent_entity_ids": _copy_list(dependent_entity_ids) if dependent_entity_ids is not None else None,
            "birth_tick": birth_tick,
            "birth_city_id": birth_city_id,
            "reproduction_cooldowns": _copy_dict(reproduction_cooldowns) if reproduction_cooldowns is not None else None,
            "genetic_profile": genetic_profile,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._lifecycle = _component(LifecycleComponent, **current)
        return self

    def life(self, start: LifeStart) -> V2EntityBuilder:
        """Stamp what a new body starts life with (src/core/life_span.py)."""
        self.identity(life_stage=start.life_stage)
        self._lifecycle = replace(self._lifecycle, age_ticks=start.age_ticks, max_age_ticks=start.max_age_ticks)
        return self

    def birth_record(
        self,
        *,
        parent_a_entity_id: Optional[int] = None,
        parent_b_entity_id: Optional[int] = None,
        birth_tick: int = 0,
        birth_city_id: Optional[int] = None,
        seed_familiarity: float = 0.8,
        seed_sentiment: float = 0.8,
        parent_a_genetic_profile: Optional[GeneticProfile] = None,
        parent_b_genetic_profile: Optional[GeneticProfile] = None,
        parent_a_public_reputation: Optional[float] = None,
        parent_b_public_reputation: Optional[float] = None,
        world_seed: Optional[int] = None,
    ) -> V2EntityBuilder:
        """
        Populate the new entity's parentage/birth fields and seed its own
        SocialBonds toward its parents. Parentless (natural-creature/magical)
        spawns pass no parent ids.

        When at least one parent genetic profile is supplied, the child's
        GeneticProfile is combined from both parents (missing parent profiles
        fall back to a deterministic seed-derived profile, since no live spawn
        path yet populates a parent's own genetic_profile). The parents' occupations
        do not shape the combination.

        When both parent public_reputation values are supplied, the child's
        SocialComponent.public_reputation is seeded from their average (idea 53's
        "starting echo") -- unlike genetics, this gate is AND, not OR: every
        entity's public_reputation always holds a real value, so there is no
        missing-value case to backfill via a fallback-generation function; supplying
        only one parent value is treated as "not enough to seed," falling back to
        the class default.
        """
        self.lifecycle(
            parent_a_entity_id=parent_a_entity_id,
            parent_b_entity_id=parent_b_entity_id,
            birth_tick=birth_tick,
            birth_city_id=birth_city_id,
        )
        if parent_a_genetic_profile is not None or parent_b_genetic_profile is not None:
            self.lifecycle(genetic_profile=_combined_genetics(
                (parent_a_entity_id, parent_b_entity_id), (parent_a_genetic_profile, parent_b_genetic_profile),
                birth_tick, world_seed,
            ))
        if parent_a_public_reputation is not None and parent_b_public_reputation is not None:
            combined_reputation = ReputationService.combine_public_reputation(
                parent_a_public_reputation, parent_b_public_reputation
            )
            self.social(public_reputation=combined_reputation)
        bonds: Dict[int, SocialBond] = {}
        for parent_id in (parent_a_entity_id, parent_b_entity_id):
            if parent_id is not None:
                bonds[parent_id] = SocialBond(
                    target_id=parent_id,
                    familiarity=seed_familiarity,
                    sentiment=seed_sentiment,
                    last_interaction_tick=birth_tick,
                )
        if bonds:
            self.social(bonds=bonds)
        return self

    def interaction(
        self,
        *,
        target_node_id: Optional[int] = None,
        progress: Optional[int] = None,
        start_tick: Optional[int] = None,
    ) -> V2EntityBuilder:
        current = self._interaction_to_dict()

        updates = {
            "target_node_id": target_node_id,
            "progress": progress,
            "start_tick": start_tick,
        }

        for key, value in updates.items():
            if value is not None:
                current[key] = value

        self._interaction = _component(InteractionComponent, **current)
        return self

    def task(
        self,
        *,
        work_kind: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> V2EntityBuilder:
        current = self._task_to_dict()

        if work_kind is not None:
            current["work_kind"] = work_kind
        if payload is not None:
            current["payload"] = dict(payload)

        self._task = _component(TaskComponent, **current)
        return self

    def stamina(
        self,
        *,
        current: Optional[float] = None,
        max_stamina: Optional[float] = None,
        regen_rate: Optional[float] = None,
        rest_regen_rate: Optional[float] = None,
    ) -> V2EntityBuilder:
        current_values = self._stamina_to_dict()

        updates = {
            "current": current,
            "max_stamina": max_stamina,
            "regen_rate": regen_rate,
            "rest_regen_rate": rest_regen_rate,
        }

        for key, value in updates.items():
            if value is not None:
                current_values[key] = value

        self._stamina = _component(StaminaComponent, **current_values)
        return self

    def equipment(
        self,
        *,
        slots: Optional[Dict[EquipSlot, str | None]] = None,
        durability: Optional[Dict[EquipSlot, float]] = None,
    ) -> V2EntityBuilder:
        current = self._equipment_to_dict()

        if slots is not None:
            current["slots"] = dict(slots)
        if durability is not None:
            current["durability"] = dict(durability)

        self._equipment = _component(EquipmentComponent, **current)
        return self

    def properties(self, values: Dict[str, Any]) -> V2EntityBuilder:
        current = self._identity_to_dict()
        current["properties"] = dict(values)
        self._identity = _component(IdentityComponent, **current)
        return self

    def replace_identity(self, component: IdentityComponent) -> V2EntityBuilder:
        self._identity = component
        return self

    def replace_inventory(self, component: InventoryComponent) -> V2EntityBuilder:
        self._inventory = component
        return self

    def replace_combat(self, component: CombatComponent) -> V2EntityBuilder:
        self._combat = component
        return self

    def replace_navigation(self, component: NavigationComponent) -> V2EntityBuilder:
        self._navigation = component

        if hasattr(component, "position"):
            self._location = component.position

        return self

    def replace_strategic(self, component: StrategicComponent) -> V2EntityBuilder:
        self._strategic = component
        return self

    def replace_social(self, component: SocialComponent) -> V2EntityBuilder:
        self._social = component
        return self

    def replace_biological(self, component: BiologicalComponent) -> V2EntityBuilder:
        self._biological = component
        return self

    def replace_lifecycle(self, component: LifecycleComponent) -> V2EntityBuilder:
        self._lifecycle = component
        return self

    def replace_attributes(self, component: AttributeComponent) -> V2EntityBuilder:
        self._attributes = component
        return self

    def replace_aptitude(self, component: AptitudeComponent) -> V2EntityBuilder:
        self._aptitude = component
        return self

    def replace_equipment(self, component: EquipmentComponent) -> V2EntityBuilder:
        self._equipment = component
        return self

    def replace_interaction(self, component: InteractionComponent) -> V2EntityBuilder:
        self._interaction = component
        return self

    def replace_task(self, component: TaskComponent) -> V2EntityBuilder:
        self._task = component
        return self

    def replace_stamina(self, component: StaminaComponent) -> V2EntityBuilder:
        self._stamina = component
        return self

    def replace_self_model(self, component: SelfModelBundle) -> V2EntityBuilder:
        self._self_model = component
        return self

    def _identity_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._identity)

    def _inventory_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._inventory)

    def _combat_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._combat)

    def _navigation_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._navigation)

    def _strategic_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._strategic)

    def _cognition_to_dict(self, profile: CognitionProfile) -> Dict[str, Any]:
        return self._to_dict(profile)

    def _social_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._social)

    def _biological_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._biological)

    def _lifecycle_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._lifecycle)

    def _attributes_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._attributes)

    def _aptitude_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._aptitude)

    def _equipment_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._equipment)

    def _interaction_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._interaction)

    def _task_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._task)

    def _stamina_to_dict(self) -> Dict[str, Any]:
        return self._to_dict(self._stamina)

    @staticmethod
    def _to_dict(component: Any) -> Dict[str, Any]:
        if not is_dataclass(component):
            raise TypeError(f"{component!r} is not a dataclass instance")

        return {
            f.name: getattr(component, f.name)
            for f in fields(component)
            if f.init
        }


def build_parent_bond_updates_for_birth(
    parent_ids: List[int],
    child_entity_id: int,
    birth_tick: int,
    familiarity: float = 0.8,
    sentiment: float = 0.8,
) -> List[EntityUpdate]:
    """
    Build the parents' reciprocal EntityUpdates for a birth. A brand-new
    parent-child pair starts from SocialBond defaults (familiarity=0.0,
    sentiment=0.0), so these deltas land the parent's bond at exactly
    `familiarity`/`sentiment`, matching the child's own seeded values.

    Does not decide when reproduction happens or set any cooldown — a caller
    (a reproduction-trigger ticket) must apply the returned updates through
    the normal authoritative apply path.
    """
    return [
        EntityUpdate(
            entity_id=parent_id,
            social=SocialUpdate(bond_updates=[
                SocialBondUpdate(
                    target_id=child_entity_id,
                    familiarity_delta=familiarity,
                    sentiment_delta=sentiment,
                    last_interaction_tick_set=birth_tick,
                )
            ]),
        )
        for parent_id in parent_ids
    ]
