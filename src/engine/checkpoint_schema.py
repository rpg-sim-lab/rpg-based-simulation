# Compliance IDs: INFRA-215
"""The schema fingerprint of a scenario checkpoint (TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION).

``save`` records, in the JSON header, ``{"<module>.<qualname>": [ordered field names]}`` for every dataclass the payload contains, taken from the pickler itself so it covers the
records actually written. ``restore`` compares it with the current classes BEFORE unpickling (``load_payload``): a slotted dataclass unpickles positionally, so an insert, reorder, rename or
removal would silently shift values. Accepted are only an append named in ``FIELD_RULES`` (``record`` + ``field``), a rename a row declares (``replaces``), and a removal
named in ``REMOVED_FIELDS`` or ``REMOVED_CLASSES``, whose saved values are dropped; ``fill_missing_fields`` then fills or converts an appended field.
Not detected: enum member renames, changed field types or defaults, a field that keeps its name but changes meaning.
"""
from __future__ import annotations

import dataclasses
import importlib
import io
import json
import pickle
import struct
from typing import Any, BinaryIO, Dict, FrozenSet, List, Optional, Tuple

from src.engine.checkpoint_fields import FIELD_RULES, FieldRule

# Fields and classes that no longer exist. A checkpoint that holds them still loads: their values are dropped. Anything not named here stays refused.
# Pure removals only: a removed field whose value must live on in another field (the per-person card) needs a converter in ``set_state``, added with that change.
REMOVED_FIELDS: Dict[str, Tuple[str, ...]] = {
    "src.core.state.StaminaComponent": ("exhaustion_threshold", "exhaustion_penalty"),
    "src.core.cognition.CognitionModel": ("role_model",),
    "src.core.cognition.SubjectiveModel": ("time", "risk", "perception"),
    "src.core.cognition.MemoryModel": ("causal", "experience", "social", "habit"),
    "src.core.cognition.SpatialMemory": ("visited_regions", "known_resource_sites", "safe_routes", "dangerous_routes", "failed_search_locations", "home_base"),
    "src.core.cognition.MotivationModel": ("ambition", "moral"),
    "src.core.cognition.RelationshipModel": ("private_trust", "known_partners", "betrayal_records"),
    "src.domains.adventure.schema.AdventureRouteOption": ("memory_adjustment",),
    "src.core.strategic.StrategicComponent": ("candidate_zones", "hypotheses"),
    "src.core.strategic.CognitionProfile": ("max_candidate_zones", "max_hypotheses", "reserved_detour_depth"),
    "src.core.strategic.MarriageState": ("married_tick",),
    "src.core.strategic.SourceTrustEntry": ("last_outcome",),
    "src.core.update_models.strategic.StrategicUpdate": ("candidate_zones_add_or_update", "candidate_zones_remove", "hypotheses_add_or_update", "hypotheses_remove"),
    "src.core.models.social.SocialComponent": ("debt_history", "fear_history", "salience_history", "place_attachment", "betrayal_records"),
    "src.core.update_models.social.SocialUpdate": ("debt_delta", "fear_delta", "salience_delta", "betrayal_records_add", "place_attachment_delta"),
}
REMOVED_CLASSES: FrozenSet[str] = frozenset({f"src.core.cognition.{name}" for name in (
    "CausalMemory", "CausalMemoryEntry", "CooldownEntry", "DeadlineEntry", "DelayRiskEntry", "RegionVisitMemory", "ResourceSiteMemory", "RoleModelBundle", "StalenessEntry", "TemporalModel",
    "AmbitionProfile", "ExperienceMemory", "FailedSearchMemory", "MoralPreferenceProfile", "PartnerMemory", "RiskModel", "RouteMemory", "SocialMemory", "TrustEntry",
    "HabitMemory", "IgnoredSignal", "PerceivedEntity", "PerceivedOpportunity", "PerceivedResource", "PerceivedService", "PerceivedThreat", "PerceptionModel",
)} | {"src.core.models.social.BetrayalRecord", "src.core.strategic.CandidateZone", "src.core.strategic.HypothesisState"})


class CheckpointSchemaError(ValueError):
    """A checkpoint is refused before unpickling. A ValueError, so the restore route answers 400; ``to_detail`` is that response's shaped detail."""
    reason = "mismatch"

    def __init__(self, message: str, classes: Optional[List[Dict[str, Any]]] = None) -> None:
        super().__init__(message)
        self.classes = list(classes or [])

    def to_detail(self) -> Dict[str, Any]:
        """The shaped 400 body of the restore route."""
        return {"error": "checkpoint_schema", "reason": self.reason, "message": str(self), "classes": self.classes}


