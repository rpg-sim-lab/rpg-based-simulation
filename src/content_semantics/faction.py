# Compliance IDs: WORLD-SEM-001, WORLD-SEM-002
from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING, Any
from src.core.enums import Faction
from src.content.repository import CatalogRepository
from src.content_semantics.defaults import DefaultSemanticsService
from src.entities.identity_resolver import EntityIdentityResolver, IdentityResolutionError

if TYPE_CHECKING:
    from src.content_semantics.relation import RelationContext

logger = logging.getLogger(__name__)


# Process-level singleton — valid performance optimization for the hot path.
# Use configure_faction_semantics_service() to pre-install a custom repo (e.g. in tests).
# Use reset_faction_semantics_service() to clear the cache in test teardown.
_semantics_service_cache: Optional[FactionSemanticsService] = None


def get_faction_semantics_service() -> FactionSemanticsService:
    global _semantics_service_cache
    if _semantics_service_cache is None:
        from src.content.paths import ContentPathConfig
        repo = CatalogRepository(ContentPathConfig().content_root)
        repo.load_all()
        _semantics_service_cache = FactionSemanticsService(repo)
    return _semantics_service_cache


def configure_faction_semantics_service(repo: CatalogRepository) -> None:
    """Install a pre-built service into the singleton cache. For test setup and app boot."""
    global _semantics_service_cache
    _semantics_service_cache = FactionSemanticsService(repo)


def reset_faction_semantics_service() -> None:
    """Clear the singleton cache. For test teardown."""
    global _semantics_service_cache
    _semantics_service_cache = None

def get_faction_id_str(entity: Any) -> str:
    """Retrieves the dynamic faction ID string of an entity, falling back to enum name."""
    if hasattr(entity, "identity") and hasattr(entity.identity, "properties"):
        faction_id = entity.identity.properties.get("faction_id")
        if faction_id:
            return faction_id
    if hasattr(entity, "identity") and hasattr(entity.identity, "faction"):
        faction_val = entity.identity.faction
        if isinstance(faction_val, str):
            return faction_val.lower()
        try:
            if isinstance(faction_val, int):
                f_enum = Faction(faction_val)
            else:
                f_enum = faction_val
            return f_enum.name.lower()
        except (ValueError, TypeError, AttributeError):
            pass
    return "neutral"

def are_entities_hostile(source: Any, target: Any, context: Any) -> bool:
    """Catalog-driven hostility between two entities for the given ``RelationContext``.

    The single home for the "resolve both faction ids, then ask the catalog" test, so that engagement
    legality and goal scoring read one catalog verdict between peoples (a wild creature gets none: divergence 2.341) (TCK-20261002-GOAL-WINNER-CONSUMPTION-DISCARDS-DECIDED-OBJECTIVE-KIND).
    Faction ids come from ``EntityIdentityResolver`` with ``get_faction_id_str`` as the
    ``IdentityResolutionError`` fallback. The caller owns the context (distance, combat_engaged).
    """
    return get_faction_semantics_service().is_hostile_compat(
        _resolve_faction_id(source), _resolve_faction_id(target), context
    )


def are_entities_allied(source: Any, target: Any) -> bool:
    """Same resolved catalog faction. Not the complement of hostility: a neutral is neither ally nor enemy."""
    return _resolve_faction_id(source) == _resolve_faction_id(target)


def _resolve_faction_id(entity: Any) -> str:
    try:
        return EntityIdentityResolver().resolve(entity).faction_id
    except IdentityResolutionError:
        return get_faction_id_str(entity)


