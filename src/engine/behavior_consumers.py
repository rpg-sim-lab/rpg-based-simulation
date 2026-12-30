"""
Singleton accessors for PerceptionGate and MotivationPressureResolver.

Provides lazy-initialised module singletons for use in the tactical engine.
Configurable for tests via configure_behavior_consumers / reset_behavior_consumers.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from src.content.common_knowledge_seed import install_warm_catalog_provider
from src.content.decision_settings import DECISION_SETTINGS_ID, decision_settings
from src.content.guild_affinity import GUILD_SETTINGS_ID, guild_settings
from src.core.species import species_of
from src.engine.engagement_hold import (
    ENGAGEMENT_SETTINGS_ID,
    closing_recent_ticks,
    engagement_hold_ticks,
)
from src.engine.graze import check_graze_conditions
from src.engine.perception_signals import emitted_signals

_perception_gate = None
_pressure_resolver = None
_catalog = None


def configure_behavior_consumers(catalog: Any) -> None:
    """Install a pre-loaded catalog (the kernel's content warmup, tests, custom environments).

    A catalog that fails a check raises and is not installed: the one installed before, or none, stays.
    A kernel installs its catalog when it is built, so a refusal stops the kernel from being built."""
    global _catalog, _perception_gate, _pressure_resolver
    from src.world.perception.gate import PerceptionGate
    from src.world.motivation.pressure_resolver import MotivationPressureResolver
    gate = PerceptionGate(catalog)
    resolver = MotivationPressureResolver(catalog)
    _validate_engagement_hold(catalog)
    _validate_guild_settings(catalog)
    _validate_decision_settings(catalog)
    if getattr(catalog, "blow_settings", None):  # a test fixture catalog with no record is not refused here: the accessor refuses when the numbers are read
        check_graze_conditions(catalog)
    _catalog, _perception_gate, _pressure_resolver = catalog, gate, resolver


def _validate_engagement_hold(catalog: Any) -> None:
    """Check, when a catalog is installed, of the engagement hold against the attack-interval constants (PERC-02b): a catalog that carries the record with a value that is too short is refused here, naming the
    constants; `closing_recent_ticks` is read the same way, so a missing or sub-1 value is refused here too. A catalog with no engagement record (a test fixture catalog) is not refused here: the accessor refuses when the hold is read."""
    if getattr(catalog, "engagement_settings", {}).get(ENGAGEMENT_SETTINGS_ID) is not None:
        engagement_hold_ticks(catalog)
        closing_recent_ticks(catalog)


def _validate_guild_settings(catalog: Any) -> None:
    """Check, when a catalog is installed, that the guild join is above the guild visit: a catalog that carries the record with a bad pair is refused here. One with no guild record (a test fixture catalog) is not: the accessor refuses when a value is read."""
    if getattr(catalog, "guild_settings", {}).get(GUILD_SETTINGS_ID) is not None:
        guild_settings(catalog)


def _validate_decision_settings(catalog: Any) -> None:
    """Check, when a catalog is installed, the scored brain's numbers: a catalog that carries a record breaking a design check is refused here, not in the middle of the first tick. One with no record (a test fixture catalog) is not: the accessor refuses when the rules are read."""
    if getattr(catalog, "decision_settings", {}).get(DECISION_SETTINGS_ID) is not None:
        decision_settings(catalog)


def reset_behavior_consumers() -> None:
    """Reset singletons (for test isolation)."""
    global _catalog, _perception_gate, _pressure_resolver
    _catalog = _perception_gate = _pressure_resolver = None


def get_perception_gate():
    """Return the module-level PerceptionGate, auto-initialising if needed."""
    global _perception_gate
    if _perception_gate is None:
        _auto_init()
    return _perception_gate


def get_pressure_resolver():
    """Return the module-level MotivationPressureResolver, auto-initialising if needed."""
    global _pressure_resolver
    if _pressure_resolver is None:
        _auto_init()
    return _pressure_resolver


def get_cognition_profile_definition(profile_id: str):
    """Return the named CognitionProfileDefinition via the warmed catalog singleton."""
    global _catalog
    if _catalog is None:
        _auto_init()
    return _catalog.get_cognition_profile(profile_id)


def get_kind_properties(species_id: Optional[str]) -> Tuple[Any, Any]:
    """(SpeciesDefinition, BodyModelDefinition) of a species via the warmed catalog singleton; (None, None) when undeclared."""
    catalog = _seeding_catalog()
    species = catalog.get_species(species_id) if species_id else None
    return species, (catalog.get_body_model(species.body_model) if species else None)


def get_catalog() -> Any:
    """The warmed catalog singleton (auto-initialising), for readers that need more than one definition of it."""
    return _seeding_catalog()


def get_role_definition(role_id: str):
    """Return the named RoleDefinition via the warmed catalog singleton."""
    global _catalog
    if _catalog is None:
        _auto_init()
    return _catalog.get_role(role_id)


def _auto_init() -> None:
    """Load default catalog and initialise consumers."""
    from src.content.repository import CatalogRepository
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    configure_behavior_consumers(catalog)


def get_entity_signals(entity: Any, tick: Optional[int] = None) -> Dict[str, str]:
    """The signals `entity` gives off for perception checks (PERC-02: they follow the body; see ``src.world.perception.signals.emitted_signals``)."""
    _, body = get_kind_properties(species_of(entity))
    return emitted_signals(entity, body, tick, get_perception_gate().settings.size_visibility)


def _seeding_catalog() -> Any:
    """The warmed catalog, auto-initialising if needed, for KNOW-04's seeding (``src.content.common_knowledge_seed``)."""
    if _catalog is None:
        _auto_init()
    return _catalog


install_warm_catalog_provider(_seeding_catalog)
