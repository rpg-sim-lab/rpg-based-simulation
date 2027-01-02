# Compliance IDs: COMB-166, PROG-057, PROG-086, STRAT-145, STRAT-146, STRAT-147, SUB-001, TOWN-077, WORLD-005, WORLD-009, WORLD-010, WORLD-011, WORLD-012, WORLD-013, WORLD-014, WORLD-015, WORLD-016, WORLD-017, WORLD-018, WORLD-019, WORLD-044, WORLD-045, WORLD-046, WORLD-047, WORLD-050, WORLD-051
# Compliance IDs: PROG-057, STRAT-145, STRAT-146, STRAT-147, TOWN-077, WORLD-009, WORLD-010, WORLD-011, WORLD-012, WORLD-013, WORLD-014, WORLD-015, WORLD-016, WORLD-017, WORLD-018, WORLD-019, WORLD-051
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import attack_numbers, graze_rule, readiness_gain
from src.content_semantics.birth_talent import own_gift, with_birth_gift
from src.content.hero_species import hero_species_id
from src.content.progression_settings import largest_stamina
from src.content_semantics.personality import (
    build_personality_for_entity,
    get_action_style_for_bravery,
)
from src.core.enums import ActionType, Domain, EntityRole, Faction
from src.core.navigation_component import with_home_given
from src.core.spawn_errors import NoFreeSpawnTileError
from src.core.standable_tile import static_obstruction
from src.core.state import (
    AptitudeComponent,
    AttributeComponent,
    AuthoritativeState,
    BiologicalComponent,
    CombatComponent,
    EntityState,
    EquipmentComponent,
    IdentityComponent,
    InventoryComponent,
    ItemStack,
    LifecycleComponent,
    NavigationComponent,
    PersonalityComponent,
    SocialComponent,
    StrategicComponent,
    TaskComponent,
)
from src.platform.rng import DeterministicRNG

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState

# TCK-20261005-SPAWN-MONSTER-STRIPS-CATALOG-FACTION: runtime-spawned kinds whose catalog faction is declared in
# content (entity_archetypes.yaml `faction`, factions.yaml `common_species`) or ruled by the owner (2026-10-06:
# dragonkin is dragon_cult; wolf/slime/bear/harpy/golem are wild_beast_pack once legality is symmetric, CONFLICT-03,
# TCK-20261006-WILD-BEAST-PACK-LEGALITY-IS-ONE-WAY). world_boss is absent on purpose (boss feature design is
# deferred). Hostility stays on the legacy bucket (every faction here has legacy_engine_bucket MONSTER_HORDE);
# nothing may route a spawned monster's hostility through catalog alignment.
SPAWN_KIND_CATALOG_FACTION: Dict[str, str] = {
    "goblin_warrior": "goblin_warband",
    "goblin_raider": "goblin_warband",
    "orc_warrior": "orc_clan",
    "bandit": "bandit_company",
    "goblin": "goblin_warband",
    "dragonkin": "dragon_cult",
    "wolf": "wild_beast_pack",
    "slime": "wild_beast_pack",
    "bear": "wild_beast_pack",
    "harpy": "wild_beast_pack",
    "golem": "wild_beast_pack",
}


_SPAWN_FREE_TILE_RADIUS = 5
_SPAWN_REACH = 1  # tiles an entity can move in one tick


def _reach_tiles(tile: tuple[int, int]) -> set[tuple[int, int]]:
    return {(tile[0] + dx, tile[1] + dy) for dx in range(-_SPAWN_REACH, _SPAWN_REACH + 1)
            for dy in range(-_SPAWN_REACH, _SPAWN_REACH + 1)}


def _tiles_near_live_entities(state: AuthoritativeState) -> set[tuple[int, int]]:
    blocked: set[tuple[int, int]] = set()
    for e in state.entities.values():
        if e.lifecycle.active and e.combat.alive:
            blocked |= _reach_tiles((int(e.navigation.position[0]), int(e.navigation.position[1])))
    return blocked


