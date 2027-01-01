"""The thirty bodies of the arena and the sheet of each: its final stats.

Fifteen are five kinds at levels 1, 5 and 10. Their level-1 numbers are the game's stat profiles and they grow through the game's own level-up
and apply code with a fixed seed. Fifteen more are three of those bodies with one final stat raised by half (graze: set to 0.2), so the
weight of one stat can be told apart from the others.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import yaml

from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import graze_rule, readiness_gain
from src.content.common_knowledge_seed import default_self_model
from src.content.progression_settings import largest_stamina, progression_settings
from src.core.builder import V2EntityBuilder
from src.core.derived_stats import (
    attribute_amount,
    quickness_factor,
    without_float_noise,
)
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState, EntityState, PersonalityComponent
from src.core.updates import EntityUpdate, RewardUpdate, StateUpdate
from src.domains.combat_engagement.power import true_power
from src.engine.apply import ApplyPath
from src.engine.evolution import EvolutionSystem
from src.progression.leveling import LevelingService

PROFILES_FILE = Path(__file__).resolve().parents[3] / "data" / "content" / "entities" / "stat_profiles.yaml"
KINDS = (("human", "commoner_base"), ("wolf", "wolf_predator_base"), ("goblin", "goblin_raider_base"), ("orc", "orc_brute_base"),
         ("troll", "troll_brute_base"))
LEVELS = (1, 5, 10)
#: weak, middle, strong: the bodies that get one stat raised.
RAISED_BASES = ("goblin-1", "orc-5", "troll-5")
RAISED_STATS = ("health", "attack", "defence", "quickness", "graze")
RAISE = 0.5
RAISED_GRAZE = 0.2
LEVEL_SEED = 42
_MOST_AGILITY = 400


def _spawned(kind: str, profile: dict) -> EntityState:
    """A level-1 body of ``kind`` with its profile's numbers as final stats, made as the world compiler makes one."""
    return (V2EntityBuilder(1).kind(kind).location(0.0, 0.0)
            .identity(role=EntityRole.MONSTER, personality=PersonalityComponent(bravery=0.5))
            .combat(hp=profile["hp"], max_hp=profile["max_hp"], atk=profile["atk"], def_stat=profile["def"],
                    attack_range=profile["attack_range"], readiness=100.0)
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule)
            .replace_self_model(default_self_model())
            .lifecycle(active=True)
            .build())


def grown(body: EntityState, level: int) -> EntityState:
    """``body`` at ``level``: the experience is given at once and the game's level-up and apply code do the rest. The skills those levels teach are
    taken away again: the power score is tried on bodies without skills."""
    settings = progression_settings()
    xp = sum(LevelingService.get_xp_required(at, settings) for at in range(body.identity.evolution_level, level))
    if xp == 0:
        return body
    state = AuthoritativeState(tick=1, seed=LEVEL_SEED, entities={body.id: body})
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, reward=RewardUpdate(xp_gain=xp))})
    after = ApplyPath.apply_generation(state, EvolutionSystem.evaluate(state, update)).entities[body.id]
    if after.identity.evolution_level != level:
        raise AssertionError(f"wanted level {level}, the game gave {after.identity.evolution_level}")
    return replace(after, identity=replace(after.identity, learned_skills=frozenset()))


def _agility_for(body: EntityState, wanted_factor: float) -> int:
    """The agility whose quickness is nearest to ``wanted_factor``."""
    uses = attribute_uses()
    points = range(body.attributes.agility, _MOST_AGILITY)
    return min(points, key=lambda agility: abs(quickness_factor(uses, replace(body.attributes, agility=agility)) - wanted_factor))


def raised(body: EntityState, stat: str) -> EntityState:
    """``body`` with one final stat changed. The base term moves with the final number, so the game's re-derivation (a wound asks for one)
    gives the raised number again."""
    combat, attributes = body.combat, body.attributes
    if stat == "health":
        points = int(combat.max_hp * RAISE)
        combat = replace(combat, hp=combat.hp + points, max_hp=combat.max_hp + points, base_hp=combat.base_hp + points)
    elif stat == "attack":
        more = combat.atk * RAISE
        combat = replace(combat, atk=without_float_noise(combat.atk + more), base_atk=without_float_noise(combat.base_atk + more))
    elif stat == "defence":
        more = combat.def_stat * RAISE
        combat = replace(combat, def_stat=without_float_noise(combat.def_stat + more), base_def=without_float_noise(combat.base_def + more))
    elif stat == "graze":
        combat = replace(combat, evasion=RAISED_GRAZE, base_evasion=combat.base_evasion + RAISED_GRAZE - combat.evasion)
    elif stat == "quickness":
        uses = attribute_uses()
        quicker = replace(attributes, agility=_agility_for(body, quickness_factor(uses, attributes) * (1.0 + RAISE)))
        # Agility gives graze too; the base term takes that back, so quickness is the one final stat that changes.
        extra_graze = attribute_amount(uses, "graze_chance", quicker) - attribute_amount(uses, "graze_chance", attributes)
        combat = replace(combat, readiness_speed=readiness_gain(quicker), base_evasion=combat.base_evasion - extra_graze)
        attributes = quicker
    else:
        raise ValueError(f"no such stat: {stat}")
    return replace(body, combat=combat, attributes=attributes)


def bodies() -> dict[str, EntityState]:
    """Name to body, in the written order the kept-aside rule counts in: kinds by level, then one raised stat after another."""
    profiles = {row["id"]: row for row in yaml.safe_load(PROFILES_FILE.read_text(encoding="utf-8"))}
    table = {f"{kind}-{level}": grown(_spawned(kind, profiles[profile]), level) for kind, profile in KINDS for level in LEVELS}
    for stat in RAISED_STATS:
        for base in RAISED_BASES:
            table[f"{base}+{stat}"] = raised(table[base], stat)
    return table


def sheet(name: str, body: EntityState) -> dict:
    """The final stats of one body. Reach and stamina are listed only; ``true_power`` is today's number."""
    combat = body.combat
    return {"name": name, "health": combat.max_hp, "attack": combat.atk, "defence": combat.def_stat, "quickness": combat.readiness_speed,
            "graze": combat.evasion, "reach": combat.range, "stamina": body.stamina.max_stamina, "true_power": true_power(body)}


