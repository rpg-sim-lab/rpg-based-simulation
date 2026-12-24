from __future__ import annotations

import os
import json
import logging
from pathlib import Path
from dataclasses import dataclass, fields
from typing import List, Dict, Any, Optional
from src.core.diagnostic import TraceEvent

logger = logging.getLogger(__name__)


def _set_member_sort_key(member: Any) -> tuple[int, Any]:
    """Total, type-stable order for the JSON-clean members of one set: numbers first by value (a bool as 0 or 1), then every other member, NaN included, by
    its compact JSON text (NaN compares unequal to everything, so it cannot be sorted by value)."""
    if isinstance(member, (int, float)) and member == member:
        return (0, member)
    return (1, json.dumps(member, sort_keys=True, separators=(",", ":")))


def _in_written_order(source: Any, cleaned: List[Any]) -> List[Any]:
    """The cleaned members of `source` in the order they are written: a list or tuple keeps its own order; a set or frozenset is sorted by
    `_set_member_sort_key`, since the iteration order of a set of strings follows PYTHONHASHSEED."""
    if isinstance(source, (set, frozenset)):
        return sorted(cleaned, key=_set_member_sort_key)
    return cleaned


@dataclass(frozen=True)
class SinkMetrics:
    """Operational metrics for the persistence sink."""
    bytes_written: int = 0
    chunks_persisted: int = 0
    quota_used_bytes: int = 0
    last_write_ms: float = 0.0


class ReplaySink:
    """
    Persistence adapter for simulation replay data.
    M6 Law: Replay IO must be structured, compact, and non-authoritative.
    Note: Falling back to compacted JSON due to environment constraints.
    """

    def __init__(self, run_dir: Path):
        self._run_dir = run_dir
        self._run_dir.mkdir(parents=True, exist_ok=True)
        self._metrics = SinkMetrics()

    def _clean_for_json(self, obj: Any) -> Any:
        """Deeply convert for JSON compatibility, ensuring all keys are strings."""
        from dataclasses import is_dataclass, fields
        from collections.abc import Mapping
        from enum import Enum
        from uuid import UUID
        from pathlib import Path
        
        if isinstance(obj, (str, int, float, bool, type(None))):
            return obj
        if isinstance(obj, Enum):
            return obj.name
        if isinstance(obj, (UUID, Path)):
            return str(obj)
        if isinstance(obj, Mapping):
            return {str(k): self._clean_for_json(v) for k, v in obj.items() if not str(k).startswith('_')}
        if isinstance(obj, (list, tuple, set, frozenset)):
            return _in_written_order(obj, [self._clean_for_json(x) for x in obj])
        if is_dataclass(obj):
            d = {f.name: getattr(obj, f.name) for f in fields(obj) if not f.name.startswith('_')}
            return self._clean_for_json(d)
        if hasattr(obj, '__dict__'):
            d = {k: v for k, v in obj.__dict__.items() if not k.startswith('_')}
            return self._clean_for_json(d)
        return str(obj)

    def persist_chunk(self, chunk_id: int, events: List[TraceEvent]) -> bool:
        """
        Write a batch of events to a durable chunk file.
        Using compact JSON for portability in this environment.
        """
        try:
            filename = f"chunk_{chunk_id:04d}.json"
            filepath = self._run_dir / filename
            
            # Serialize events to compact JSON (no whitespace)
            # M6 Law: Sanitize for environment-specific JSON constraints
            clean_data = [self._clean_for_json(e) for e in events]
            
            json_data = json.dumps(clean_data, separators=(',', ':'))
            encoded_data = json_data.encode('utf-8')
            
            with open(filepath, "wb") as f:
                f.write(encoded_data)
            
            # Update metrics
            self._metrics = SinkMetrics(
                bytes_written=self._metrics.bytes_written + len(encoded_data),
                chunks_persisted=self._metrics.chunks_persisted + 1,
                quota_used_bytes=self._metrics.quota_used_bytes + len(encoded_data)
            )
            return True
            
        except Exception as e:
            # M6 Law: Non-authoritative fallback
            logger.error(f"Persist chunk failed: {e}", exc_info=True)
            return False

    def write_manifest(self, manifest_data: Dict[str, Any]) -> bool:
        """
        Write the run metadata index atomically.
        M7 Law: Write to temp then rename to ensure integrity.
        """
        try:
            manifest_path = self._run_dir / "manifest.json"
            temp_path = self._run_dir / "manifest.json.tmp"
            
            with open(temp_path, "w") as f:
                json.dump(manifest_data, f, indent=2)
            
            # Atomic rename (POSIX property)
            os.replace(temp_path, manifest_path)
            return True
        except Exception:
            return False

    def check_quota(self, max_bytes: int) -> bool:
        """
        Simulated quota check.
        M6 Law: Replay must be pressure-aware.
        """
        return self._metrics.quota_used_bytes < max_bytes

    @property
    def metrics(self) -> SinkMetrics:
        return self._metrics
