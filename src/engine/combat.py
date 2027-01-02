# Compliance IDs: 1-01, 1-02, AUTH-002, AUTH-034, COMBAT-001, COMBAT-004, COMBAT-005, COMBAT-006, COMBAT-007, COMBAT-010, COMBAT-013, COMBAT-020, COMBAT-022, COMBAT-027, COMBAT-028, COMBAT-029, COMBAT-032, COMBAT-035, COMBAT-037, COMBAT-038, COMBAT-039, COMBAT-040, COMBAT-041, COMBAT-042, COMBAT-049, COMBAT-050, COMBAT-051, COMBAT-052, COMBAT-053, COMBAT-054, COMBAT-055, COMBAT-061, COMBAT-064, COMBAT-065, COMBAT-072, COMBAT-073, COMBAT-074, COMBAT-086, COMBAT-092, COMBAT-093, COMBAT-095, COMBAT-096, COMBAT-097, COMBAT-098, COMBAT-099, COMBAT-103, COMBAT-104, COMBAT-105, COMBAT-106, COMBAT-107, COMBAT-109, COMBAT-110, COMBAT-111, COMBAT-112, COMBAT-113, COMBAT-114, COMBAT-115, COMBAT-117, COMBAT-118, COMBAT-119, COMBAT-120, COMBAT-121, COMBAT-122, COMBAT-123, COMBAT-124, COMBAT-125, COMBAT-129, COMBAT-130, COMBAT-131, COMBAT-132, COMBAT-133, COMBAT-134, COMBAT-136, COMBAT-137, COMBAT-138, COMBAT-139, COMBAT-140, COMBAT-141, COMBAT-142, COMBAT-143, COMBAT-144, COMBAT-145, COMBAT-146, COMBAT-147, COMBAT-148, COMBAT-149, COMBAT-150, COMBAT-151, COMBAT-152, COMBAT-153, COMBAT-154, COMBAT-155, COMBAT-156, COMBAT-157, COMBAT-158, COMBAT-159, COMBAT-162, COMBAT-163, COMBAT-165, COMBAT-166, COMBAT-167, COMBAT-168, COMBAT-169, COMBAT-170, COMBAT-200, DATA-032, DATA-113, DATA-142, INFRA-193, INFRA-194, INFRA-195, INFRA-199, INFRA-200, INFRA-201, INFRA-202, PROG-004, PROG-009, PROG-022, PROG-032, RES-018, SOC-028, SOC-041, SOC-042, SOC-043, SOC-061, STRAT-120, STRAT-145, STRAT-146, WORLD-045, WORLD-077, WORLD-078, WORLD-080, WORLD-081
# Compliance IDs: COMB-118, COMB-119, COMB-120, COMB-122, COMB-200, COMB-278, COMB-279, COMB-280, COMB-281, PROG-064
# Compliance IDs: COMB-118, COMB-119, COMB-120, COMB-122
from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

from src.cognition.common_knowledge import recognised_species
from src.content.blow_settings import blow_settings, normal_attack_of, normal_attack_row
from src.content.skills import skill_row
from src.content.wound_kinds import kind_for
from src.core.creature_cards import cards_of
from src.core.skills import SkillCategory
from src.core.updates import (
    CombatIntent,
    CombatUpdate,
    EquipmentUpdate,
    FightBlow,
    ResourceTransferIntent,
    SocialBondUpdate,
    SocialUpdate,
)
from src.engine.blow_numbers import defence_against, ordinary_blow
from src.engine.body_verdicts import is_engaged
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.graze import AREA_BLOW, PLAIN_BLOW, SKILL_BLOW, SPLASH_BLOW, grazes
from src.engine.observed_acts import attacked_me_recently
from src.engine.side_defence import on_own_side

logger = logging.getLogger(__name__)
from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.enums import EntityRole
from src.core.lodging_rules import is_lodged
from src.core.state import EquipSlot
from src.engine.sleep_debt import is_weakened
from src.engine.starvation import attack_scale
from src.progression.combat_xp import kill_xp, power_band