class CheckpointHeaderError(CheckpointSchemaError):
    """The header cannot be read: too short, a length past the end of the file, bad UTF-8 or JSON, or not an object with ``tick`` and ``spec_id``."""
    reason = "header"


class CheckpointSchemaMissingError(CheckpointSchemaError):
    """No fingerprint in the header (a checkpoint from before it existed): refused, since only the payload could be judged and that needs ``pickle.loads``."""
    reason = "missing"


class CheckpointSchemaMismatchError(CheckpointSchemaError):
    """A record's saved fields are not the current fields, or are an append that no FIELD_RULES row fills."""
    reason = "mismatch"


class _SchemaPickler(pickle.Pickler):
    def __init__(self, file: BinaryIO, **kw: Any) -> None:
        super().__init__(file, **kw)
        self.schema: Dict[str, List[str]] = {}

    def reducer_override(self, obj: Any) -> Any:
        cls = type(obj)
        if dataclasses.is_dataclass(cls) and not isinstance(obj, type):
            self.schema.setdefault(class_key(cls), [f.name for f in dataclasses.fields(cls)])
        return NotImplemented


class _Discarded:
    """Stands in for a removed class while an old checkpoint is read; the field that held it is dropped."""

    def __new__(cls, *args: Any, **kwargs: Any) -> "_Discarded":
        return object.__new__(cls)

    def __init__(self, *args: Any, **kwargs: Any) -> None: ...

    def __setstate__(self, state: Any) -> None: ...


def _reader_of(cls: type, saved: List[str], removed: Tuple[str, ...]) -> type:
    """A subclass that fills ``cls`` by the SAVED field order without the removed names, then becomes a plain ``cls``."""
    def set_state(self: Any, values: Any) -> None:
        if not isinstance(values, list):  # only a frozen, slotted dataclass saves its fields as a plain list
            raise CheckpointSchemaError(f"checkpoint refused: {cls.__qualname__} lost fields, but its saved values are not a field list")
        for name, value in zip(saved, values, strict=True):
            if name not in removed:
                object.__setattr__(self, name, value)
        object.__setattr__(self, "__class__", cls)

    return type(cls.__name__, (cls,), {"__slots__": (), "__setstate__": set_state})


class _Unpickler(pickle.Unpickler):
    def __init__(self, file: BinaryIO, schema: Dict[str, List[str]]) -> None:
        super().__init__(file)
        self._schema = schema
        self._readers: Dict[str, type] = {}

    def find_class(self, module: str, name: str) -> Any:
        key = f"{module}.{name}"
        if key in REMOVED_CLASSES:
            return _Discarded
        cls = super().find_class(module, name)
        removed = REMOVED_FIELDS.get(key)
        if removed is None or key not in self._schema:
            return cls
        saved = _renamed(cls, self._schema[key], FIELD_RULES)
        if not set(removed) & set(saved):
            return cls
        if key not in self._readers:
            self._readers[key] = _reader_of(cls, saved, removed)
        return self._readers[key]


def load_payload(payload: bytes, schema: Dict[str, List[str]]) -> Any:
    """The state of a checkpoint whose ``schema`` passed ``check_schema``. The entities' cached dicts are reset: a saved one may hold keys that are gone.
    The reset covers bodies only: components, groups and guilds have a ``_canonical_cache`` too, and a removal inside such a record must reset its cache as well."""
    state = _Unpickler(io.BytesIO(payload), schema).load()
    for entity in state.entities.values():
        object.__setattr__(entity, "_canonical_cache", None)
        object.__setattr__(entity, "_readonly_cache", None)
    return state


def class_key(cls: type) -> str:
    """The fingerprint key of a dataclass."""
    return f"{cls.__module__}.{cls.__qualname__}"


def dump_with_schema(state: Any) -> Tuple[bytes, Dict[str, List[str]]]:
    """The payload (byte-identical to ``pickle.dumps(state, protocol=HIGHEST_PROTOCOL)``) and the fingerprint of the dataclasses written into it."""
    buf = io.BytesIO()
    pickler = _SchemaPickler(buf, protocol=pickle.HIGHEST_PROTOCOL)
    pickler.dump(state)
    return buf.getvalue(), pickler.schema


