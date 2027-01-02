"""`names.json` of the opt-in `export-runtime --names` (`TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES`; ADR D26): aliases, English names, safety classes and fallbacks from the loaded registry.

Pure: no file, clock or path access. The record and the name -> key rule it serves are in `contracts/names.py`.
"""

from __future__ import annotations

from visual_assets.store.catalog.registry import Registry
from visual_assets.store.contracts import canonical_json
from visual_assets.store.contracts.names import RuntimeNameEntry, RuntimeNames


def runtime_names_bytes(registry: Registry, *, catalog_id: str, release_id: str) -> bytes:
    """The bytes of `names.json`: one entry per registry key, whether or not the release has a picture for it."""
    aliases: dict[str, list[str]] = {key: [] for key in registry.keys}
    for alias, target in registry.aliases.items():
        aliases[target].append(alias)
    entries = tuple(
        RuntimeNameEntry(
            visual_key=key, aliases=tuple(sorted(aliases[key])), label=definition.label,
            safety_class=definition.safety_class, fallback=definition.fallback,
        )
        for key, definition in sorted(registry.keys.items())
    )
    manifest = RuntimeNames(
        record_type="runtime_names", schema_version=1, catalog_id=catalog_id, release_id=release_id,
        registry_hash=registry.file_hash, entries=entries,
    )
    return canonical_json(manifest)