_SPAWN_OFFSETS = sorted(
    ((dx, dy) for dx in range(-_SPAWN_FREE_TILE_RADIUS, _SPAWN_FREE_TILE_RADIUS + 1)
     for dy in range(-_SPAWN_FREE_TILE_RADIUS, _SPAWN_FREE_TILE_RADIUS + 1)),
    key=lambda o: (max(abs(o[0]), abs(o[1])), o[1], o[0]),
)


def _catalog_faction_properties(occupation: Optional[str]) -> Dict[str, Any]:
    """The catalog faction of a spawn LABEL (M1 step 4: `SPAWN_KIND_CATALOG_FACTION` is keyed by the occupation a spawner writes, not by the species in `kind`)."""
    faction_id = SPAWN_KIND_CATALOG_FACTION.get(occupation) if occupation else None
    return {"faction_id": faction_id} if faction_id else {}


class EntityGenerator:
    """
    Authoritative factory for creating new entity generations.
    Logic ID: WORLD-005 (Spawn rules are deterministic / seeded generator)
    """
    
    def __init__(self, seed: int):
        self.rng = DeterministicRNG(seed)
        self.world_seed = seed  # for_state seeds rng with seed + tick; personality stays keyed by the world seed
        self._last_id = 0
        self._claimed_tiles: tuple[int, set[tuple[int, int]]] = (-1, set())

    @classmethod
    def for_state(cls, state: AuthoritativeState, update: Any = None) -> "EntityGenerator":
        """The one factory for a mid-run generator: seeded from the tick, its id counter starts past every id already taken.

        Taken ids are the world's ``next_entity_id`` ceiling, every live id, and (when ``update`` is given) every id an earlier phase of this tick has
        already added or reserved, so a spawn site cannot forget to set its id base and two sites in one tick cannot hand out the same id
        (TCK-20261014-A-CONQUEST-STRONGHOLD-OVERWRITES-ENTITY-1)."""
        generator = cls(state.seed + state.tick)
        generator.world_seed = state.seed
        taken = max([getattr(state, "next_entity_id", 1) - 1, *state.entities])
        if update is not None:
            if update.next_entity_id_set is not None:
                taken = max(taken, update.next_entity_id_set - 1)
            taken = max([taken, *(entity.id for entity in update.entities_add)])
        generator._last_id = taken
        return generator

    def claim_tiles_of(self, state: AuthoritativeState, spawned: "List[EntityState]") -> None:
        """Mark the tiles of bodies another site already spawned this tick as taken, so a site on a fresh generator cannot stack on them (the claimed set lives on the instance)."""
        if self._claimed_tiles[0] != state.tick:
            self._claimed_tiles = (state.tick, set())
        self._claimed_tiles[1].update((int(e.navigation.position[0]), int(e.navigation.position[1])) for e in spawned)

    def free_spawn_position(self, pos: tuple[float, float], state: AuthoritativeState | None) -> tuple[float, float]:
        """LAW-OCCUPANCY-COLLISION: `pos` itself when its tile is clear, else the nearest clear tile (ring order,
        then y, then x: deterministic, no RNG). A tile is clear when it can be stood on (inside the world, not a wall, a blocked tile or a building: `static_obstruction`, Bible 06; TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON), no live entity is within `_SPAWN_REACH` tiles and no spawn
        earlier in the same tick holds it: a live entity can step onto a tile in the very tick a spawn
        lands there (both are computed from the prior state), so exact-tile occupancy is not enough.
        Raises when nothing in the search radius is clear: a silent stack would trip the hard law every tick."""
        if state is None:
            return pos
        if self._claimed_tiles[0] != state.tick:
            self._claimed_tiles = (state.tick, set())
        claimed = self._claimed_tiles[1]
        blocked = claimed | _tiles_near_live_entities(state)
        bx, by = int(pos[0]), int(pos[1])
        for dx, dy in _SPAWN_OFFSETS:
            tile = (bx + dx, by + dy)
            if tile not in blocked and static_obstruction(tile, state) is None:
                claimed.add(tile)
                return pos if (dx, dy) == (0, 0) else (float(bx + dx), float(by + dy))
        raise NoFreeSpawnTileError(f"no clear spawn tile within {_SPAWN_FREE_TILE_RADIUS} of {pos} at tick {state.tick}")

    def _personality_for(self, entity_id: int, faction: Faction, properties: Dict[str, Any]) -> PersonalityComponent:
        """The spawned body's personality, keyed by (world seed, entity id) and biased by its faction, as the archetype factory draws it."""
        faction_id = properties.get("faction_id") or faction.name.lower()
        return build_personality_for_entity(entity_id, faction_id, self.world_seed)

    def _gifted(self, body: EntityState) -> EntityState:
        """``body`` with the birth gift of a body without parents, keyed as its personality is."""
        return with_birth_gift(body, own_gift(self.world_seed, body.id, body.kind))

    def get_next_id(self) -> int:
        self._last_id += 1
        return self._last_id

    def spawn_hero(self, pos: tuple[float, float], state: AuthoritativeState | None = None, name: str = "Hero", difficulty_tier: int = 1) -> EntityState:
        """Spawn a new hero with role-specific base stats and difficulty-scaled starting power."""
        entity_id = self.get_next_id()
        
        from src.world.spawn_config import DIFFICULTY_TIERS
        mults = DIFFICULTY_TIERS.get(difficulty_tier, DIFFICULTY_TIERS[1])
        
        # Base stats (Legacy parity for testing)
        base_hp = 100 * mults.hp
        base_atk = 15 * mults.atk
        base_def = 5 * mults.def_stat
        base_gold = 50 * mults.gold
        
        tick = state.tick if state else 0
        evolution_level = self.rng.get_int(Domain.SPAWN, tick, entity_id, mults.level_min, mults.level_max)
        
        from src.entities.checked_builder import species_builder
        personality = self._personality_for(entity_id, Faction.TOWN_COUNCIL, {})
        return self._gifted(species_builder(entity_id, hero_species_id(), "EntityGenerator.spawn_hero")
            .location(*pos)
            .identity(role=EntityRole.HERO, faction=Faction.TOWN_COUNCIL, evolution_level=evolution_level, occupation="hero", personality=personality)
            .combat(hp=int(base_hp), max_hp=int(base_hp), atk=base_atk, def_stat=base_def, readiness=100.0, action_style=get_action_style_for_bravery(personality.bravery))
            .inventory(gold=int(base_gold))
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .build())

    def spawn_monster(self, pos: tuple[float, float], state: AuthoritativeState | None = None, *, species: str, occupation: Optional[str], difficulty_tier: int = 1) -> EntityState:
        """Spawn a regular monster with difficulty-scaled stats. `species` is the id written to `kind`, `occupation` the label (None for none); neither has a default (M1 step 4)."""
        entity_id = self.get_next_id()
        
        from src.world.spawn_config import DIFFICULTY_TIERS
        mults = DIFFICULTY_TIERS.get(difficulty_tier, DIFFICULTY_TIERS[1])
        
        tick = state.tick if state else 0
        evolution_level = self.rng.get_int(Domain.SPAWN, tick, entity_id, mults.level_min, mults.level_max)
        
        # Generic monster base (fallback)
        base_hp = 50 * mults.hp
        base_atk = 10 * mults.atk
        base_def = 5 * mults.def_stat
        base_gold = 10 * mults.gold
        
        from src.entities.checked_builder import species_builder
        properties = _catalog_faction_properties(occupation)
        personality = self._personality_for(entity_id, Faction.MONSTER_HORDE, properties)
        return with_home_given(self._gifted(species_builder(entity_id, species, "EntityGenerator.spawn_monster")
            .location(*self.free_spawn_position(pos, state))
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, evolution_level=evolution_level, properties=properties, occupation=occupation, personality=personality)
            .navigation(home_position=pos)
            .combat(hp=int(base_hp), max_hp=int(base_hp), atk=base_atk, def_stat=base_def, readiness=100.0, action_style=get_action_style_for_bravery(personality.bravery))
            .inventory(gold=int(base_gold))
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .build()), tick)
    def spawn_magical_demonic_entity(
        self, pos: tuple[float, float], state: AuthoritativeState | None = None,
        kind: str = "magical_demonic_entity", difficulty_tier: int = 4, birth_tick: int = 0,
    ) -> EntityState:
        """Spawn a parentless magical/demonic entity directly at ADULT life stage (no
        CHILD->ADULT maturation clock), with birth-record fields populated via the
        parentless V2EntityBuilder.birth_record() path (both parent ids None)."""
        entity_id = self.get_next_id()

        from src.world.spawn_config import DIFFICULTY_TIERS
        mults = DIFFICULTY_TIERS.get(difficulty_tier, DIFFICULTY_TIERS[1])

        tick = state.tick if state else 0
        evolution_level = self.rng.get_int(Domain.SPAWN, tick, entity_id, mults.level_min, mults.level_max)

        base_hp = 50 * mults.hp
        base_atk = 10 * mults.atk
        base_def = 5 * mults.def_stat
        base_gold = 10 * mults.gold

        from src.entities.checked_builder import species_builder
        personality = self._personality_for(entity_id, Faction.MONSTER_HORDE, {})
        return with_home_given(self._gifted(species_builder(entity_id, kind, "EntityGenerator.spawn_magical_demonic_entity")
            .location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE,
                      evolution_level=evolution_level, occupation=None, personality=personality)
            .navigation(home_position=pos)
            .combat(hp=int(base_hp), max_hp=int(base_hp), atk=base_atk, def_stat=base_def, readiness=100.0, action_style=get_action_style_for_bravery(personality.bravery))
            .inventory(gold=int(base_gold))
            .birth_record(parent_a_entity_id=None, parent_b_entity_id=None, birth_tick=birth_tick, birth_city_id=None)
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .build()), tick)

    def spawn_goblin(self, pos: tuple[float, float], state: AuthoritativeState | None = None, difficulty_tier: int = 1) -> EntityState:
        """Specialized goblin spawn with specific base stats for scaling tests."""
        entity_id = self.get_next_id()
        
        from src.world.spawn_config import DIFFICULTY_TIERS
        mults = DIFFICULTY_TIERS.get(difficulty_tier, DIFFICULTY_TIERS[1])
        
        tick = state.tick if state else 0
        evolution_level = self.rng.get_int(Domain.SPAWN, tick, entity_id, mults.level_min, mults.level_max)
        
        # Goblin base: 30 HP, 8 ATK, 2 DEF, 5 Gold
        base_hp = 30 * mults.hp
        base_atk = 8 * mults.atk
        base_def = 2 * mults.def_stat
        base_gold = 5 * mults.gold
        
        from src.entities.checked_builder import species_builder
        properties = _catalog_faction_properties("goblin")
        personality = self._personality_for(entity_id, Faction.MONSTER_HORDE, properties)
        return with_home_given(self._gifted(species_builder(entity_id, "goblin", "EntityGenerator.spawn_goblin")
            .location(*self.free_spawn_position(pos, state))
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, evolution_level=evolution_level, properties=properties, occupation="goblin", personality=personality)
            .navigation(home_position=pos)
            .combat(hp=int(base_hp), max_hp=int(base_hp), atk=base_atk, def_stat=base_def, readiness=100.0, action_style=get_action_style_for_bravery(personality.bravery))
            .inventory(gold=int(base_gold))
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina, readiness_gain, graze_rule, attack_numbers)
            .build()), tick)
