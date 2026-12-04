"""Scenes for the XP-without-a-level refill rows (TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA).

Real-tick scenes: the shape of the executed compiled_refill_repro (#715 7300418150): ONE compiled frontier human at half of its DERIVED max_hp, stamina 50.0, level 1, a held
ENTITY_ACT, ONE compiled goblin beside it, state tick 5, one `Kernel.tick_once()` on the local route or the worker route (`act_proposal_scenes.tick`).
Direct scenes: a hand-made `EntityUpdate` run through `EvolutionSystem.evaluate` (which writes `evolution_level_set` on every update with an identity update, evolution.py:37-44, :121)
and then `ApplyPath._apply_entity_update`, on a builder body at hp 10 of its derived max and stamina 30.0, so a refill to max and "left as it was" cannot be confused.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Optional, Tuple

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, EntityState, EquipSlot
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.evolution import EvolutionSystem
from src.progression.leveling import LevelingService
from tests.helpers import act_proposal_scenes as S

HP_BEFORE = 10
STAMINA_BEFORE = 30.0


# ---- real tick (compiled bodies) ----

def compiled_scene(*, armed: bool, goblin_hp: int, points: int = 0, payload: Optional[Dict[str, Any]] = None, extra_identity: Optional[Dict[str, Any]] = None) -> Tuple[AuthoritativeState, int, int]:
    """(state, human id, goblin id). The human keeps its compiled DERIVED max_hp; hp is half of it (integer division)."""
    st = S.world()
    human = next(e for e in st.entities.values() if e.kind == "human" and e.navigation.lodged_in is None)
    gob = next(e for e in st.entities.values() if e.kind == "goblin")
    x, y = float(human.navigation.position[0]), float(human.navigation.position[1])
    equip = replace(human.equipment, slots={EquipSlot.MAIN_HAND: "iron_sword"} if armed else {}, durability={EquipSlot.MAIN_HAND: 100.0} if armed else {})
    ident = replace(human.identity, evolution_level=1, evolution_points=points, **(extra_identity or {}))
    human = replace(human, combat=replace(human.combat, hp=human.combat.max_hp // 2, readiness=100.0), stamina=replace(human.stamina, current=50.0), equipment=equip, identity=ident,
                    navigation=replace(human.navigation, target=None, path=[], lodged_in=None),
                    task=replace(human.task, work_kind="ENTITY_ACT", payload=payload or {"action": "ATTACK", "target_id": gob.id}))
    gob = replace(gob, combat=replace(gob.combat, hp=goblin_hp, max_hp=max(goblin_hp, 1), readiness=100.0), navigation=replace(gob.navigation, position=(x + 1.0, y), target=None, path=[]),
                  task=replace(gob.task, work_kind="IDLE", payload={}))
    return replace(st, tick=5, entities={human.id: human, gob.id: gob}), human.id, gob.id


def xp_for_a_level_minus(margin: int = 5) -> int:
    """Points so that a 10 XP kill at level 1 really raises the level (the repro's D')."""
    return max(0, LevelingService.get_xp_required(1) - margin)


# ---- direct (hand-made update through EvolutionSystem then ApplyPath) ----

def body(*, armed: bool = True, hp: int = HP_BEFORE, stamina: float = STAMINA_BEFORE, points: int = 0, ap: int = 0) -> EntityState:
    b = (V2EntityBuilder(1).kind("hero").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD, evolution_level=1, evolution_points=points, unspent_ap=ap)
         .combat(hp=hp, max_hp=500, atk=10, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=stamina))
    if armed:
        b = b.equipment(slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: 100.0})
    return b.build()


def through_evolution_and_apply(e: EntityState, update: EntityUpdate) -> EntityState:
    """EvolutionSystem.evaluate (as pipeline.py:378 runs it) then the authoritative per-entity apply."""
    state = AuthoritativeState(tick=5, seed=S.SEED, entities={e.id: e})
    su = EvolutionSystem.evaluate(state, StateUpdate(entity_updates={e.id: update}))
    return ApplyPath._apply_entity_update(e, su.entity_updates[e.id])


def apply_only(e: EntityState, update: EntityUpdate) -> EntityState:
    """The per-entity apply on a hand-made update, with no EvolutionSystem: the shape no act stages (plan row 13, clause 2)."""
    return ApplyPath._apply_entity_update(e, update)


def hp_stamina(e: EntityState) -> Tuple[float, float]:
    return e.combat.hp, e.stamina.current


def is_refilled(e: EntityState) -> bool:
    """True when hp is at the (new) max and stamina at its max."""
    return e.combat.hp == e.combat.max_hp and e.stamina.current == e.stamina.max_stamina
