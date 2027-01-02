"""The names by which a client finds a picture (`TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES`; ADR D26).

A client builds a key from a recorded name by the rule in `docs/assets/store_contract.md` ("V2 terrain names and the name -> key rule"): the family's prefix plus the name in
lower case with spaces and hyphens turned into underscores; then the key, then an alias of it, then the fallback. This file carries what the rule needs from the registry and the
runtime manifest does not: EVERY registry key (also one without a picture in the release) with its aliases, its English name, its safety class and its fallback.
Whether a picture exists is the manifest's statement, not this file's.
"""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import model_serializer, model_validator

from visual_assets.store import config
from visual_assets.store.contracts.base import BoundedText, StoreRecord, drop_absent
from visual_assets.store.contracts.definitions import Fallback, SafetyClass
from visual_assets.store.identities import CatalogId, FileHash, ReleaseId, VisualKey


class RuntimeNameEntry(StoreRecord):
    visual_key: VisualKey
    aliases: tuple[VisualKey, ...]  # the alias names that lead to this key, sorted; may be empty
    label: BoundedText | None = None  # the English name, only when the registry has one
    safety_class: SafetyClass | None = None
    fallback: Fallback | None = None  # what to show when the manifest has no picture for the key

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler):  # type: ignore[no-untyped-def]
        return drop_absent(handler(self), "label", "safety_class", "fallback")


class RuntimeNames(StoreRecord):
    """The opt-in `export-runtime --names` file; no flag, no file."""

    size_bound: ClassVar[str] = "MAX_REGISTRY_BYTES"  # it holds a part of the registry

    record_type: Literal["runtime_names"]
    schema_version: Literal[1]
    catalog_id: CatalogId
    release_id: ReleaseId
    registry_hash: FileHash
    entries: tuple[RuntimeNameEntry, ...]  # one per registry key, sorted by key

    @model_validator(mode="after")
    def _unambiguous(self) -> RuntimeNames:
        keys = [e.visual_key for e in self.entries]
        if len(set(keys)) != len(keys):
            raise ValueError("name entries must have unique visual keys")
        if keys != sorted(keys):
            raise ValueError("name entries must be sorted by visual key")
        if len(keys) > config.MAX_VISUAL_KEYS:
            raise ValueError(f"more than {config.MAX_VISUAL_KEYS} entries")
        aliases: list[str] = []
        for entry in self.entries:
            if list(entry.aliases) != sorted(entry.aliases):
                raise ValueError("a key's aliases must be sorted")
            aliases.extend(entry.aliases)
        if len(set(aliases)) != len(aliases):
            raise ValueError("an alias leads to exactly one key")
        if set(aliases) & set(keys):
            raise ValueError("an alias may not also be a key")
        if len(aliases) > config.MAX_ALIASES:
            raise ValueError(f"more than {config.MAX_ALIASES} aliases")
        return self