if TYPE_CHECKING:
    from src.core.enums import ReasonCode
    from src.core.state import AuthoritativeState, EntityState

def _biological_attack_modifiers(bio: Any) -> Dict[str, float]:
    """Attack multipliers from the attacker's body, in application order: exhaustion (sleep debt above 80, x0.8) and, compounding with it,
    weakness from hunger (owner decision 36, x0.8 from hunger 85). Only the factors that apply are returned."""
    out: Dict[str, float] = {}
    if is_weakened(bio.sleep_debt):
        out["EXHAUSTION"] = 0.8
    weak = attack_scale(bio.hunger)
    if weak < 1.0:
        out["STARVATION_WEAKENED"] = weak
    return out


def _fight_blows(attacker: Any, defender: Any, landed: Tuple[int, bool], tick: int, strike: Optional[_Strike] = None) -> Tuple[Any, ...]:
    """The landed blow for the defender's CombatUpdate.fight_blows (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES):
    one FightBlow with both bodies' level, power band and species at the blow, or none when no damage landed. ``landed`` is (damage done, grazed)."""
    damage, grazed = landed
    if damage <= 0:
        return ()
    return (FightBlow(attacker_id=attacker.id, defender_id=defender.id, damage=int(damage), tick=tick,
                      attacker_level=attacker.identity.evolution_level, attacker_band=power_band(attacker),
                      defender_level=defender.identity.evolution_level, defender_band=power_band(defender),
                      attacker_species=recognised_species(attacker), defender_species=recognised_species(defender), grazed=grazed,
                      skill_id=None if strike is None else strike.skill_id, normal_attack_id=None if strike is None else strike.normal_attack_id),)


def _stands_with(attacker: Any, ally: Any, defender: Any, tick: int) -> bool:
    """True when ``ally`` can back the blow at ``defender``: alive, not the body being struck, of the striker's party or side, and not one the striker fights now.

    A fight is the striker's own target or a recent hit either way. A friend that only steps up is coming to help."""
    same_party = attacker.identity.group_id is not None and attacker.identity.group_id == ally.identity.group_id
    if not ally.combat.alive or ally.id == defender.id or not (same_party or on_own_side(attacker, ally)) or is_engaged(attacker, ally):
        return False
    hold = engagement_hold_ticks()
    return not (attacked_me_recently(ally, attacker, tick, hold) or attacked_me_recently(attacker, ally, tick, hold))


def _kill_transfer(killer: Any, victim: Any) -> Any:
    """The killer's KILL_REWARD XP transfer: kill_xp_bonus x factor(victim, killer), read from properties only (src/progression/combat_xp.py), with its terms.
    The transfer is emitted even at 0 XP (kill_xp_bonus 0, the data-only revert): the KILL_REWARD event stays, it carries no XP."""
    grant = kill_xp(killer, victim)
    return ResourceTransferIntent(source_id=victim.id, source_kind="COMBAT", xp_reward=grant.amount, transfer_kind="KILL_REWARD",
                                  is_group_required=False, xp_grant=grant)


@dataclass(frozen=True, slots=True)
class _Strike:
    """How one blow at one body is struck: ``atk`` is a skill's strength before the defence it meets (ch02 section 1), None the attacker's own ATK; ``reach`` is a skill's range, None the attacker's own;
    ``sort`` decides the defence the blow meets and whether it wears gear."""
    atk: Optional[float] = None
    skill_id: Optional[str] = None
    reach: Optional[float] = None
    sort: SkillCategory = SkillCategory.PHYSICAL
    is_lethal: bool = True
    normal_attack_id: Optional[str] = None  # the row an ordinary blow is struck by