class FactionSemanticsService:
    """
    Code-based interpretation of Faction catalog definition meaning.
    Performs hostiles, protections, and legacy bucket mapping queries.
    """

    def __init__(self, repo: CatalogRepository):
        self.repo = repo
        self._relation_service: Optional[Any] = None

    def _projection_service(self) -> Any:
        """One reused ``RelationProjectionService`` (its lookup indexes are built once, not per pair)."""
        if self._relation_service is None:
            from src.content_semantics.relation import RelationProjectionService

            self._relation_service = RelationProjectionService(self.repo)
        return self._relation_service

    def relationship(self, source_faction_id: str, target_faction_id: str) -> Optional[Any]:
        """The catalog's relationship row from the source faction to the target faction, or None."""
        return self._projection_service().lookup.relationship(source_faction_id, target_faction_id)

    def get_legacy_faction_bucket(self, faction_id: str) -> Faction:
        """Translates a dynamic catalog faction ID to a legacy Faction enum."""
        defn = self.repo.get_faction(faction_id)
        if not defn:
            # Predictable fallback matching legacy string-to-enum mappers
            f = faction_id.upper()
            if "HERO" in f or "GUILD" in f or "VILLAGE" in f:
                return Faction.HERO_GUILD
            elif "MONSTER" in f or "HORDE" in f or "HOSTILE" in f:
                return Faction.MONSTER_HORDE
            elif "COUNCIL" in f or "TOWN" in f:
                return Faction.TOWN_COUNCIL
            return Faction.NEUTRAL
        
        # Parse legacy bucket string to enum
        try:
            return Faction[defn.legacy_engine_bucket]
        except KeyError:
            return Faction.NEUTRAL

    def declared_holder(self, region_id: str) -> Optional[str]:
        """The ``controlling_faction`` of the region's content row, or None when there is no row or no value."""
        declared = self.repo.get_region(region_id)
        return (declared.controlling_faction or None) if declared is not None else None

    def region_holder(self, region_id: str, is_town: bool) -> str:
        """The catalog faction that holds a region at build (towns only) and after a liberation: a town's declared ``controlling_faction``, else
        the default town owner. A region with no town never returns to its declared owner, which may be the very faction it was liberated from.

        Raises ValueError for a town whose owner reads as an invader once stored as its bucket: the influence law clears an invader's ownership at
        high influence, where a town starts, so the town would keep changing hands. A storage limit until M2's typed owner, not a rule of the world:
        an orc town is refused because orc_clan is stored as MONSTER_HORDE."""
        holder = self.declared_holder(region_id) if is_town else None
        if not holder:
            holder = DefaultSemanticsService(self.repo).get_default_town_owner()
        stored_as = self.get_legacy_faction_bucket(holder).name.lower()
        if self.is_invader(holder) or self.is_invader(stored_as):
            raise ValueError(
                f"region '{region_id}' cannot be held by '{holder}': a region stores its owner as '{stored_as}', which the influence law clears as an "
                "invader's. This is a limit of how the owner is stored until regions hold a typed owner (M2), not a rule of the world")
        return holder

    def region_holder_bucket(self, region_id: str, is_town: bool) -> Faction:
        """``region_holder`` as the legacy bucket ``RegionState.owner_faction_id`` stores."""
        return self.get_legacy_faction_bucket(self.region_holder(region_id, is_town))

    def get_alignment_bucket(self, faction_id: str) -> str:
        """Returns the alignment category bucket (e.g. defender, invader, neutral)."""
        defn = self.repo.get_faction(faction_id)
        if defn:
            return defn.alignment_bucket
        # Fallback to legacy bucket alignment
        legacy = self.get_legacy_faction_bucket(faction_id)
        from src.core.enums import Faction
        if legacy in (Faction.HERO_GUILD, Faction.TOWN_COUNCIL):
            return "defender"
        elif legacy == Faction.MONSTER_HORDE:
            return "invader"
        return "neutral"

    def get_influence_role(self, faction_id: str) -> str:
        """Returns the influence role configuration."""
        defn = self.repo.get_faction(faction_id)
        return defn.influence_role if defn else "non_combatant"

    def get_hazard_immunities(self, faction_id: str) -> frozenset[str]:
        """Returns the set of hazard_kind values this faction's members endure without harm."""
        defn = self.repo.get_faction(faction_id)
        return frozenset(defn.hazard_immunities) if defn else frozenset()

    def is_hostile(self, faction_a: str, faction_b: str) -> bool:
        """
        Determines if two factions are actively hostile.
        Uses relationship groups and alignment buckets.
        """
        if faction_a == faction_b:
            return False

        defn_a = self.repo.get_faction(faction_a)
        defn_b = self.repo.get_faction(faction_b)

        if not defn_a or not defn_b:
            # Fallback legacy bucket hostility logic
            bucket_a = self.get_legacy_faction_bucket(faction_a)
            bucket_b = self.get_legacy_faction_bucket(faction_b)
            if bucket_a == Faction.MONSTER_HORDE or bucket_b == Faction.MONSTER_HORDE:
                return bucket_a != bucket_b
            return False

        # Hostility Law: Defenders are hostile to Invaders, Invaders hostile to all non-invaders
        align_a = defn_a.alignment_bucket
        align_b = defn_b.alignment_bucket

        if align_a == "invader" or align_b == "invader":
            return align_a != align_b

        return False

    def is_protector(self, faction_id: str) -> bool:
        return self.get_alignment_bucket(faction_id) == "defender"

    def is_invader(self, faction_id: str) -> bool:
        return self.get_alignment_bucket(faction_id) == "invader"

    def is_neutral(self, faction_id: str) -> bool:
        return self.get_alignment_bucket(faction_id) == "neutral"

    def is_hostile_compat(
        self,
        source: str,
        target: str,
        context: Optional[RelationContext] = None,
    ) -> bool:
        """
        Wrapper that attempts clean perspective/relationship projection first,
        falling back to legacy bucket-based semantics and logging fallback usage.
        """
        projection_service = self._projection_service()
        lookup = projection_service.lookup

        # Check if source faction has perspective OR if there's a relationship definition
        if not lookup.has_perspective(source) and lookup.relationship(source, target) is None:
            logger.debug(
                "Falling back to legacy hostility semantics for %s -> %s (missing clean relationship/perspective data)",
                source,
                target,
            )
            return self.is_hostile(source, target)

        perspective_id = lookup.perspective_id_for_faction(source)

        proj = projection_service.project_relation(perspective_id, source, target, context)

        if proj.label == "enemy":
            return True
        elif proj.label == "threat":
            if context:
                return bool(context.combat_engaged or (context.distance is not None and context.distance <= 5.0))
            return False
        elif proj.label == "intruder":
            if context:
                return bool(context.intruding or context.combat_engaged)
            return False

        return False
