"""Load and validate the kit config; the hash of its bytes goes into the report header."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Tuple

import yaml

DEFAULT_CONFIG = Path(__file__).with_name("default.yaml")
KNOWN_STAGES = ("static", "cells", "tests", "simq")


class ConfigError(ValueError):
    """The config is not valid; the message names the key."""


@dataclass(frozen=True)
class Timing:
    seeds: Tuple[int, ...]
    ticks: int
    repeats: int


@dataclass(frozen=True)
class Config:
    stages: Tuple[str, ...]
    worlds: Tuple[str, ...]
    seeds: Tuple[int, ...]
    ticks: int
    timing: Timing
    anchor_sample: Tuple[str, ...]
    sha256: str


def _ints(value: Any, key: str) -> Tuple[int, ...]:
    if not isinstance(value, list) or not value or any(isinstance(v, bool) or not isinstance(v, int) for v in value):
        raise ConfigError(f"{key}: must be a non-empty list of integers")
    if len(set(value)) != len(value):
        raise ConfigError(f"{key}: duplicate entries")
    return tuple(value)


def _positive(value: Any, key: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(f"{key}: must be a positive integer")
    return value


def _strings(value: Any, key: str, allow_empty: bool = False) -> Tuple[str, ...]:
    if not isinstance(value, list) or (not value and not allow_empty) or any(not isinstance(v, str) or not v.strip() for v in value):
        raise ConfigError(f"{key}: must be a {'' if allow_empty else 'non-empty '}list of non-empty strings")
    if len(set(value)) != len(value):
        raise ConfigError(f"{key}: duplicate entries")
    return tuple(value)


def parse(text: str) -> Config:
    raw: Any = yaml.safe_load(text)
    if not isinstance(raw, dict):
        raise ConfigError("the config must be a mapping")
    unknown = sorted(set(raw) - {"version", "stages", "cells", "anchor_sample"})
    if unknown:
        raise ConfigError(f"unknown key(s): {', '.join(unknown)}")
    if raw.get("version") != 1:
        raise ConfigError("version: must be 1")
    stages = _strings(raw.get("stages"), "stages")
    bad = [s for s in stages if s not in KNOWN_STAGES]
    if bad:
        raise ConfigError(f"stages: unknown stage(s) {', '.join(bad)}; known: {', '.join(KNOWN_STAGES)}")
    cells = raw.get("cells")
    if not isinstance(cells, dict):
        raise ConfigError("cells: must be a mapping")
    extra = sorted(set(cells) - {"worlds", "seeds", "ticks", "timing"})
    if extra:
        raise ConfigError(f"cells: unknown key(s): {', '.join(extra)}")
    timing = cells.get("timing")
    if not isinstance(timing, dict) or set(timing) != {"seeds", "ticks", "repeats"}:
        raise ConfigError("cells.timing: must be a mapping of seeds, ticks and repeats")
    return Config(
        stages=stages,
        worlds=_strings(cells.get("worlds"), "cells.worlds"),
        seeds=_ints(cells.get("seeds"), "cells.seeds"),
        ticks=_positive(cells.get("ticks"), "cells.ticks"),
        timing=Timing(_ints(timing["seeds"], "cells.timing.seeds"), _positive(timing["ticks"], "cells.timing.ticks"), _positive(timing["repeats"], "cells.timing.repeats")),
        anchor_sample=_strings(raw.get("anchor_sample", []), "anchor_sample", allow_empty=True),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def load(path: Path = DEFAULT_CONFIG) -> Config:
    return parse(path.read_text(encoding="utf-8"))