def _blow_tags(attacker: Any, strike: _Strike) -> Tuple[str, ...]:
    """The damage tags of a blow at one body: an ordinary blow's are its row's; a physical skill's are those of the normal attack the body strikes with (a body cannot change its
    weapon during its own swing); a magical skill, or a physical one where that attack is magical, has none."""
    if strike.normal_attack_id is not None:
        row = normal_attack_row(strike.normal_attack_id)
    else:  # a skill
        row = normal_attack_of(attacker) if strike.sort is SkillCategory.PHYSICAL else None
        if row is not None and SkillCategory(row.sort) is not SkillCategory.PHYSICAL:
            row = None
    return () if row is None else tuple(row.damage_tags)


def _blow_social(attacker: Any, defender: Any, damage: int, alive: bool, tick: int) -> SocialUpdate:
    """What the struck body remembers of one attacker's blow: the bond, the grudge and, when it went down, the defeat."""
    return SocialUpdate(
        tick_set=tick,
        bond_updates=[SocialBondUpdate(target_id=attacker.id, sentiment_delta=-0.1, familiarity_delta=0.05)],
        grudge_delta={attacker.id: damage / defender.combat.max_hp},
        combat_loss_delta={attacker.id: 1} if not alive else {},
    )


def _ordinary_strike(attacker: Any, row_id: str = "", is_lethal: bool = True) -> _Strike:
    """An ordinary blow, with the attack and the sort of its row (``ordinary_blow``)."""
    blow = ordinary_blow(attacker, row_id)
    return _Strike(atk=blow.attack, sort=blow.sort, is_lethal=is_lethal, normal_attack_id=blow.row_id)