def read_header(f: BinaryIO) -> Dict[str, Any]:
    """The checkpoint header, validated; raises CheckpointHeaderError when it cannot be read."""
    raw = f.read(4)
    if len(raw) < 4:
        raise CheckpointHeaderError("checkpoint header unreadable: the file is shorter than its 4-byte length prefix")
    (length,) = struct.unpack("<I", raw)
    body = f.read(length)
    if len(body) < length:
        raise CheckpointHeaderError(f"checkpoint header unreadable: it declares {length} bytes but the file holds {len(body)}")
    try:
        header = json.loads(body.decode("utf-8"))
    except ValueError as e:  # UnicodeDecodeError and JSONDecodeError are both ValueErrors
        raise CheckpointHeaderError(f"checkpoint header unreadable: not UTF-8 JSON ({e})") from e
    if not isinstance(header, dict) or "tick" not in header or "spec_id" not in header:
        raise CheckpointHeaderError("checkpoint header unreadable: not a JSON object with 'tick' and 'spec_id'")
    schema = header.get("schema")
    if schema is not None and not (isinstance(schema, dict) and all(isinstance(k, str) and isinstance(v, list) and all(isinstance(n, str) for n in v) for k, v in schema.items())):
        raise CheckpointHeaderError("checkpoint header unreadable: 'schema' is not a mapping of class name to field-name list")
    return header


def _resolve(key: str) -> Optional[type]:
    """The current class named ``key``. Only modules under ``src`` are imported: a header is untrusted until the check passes."""
    parts = key.split(".")
    for i in range(len(parts) - 1, 0, -1):
        module = ".".join(parts[:i])
        if module != "src" and not module.startswith("src."):
            continue
        try:
            obj: Any = importlib.import_module(module)
        except ImportError:
            continue
        for name in parts[i:]:
            obj = getattr(obj, name, None)
        return obj if isinstance(obj, type) and dataclasses.is_dataclass(obj) else None
    return None


def _renamed(cls: type, saved: List[str], rows: List[FieldRule]) -> List[str]:
    """The saved field list with each name a row declares replaced (``replaces``) read as its new name."""
    renames = {r.replaces: r.field for r in rows if r.replaces and r.record == cls.__qualname__}
    return [renames.get(n, n) for n in saved]


def _change(cls: type, old: List[str], rows: List[FieldRule]) -> Optional[str]:
    """How the saved field list ``old`` differs from the current ``cls``, or None when it is accepted (equal, or an append that every row fills)."""
    now = [f.name for f in dataclasses.fields(cls)]
    old = _renamed(cls, old, rows)
    removed = REMOVED_FIELDS.get(class_key(cls), ())
    old = [n for n in old if n not in removed]
    if now == old:
        return None
    if now[: len(old)] == old:
        unfilled = [n for n in now[len(old):] if not any(r.record == cls.__qualname__ and r.field == n for r in rows)]
        return f"appended without a fill rule: {', '.join(unfilled)}" if unfilled else None
    if sorted(now) == sorted(old):
        return "fields reordered"
    gone = [n for n in old if n not in now]
    if not gone:
        return f"fields inserted: {', '.join(n for n in now if n not in old)}"
    return f"fields removed or renamed: {', '.join(gone)}"


def check_schema(saved: Optional[Dict[str, List[str]]], rules: Optional[List[FieldRule]] = None) -> None:
    """Refuse (typed, before any unpickle) unless every saved record is the current record or the current record with a rule-filled tail appended."""
    if saved is None:
        raise CheckpointSchemaMissingError(
            "checkpoint has no schema fingerprint in its header (written before it existed): restore refused; re-create the checkpoint with a current build"
        )
    rows = FIELD_RULES if rules is None else rules
    problems: List[Dict[str, Any]] = []
    for key in sorted(saved.keys() - REMOVED_CLASSES):
        old = saved[key]
        cls = _resolve(key)
        change = "class removed or renamed" if cls is None else _change(cls, old, rows)
        if change is not None:
            current = None if cls is None else [f.name for f in dataclasses.fields(cls)]
            problems.append({"class": key, "change": change, "saved": old, "current": current})
    if problems:
        names = "; ".join(f"{p['class']} ({p['change']})" for p in problems[:5]) + (f" (+{len(problems) - 5} more)" if len(problems) > 5 else "")
        raise CheckpointSchemaMismatchError(f"checkpoint was written by a different build and is refused before unpickling: {names}. Re-create the checkpoint with a current build.", problems)
