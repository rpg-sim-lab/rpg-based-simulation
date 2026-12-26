"""How strong one of a body's drives is, read from its drive profile."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.common_knowledge_seed import warmed_catalog
from src.content.profile_lookups import drive_level

if TYPE_CHECKING:
    from src.core.state import EntityState


def drive_of(body: "EntityState", name: str) -> float:
    """The body's drive ``name`` (0 to 1), from its drive profile: the one it carries (births and the spawner write it), else its archetype's (a compiled body carries only the archetype)."""
    catalog = warmed_catalog()
    properties = body.identity.properties or {}
    profile_id = properties.get("drive_profile_id")
    if not profile_id:
        archetype = catalog.entity_archetypes.get(properties.get("archetype_id") or "")
        profile_id = getattr(archetype, "drive_profile", None)
    profile = catalog.drive_profiles.get(profile_id) if profile_id else None
    return drive_level(profile.drives.get(name)) if profile is not None else 0.0