class CombatResolutionSystem:
    """
    Authoritative logic for combat interactions and outcomes.
    Matches legacy 'CombatInteractionService'.
    VERIFIED v2: combat
    """
    
    # Rulebook Constants (Recovered from Legacy/Epic 17)
    HIGH_GROUND_BONUS = 0.20
    FLANKING_BONUS = 0.15
    COVER_REDUCTION = 0.30
    BOND_SYNERGY_BONUS = 0.10

    @staticmethod
    def calculate_damage(
        attacker: EntityState, 
        defender: EntityState,
        atk_mult: float = 1.0,
        def_mult: float = 1.0,
        base_atk: Optional[float] = None
    ) -> int:
        """
        Pillar 3: Fractional Armor Mitigation
        Formula: damage = (atk * atk_mult) * ((atk * atk_mult) / ((atk * atk_mult) + (def * def_mult) * 2.0 + 1.0))
        VERIFIED v2: legacy_damage_parity
        Logic ID: COMB-200 (Damage calculation math is consistent with legacy rules)
        """
        atk = float(attacker.combat.atk if base_atk is None else base_atk) * atk_mult  # base_atk: a blow that does not strike with the attacker's own ATK (a skill, a splash)
        return CombatResolutionSystem.damage_from(atk, float(defender.combat.def_stat) * def_mult)

    @staticmethod
    def damage_from(atk: float, dfn: float, share: float = 1.0) -> int:
        """The damage sum of two numbers, the one home of the formula: a blow of attack ``atk`` against defence ``dfn``, at least 1.
        ``share`` is what is left of it after a graze, taken before the one rounding; every estimate leaves it at 1.0."""
        return max(1, int(atk * (atk / (atk + dfn * 2.0 + 1.0)) * share))

    @staticmethod
    def _landed(attacker: EntityState, defender: EntityState, state: AuthoritativeState, sort: int,
                numbers: Tuple[float, float]) -> Tuple[int, Tuple[int, bool]]:
        """A real blow of ``numbers`` (attack, defence): its full damage, and (damage done, grazed)."""
        full = CombatResolutionSystem.damage_from(*numbers)
        if not grazes(attacker, defender, state.seed, state.tick, sort):
            return full, (full, False)
        return full, (CombatResolutionSystem.damage_from(*numbers, blow_settings().grazed_damage_share), True)

    @staticmethod
    def _get_tactical_multipliers(
        attacker: EntityState,
        defender: EntityState,
        state: AuthoritativeState,
    ) -> Tuple[float, float, Dict[str, float]]:
        """
        Calculates all tactical multipliers for an attack.
        Consolidated from resolve_attack for reuse.
        """
        from src.engine.legality import LegalityServiceV2
        
        atk_mult = 1.0
        def_mult = 1.0
        trace = {}
        
        if LegalityServiceV2.check_high_ground(attacker.navigation.position, defender.navigation.position, state):
            atk_mult += CombatResolutionSystem.HIGH_GROUND_BONUS
            trace["HIGH_GROUND"] = CombatResolutionSystem.HIGH_GROUND_BONUS
            
        is_flanked, is_surrounded = LegalityServiceV2.check_flanking(defender.id, state)
        if is_flanked:
            atk_mult += CombatResolutionSystem.FLANKING_BONUS
            trace["FLANKING"] = CombatResolutionSystem.FLANKING_BONUS
            
        if is_surrounded:
            # VERIFIED v2: RPG-COMBAT-200
            atk_mult += 0.25
            trace["SURROUNDED"] = 0.25
            
        if LegalityServiceV2.check_cover(attacker.navigation.position, defender.navigation.position, state):
            # Logic ID: COMB-262 (Cover behavior is explicit)
            def_mult += CombatResolutionSystem.COVER_REDUCTION
            trace["COVER_REDUCTION"] = CombatResolutionSystem.COVER_REDUCTION
            
        if any(s.kind == "frozen" for s in defender.combat.status_effects):
            atk_mult *= 1.5
            trace["SHATTER"] = 1.5
            
        for name, factor in _biological_attack_modifiers(attacker.biological).items():
            atk_mult *= factor
            trace[name] = factor
            
        for card in cards_of(attacker.social):
            if card.familiarity > 0.5:
                ally = state.entities.get(card.subject_id)
                if ally and LegalityServiceV2.is_adjacent(attacker.navigation.position, ally.navigation.position) and _stands_with(attacker, ally, defender, state.tick):
                    atk_mult += CombatResolutionSystem.BOND_SYNERGY_BONUS
                    trace["BOND_SYNERGY"] = CombatResolutionSystem.BOND_SYNERGY_BONUS
                    break
        
        return atk_mult, def_mult, trace

    @staticmethod
    def _get_durability_decay(attacker: EntityState, defender: EntityState) -> Tuple[Optional[EquipmentUpdate], Optional[EquipmentUpdate]]:
        """Phase 8: Calculate durability loss for attacker and defender."""
        attacker_equip_upd = None
        if attacker.equipment.slots.get(EquipSlot.MAIN_HAND):
            attacker_equip_upd = EquipmentUpdate(
                durability_delta={EquipSlot.MAIN_HAND: -1.0}
            )
            
        defender_equip_upd = None
        def_dur_deltas = {}
        for slot in (EquipSlot.TORSO, EquipSlot.LEGS, EquipSlot.HEAD):
            if defender.equipment.slots.get(slot):
                def_dur_deltas[slot] = -0.5
        if def_dur_deltas:
            defender_equip_upd = EquipmentUpdate(durability_delta=def_dur_deltas)
            
        return attacker_equip_upd, defender_equip_upd

    @staticmethod
    def resolve_attack(
        attacker: EntityState,
        defender: EntityState,
        state: AuthoritativeState,
        is_lethal: bool = True
    ) -> CombatUpdate:
        """A plain blow at one body, with Tactical Modifiers."""
        return CombatResolutionSystem._resolve_blow(attacker, defender, state, _ordinary_strike(attacker, is_lethal=is_lethal))

    @staticmethod
    def _resolve_blow(attacker: EntityState, defender: EntityState, state: AuthoritativeState, strike: _Strike) -> CombatUpdate:
        """The one resolution of a blow at one body, plain or skill: may it start, then the hit."""
        from src.engine.legality import LegalityServiceV2

        # 0. Legality Check
        is_legal, reason = LegalityServiceV2.verify_attack_legality(attacker, defender, state, reach=strike.reach)
        if not is_legal:
            return CombatResolutionSystem._refused_blow(attacker, reason)
        return CombatResolutionSystem._work_out_hit(attacker, defender, state, strike)

    @staticmethod
    def _refused_blow(attacker: EntityState, reason: ReasonCode) -> CombatUpdate:
        """A blow that does nothing to the defender."""
        return CombatUpdate(attacker_id=attacker.id, outcome_kind="REJECTED", failure_reason=reason)

    @staticmethod
    def land_blow(attacker: EntityState, defender: EntityState, state: AuthoritativeState, skill_atk: Optional[float] = None,
                  what: str = "") -> CombatUpdate:
        """A blow already under way reaches its end: the landing is asked (not reach or the bar), and the hit is worked out with both bodies as they are now.
        ``what`` is the swing record's id: with ``skill_atk`` that skill's, else the row of the normal attack the swing began with."""
        from src.engine.legality import LegalityServiceV2

        lands, reason = LegalityServiceV2.verify_blow_landing(defender)
        if not lands:
            return CombatResolutionSystem._refused_blow(attacker, reason)
        strike = _ordinary_strike(attacker, what) if skill_atk is None else CombatResolutionSystem._skill_strike(skill_atk, what or None)
        return CombatResolutionSystem._work_out_hit(attacker, defender, state, strike)

    @staticmethod
    def _skill_strike(skill_atk: float, skill_id: Optional[str]) -> _Strike:
        row = None if skill_id is None else skill_row(skill_id)
        return (_Strike(atk=skill_atk, skill_id=skill_id) if row is None
                else _Strike(atk=skill_atk, skill_id=skill_id, reach=row.range, sort=row.category))

    @staticmethod
    def _work_out_hit(attacker: EntityState, defender: EntityState, state: AuthoritativeState, strike: _Strike) -> CombatUpdate:
        """What the blow does to both, once it is allowed."""
        is_lethal = strike.is_lethal

        # 1. Evaluate Tactical Context
        atk_mult, def_mult, trace = CombatResolutionSystem._get_tactical_multipliers(
            attacker, defender, state
        )

        # 3. Calculate Damage
        blow_atk = float(attacker.combat.atk if strike.atk is None else strike.atk) * atk_mult
        blow_dfn = float(defence_against(defender, strike.sort)) * def_mult  # the defence this sort of blow meets
        sort = PLAIN_BLOW if strike.skill_id is None else SKILL_BLOW
        full_damage, landed = CombatResolutionSystem._landed(attacker, defender, state, sort, (blow_atk, blow_dfn))
        damage = landed[0]
        trace["FINAL_ATK_MULT"] = atk_mult
        trace["FINAL_DEF_MULT"] = def_mult
        # Logic ID: COMB-278 (Combat result emits damage trace)
        
        # 4. Determine Outcome
        new_hp = defender.combat.hp - damage
        outcome = "SURVIVE"
        alive = True
        
        if new_hp <= 0:
            outcome = "KILL" if is_lethal else "DEFEAT"
            alive = False

        # 5. Durability Decay (Phase 8): a magic blow wears neither the weapon nor the armour
        attacker_equip_upd, defender_equip_upd = (CombatResolutionSystem._get_durability_decay(attacker, defender)
                                                  if strike.sort is SkillCategory.PHYSICAL else (None, None))

        # 6. Wound Infliction
        wound_upd = CombatResolutionSystem._get_wound_infliction(attacker, defender, damage, state.tick, _blow_tags(attacker, strike)) if alive else None
        if wound_upd:
            trace["WOUND_INFLICTED"] = 1.0

        # 7. Social Consequences
        social_upd = _blow_social(attacker, defender, damage, alive, state.tick)

        # 8. Generate Resource Intents
        resource_transfers = []
        if not alive and defender.combat.alive:
             resource_transfers.append(_kill_transfer(attacker, defender))
        # Logic ID: COMB-279 (Combat result emits kill/death consequence)
        # Logic ID: COMB-280 (Combat result emits reward/progression consequence)
        # Logic ID: PROG-064 (XP/reward grant is authoritative and traceable)

        return CombatUpdate(
            damage_taken=damage,
            hp_delta=-damage,
            attacker_id=attacker.id, hit_tick_set=state.tick, hit_damage_set=full_damage,
            alive_set=alive,
            outcome_kind=outcome,
            is_lethal=is_lethal,
            equipment_upd=defender_equip_upd,
            attacker_equipment_upd=attacker_equip_upd,
            wound_update=wound_upd,
            social_upd=social_upd,
            resource_transfers=resource_transfers,
            fight_blows=_fight_blows(attacker, defender, landed, state.tick, strike),
            trace=trace
        )

    @staticmethod
    def resolve_skill_usage(
        attacker: EntityState,
        defender: EntityState,
        state: AuthoritativeState,
        skill_atk: float,
        skill_id: Optional[str] = None,
    ) -> CombatUpdate:
        """``skill_atk`` is the skill's strength before the defence it meets (ch02 section 1): the blow takes the plain blow's tactical modifiers, defence and consequences, and reaches as far as the skill's own range."""
        return CombatResolutionSystem._resolve_blow(attacker, defender, state, CombatResolutionSystem._skill_strike(skill_atk, skill_id))

    @staticmethod
    def resolve_aoe_attack(
        attacker: EntityState,
        target_pos: Tuple[float, float],
        radius: int,
        state: AuthoritativeState,
        defender: Optional[EntityState] = None,
        is_lethal: bool = True
    ) -> Dict[int, CombatUpdate]:
        from src.engine.legality import LegalityServiceV2

        is_legal, reason = LegalityServiceV2.verify_aoe_legality(attacker, target_pos, state)
        if not is_legal:
            return {attacker.id: CombatUpdate(
                attacker_id=attacker.id,
                outcome_kind="REJECTED",
                failure_reason=reason
            )}
            
        updates: Dict[int, CombatUpdate] = {}
        all_transfers = []
        # 1. Primary Target
        primary_damage = 0
        if defender:
            is_def_legal, _ = LegalityServiceV2.verify_attack_legality(attacker, defender, state)
            if is_def_legal:
                full_primary, primary = CombatResolutionSystem._landed(attacker, defender, state, AREA_BLOW, (float(attacker.combat.atk), float(defender.combat.def_stat)))
                primary_damage = primary[0]
                new_hp = defender.combat.hp - primary_damage
                is_kill = new_hp <= 0
                
                att_dur, def_dur = CombatResolutionSystem._get_durability_decay(attacker, defender)
                
                social_up = SocialUpdate(tick_set=state.tick,
                    bond_updates=[SocialBondUpdate(target_id=attacker.id, sentiment_delta=-0.1, familiarity_delta=0.05)],
                    grudge_delta={attacker.id: primary_damage / defender.combat.max_hp}
                )

                updates[defender.id] = CombatUpdate(
                    attacker_id=attacker.id, hit_tick_set=state.tick, hit_damage_set=full_primary,
                    damage_taken=primary_damage,
                    hp_delta=-primary_damage,
                    alive_set=not is_kill,
                    outcome_kind="KILL" if is_kill and is_lethal else ("DEFEAT" if is_kill else "SURVIVE"),
                    is_lethal=is_lethal,
                    equipment_upd=def_dur,
                    social_upd=social_up,
                    wound_update=CombatResolutionSystem._get_wound_infliction(attacker, defender, primary_damage, state.tick) if not is_kill else None,
                    fight_blows=_fight_blows(attacker, defender, primary, state.tick),
                )
                
                if is_kill:
                    all_transfers.append(_kill_transfer(attacker, defender))
            else:
                defender = None

        # 2. Splash Victims
        splash_damage = attacker.combat.atk / 2
        splash_intents = []
        
        victim_ids = sorted(list(state.entities.keys()))
        for other_id in victim_ids:
            other_ent = state.entities[other_id]
            if other_id == attacker.id: continue
            if defender and other_id == defender.id: continue
            
            dist = LegalityServiceV2.get_manhattan_dist(target_pos, other_ent.navigation.position)
            if dist <= radius:
                # COMB-006: radius application legality — only living, active entities are valid splash targets
                if not other_ent.combat.alive or not other_ent.lifecycle.active or is_lodged(other_ent):  # (F3: a lodger is indoors and is never splashed)
                    continue
                if not are_entities_hostile(attacker, other_ent, RelationContext(distance=float(dist), combat_engaged=True)):
                    continue

                if LegalityServiceV2.has_line_of_sight(target_pos, other_ent.navigation.position, state):
                    full_splash, splash = CombatResolutionSystem._landed(attacker, other_ent, state, SPLASH_BLOW, (float(splash_damage), float(other_ent.combat.def_stat)))  # defence only: a splash is not aimed
                    v_damage = splash[0]
                    new_hp = other_ent.combat.hp - v_damage
                    is_kill = new_hp <= 0
                    
                    _, def_dur = CombatResolutionSystem._get_durability_decay(attacker, other_ent)

                    social_up = SocialUpdate(tick_set=state.tick,
                        bond_updates=[SocialBondUpdate(target_id=attacker.id, sentiment_delta=-0.05, familiarity_delta=0.02)],
                        grudge_delta={attacker.id: v_damage / other_ent.combat.max_hp}
                    )

                    updates[other_id] = CombatUpdate(
                        attacker_id=attacker.id, hit_tick_set=state.tick, hit_damage_set=full_splash,
                        damage_taken=v_damage,
                        hp_delta=-v_damage,
                        alive_set=not is_kill,
                        outcome_kind="KILL" if is_kill and is_lethal else ("DEFEAT" if is_kill else "SURVIVE"),
                        is_lethal=is_lethal,
                        equipment_upd=def_dur,
                        social_upd=social_up,
                        wound_update=CombatResolutionSystem._get_wound_infliction(attacker, other_ent, v_damage, state.tick) if not is_kill else None,
                        fight_blows=_fight_blows(attacker, other_ent, splash, state.tick),
                    )
                    
                    splash_intents.append(CombatIntent(
                        attacker_id=attacker.id,
                        damage=v_damage,
                        is_lethal=is_lethal,
                        impact_pos=other_ent.navigation.position
                    ))
                    
                    if is_kill and other_ent.combat.alive:
                        all_transfers.append(_kill_transfer(attacker, other_ent))

        # 3. Attacker Update
        updates[attacker.id] = CombatUpdate(
            attacker_id=attacker.id,
            outcome_kind="SUCCESS",
            simultaneous_intents=[CombatIntent(
                attacker_id=attacker.id,
                damage=primary_damage,
                is_lethal=is_lethal,
                splash_radius=radius,
                splash_damage=splash_damage,
                impact_pos=target_pos
            )] + splash_intents,
            attacker_equipment_upd=CombatResolutionSystem._get_durability_decay(attacker, attacker)[0],
            resource_transfers=all_transfers
        )
        
        return updates

    @staticmethod
    def _get_wound_infliction(attacker: EntityState, defender: EntityState, damage: float, tick: int,
                              tags: Tuple[str, ...] = ()) -> Optional[WoundUpdate]:
        """The wound a blow leaves on a body that lives through it: the kind by the blow's ``tags`` and its share of full health; None below the smallest share of the data."""
        share = min(1.0, damage / max(1, defender.combat.max_hp))  # one share for the edge, the kind and the severity
        kind = kind_for(tags, share)
        if kind is None:
            return None
        from src.core.updates import WoundUpdate
        from src.engine.rpg_depth import WoundService
        return WoundUpdate(wounds_add=[WoundService.create_wound(kind, share, tick=tick, wound_id=f"w_{attacker.id}_{defender.id}_{tick}")])
