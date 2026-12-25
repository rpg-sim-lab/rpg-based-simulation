"""Load and validate the kit config; the hash of its bytes goes into the report header."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Mapping, Tuple

import yaml

DEFAULT_CONFIG = Path(__file__).with_name("default.yaml")
SPY_DIR = Path(__file__).resolve().parents[2] / "rpg_measure" / "behaviour_probes" / "spies"
KNOWN_STAGES = ("static", "cells", "tests", "simq")


class ConfigError(ValueError):
    """The config is not valid; the message names the key."""


@dataclass(frozen=True)
class Timing:
    seeds: Tuple[int, ...]
    ticks: int
    repeats: int


@dataclass(frozen=True)
class TestsConfig:
    """The tests stage: which test directories a touched ``src/`` package selects, and how pytest is called. A reviewed data edit of the config."""

    __test__ = False  # not a pytest class, whatever its name says

    domains: Mapping[str, Tuple[str, ...]]  # src top-level package -> test directories (empty only with a reason in no_tests)
    no_tests: Mapping[str, str]  # src top-level package -> why no test directory belongs to it
    kernel_reached: Tuple[str, ...]  # packages whose change also selects the integration tree
    always: Tuple[str, ...]
    integration: str
    marker: str
    workers: int
    pytest_args: Tuple[str, ...]
    heavy_alone: Tuple[str, ...]
    red_rerun_cap: int
    roots: Tuple[str, ...]  # empty = every selected target; else only targets under one of these roots (one queue job per root)
    generic_stems: Tuple[str, ...] = ()  # file stems too common to name a module by (``schema``): only the dotted path or the file path names such a module


EMPTY_TESTS = TestsConfig({}, {}, (), (), "", "not slow and not extra_slow", 1, (), (), 40, ())


@dataclass(frozen=True)
class Config:
    stages: Tuple[str, ...]
    worlds: Tuple[str, ...]
    seeds: Tuple[int, ...]
    ticks: int
    timing: Timing
    anchor_sample: Tuple[str, ...]
    sha256: str
    tests: TestsConfig = EMPTY_TESTS
    spies: Tuple[str, ...] = ()  # cells stage: spy plugin names beyond the always-on state_hash
    hash_every: int = 1  # cells stage: a state hash every N ticks
    pins: Mapping[str, Any] = field(default_factory=dict)  # cells stage: spy -> {spy_file, modules[, extras]} sha pins rendered into a reviewed job
    twin_all: bool = False  # cells stage: a state_hash-only twin of every head cell, not one per world
    recording: bool = True  # cells stage: off = observability OFF and no_replay, on every cell
    cause_record: bool = False  # cells stage: every cell writes its own cause record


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


def _switch(value: Any, key: str) -> bool:
    """``on``/``off``; YAML reads the bare words as booleans, so both forms are accepted."""
    if value is True or value == "on":
        return True
    if value is False or value == "off":
        return False
    raise ConfigError(f"{key}: must be on or off")


def _strings(value: Any, key: str, allow_empty: bool = False) -> Tuple[str, ...]:
    if not isinstance(value, list) or (not value and not allow_empty) or any(not isinstance(v, str) or not v.strip() for v in value):
        raise ConfigError(f"{key}: must be a {'' if allow_empty else 'non-empty '}list of non-empty strings")
    if len(set(value)) != len(value):
        raise ConfigError(f"{key}: duplicate entries")
    return tuple(value)


def _tests(raw: Any) -> TestsConfig:
    if raw is None:
        return EMPTY_TESTS
    if not isinstance(raw, dict):
        raise ConfigError("tests: must be a mapping")
    extra = sorted(set(raw) - {"domains", "no_tests", "kernel_reached", "always", "integration", "marker", "workers", "pytest_args", "heavy_alone", "red_rerun_cap", "roots", "generic_stems"})
    if extra:
        raise ConfigError(f"tests: unknown key(s): {', '.join(extra)}")
    domains_raw, no_tests_raw = raw.get("domains"), raw.get("no_tests", {})
    if not isinstance(domains_raw, dict) or not domains_raw:
        raise ConfigError("tests.domains: must be a mapping of src package to a list of test directories")
    if not isinstance(no_tests_raw, dict) or any(not isinstance(k, str) or not isinstance(v, str) or not v.strip() for k, v in no_tests_raw.items()):
        raise ConfigError("tests.no_tests: must map a package to a non-empty reason")
    domains: Dict[str, Tuple[str, ...]] = {str(k): _strings(v, f"tests.domains.{k}", allow_empty=True) for k, v in domains_raw.items()}
    for pkg, dirs in domains.items():
        if not dirs and pkg not in no_tests_raw:
            raise ConfigError(f"tests.domains.{pkg}: no test directory and no reason in tests.no_tests")
        if dirs and pkg in no_tests_raw:
            raise ConfigError(f"tests.no_tests.{pkg}: the package has test directories, so it needs no reason")
    marker = raw.get("marker", "not slow and not extra_slow")
    if not isinstance(marker, str) or not marker.strip():
        raise ConfigError("tests.marker: must be a non-empty string")
    return TestsConfig(
        domains=domains,
        no_tests=dict(no_tests_raw),
        kernel_reached=_strings(raw.get("kernel_reached", []), "tests.kernel_reached", allow_empty=True),
        always=_strings(raw.get("always", []), "tests.always", allow_empty=True),
        integration=str(raw.get("integration", "tests/integration")),
        marker=marker,
        workers=_positive(raw.get("workers", 1), "tests.workers"),
        pytest_args=_strings(raw.get("pytest_args", []), "tests.pytest_args", allow_empty=True),
        heavy_alone=_strings(raw.get("heavy_alone", []), "tests.heavy_alone", allow_empty=True),
        red_rerun_cap=_positive(raw.get("red_rerun_cap", 40), "tests.red_rerun_cap"),
        roots=_strings(raw.get("roots", []), "tests.roots", allow_empty=True),
        generic_stems=_strings(raw.get("generic_stems", []), "tests.generic_stems", allow_empty=True),
    )


def parse(text: str) -> Config:
    raw: Any = yaml.safe_load(text)
    if not isinstance(raw, dict):
        raise ConfigError("the config must be a mapping")
    unknown = sorted(set(raw) - {"version", "stages", "cells", "anchor_sample", "tests"})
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
    extra = sorted(set(cells) - {"worlds", "seeds", "ticks", "timing", "spies", "hash_every", "pins", "twin_all", "recording", "cause_record"})
    if extra:
        raise ConfigError(f"cells: unknown key(s): {', '.join(extra)}")
    timing = cells.get("timing")
    if not isinstance(timing, dict) or set(timing) != {"seeds", "ticks", "repeats"}:
        raise ConfigError("cells.timing: must be a mapping of seeds, ticks and repeats")
    spies = _strings(cells.get("spies", []), "cells.spies", allow_empty=True)
    known_spies = sorted(p.stem for p in SPY_DIR.glob("*.py") if p.stem != "__init__" and not p.stem.endswith("_summary"))
    unknown_spies = [x for x in spies if x not in known_spies]
    if unknown_spies:
        raise ConfigError(f"cells.spies: unknown spy {', '.join(unknown_spies)}; present: {', '.join(known_spies)}")
    if "state_hash" in spies:
        raise ConfigError("cells.spies: state_hash is always on and is not listed")
    pins = cells.get("pins", {})
    if not isinstance(pins, dict):
        raise ConfigError("cells.pins: must be a mapping of spy name to its pins")
    for pname, pin in pins.items():
        if pname not in ("state_hash", *spies) or not isinstance(pin, dict) or set(pin) - {"extras"} != {"spy_file", "modules"} or not isinstance(pin["spy_file"], str) \
                or any(not isinstance(part, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in part.items()) for part in (pin["modules"], pin.get("extras", {}))):
            raise ConfigError(f"cells.pins.{pname}: must pin a listed spy (or state_hash) as {{spy_file: sha, modules: {{path: sha}}}}")
    return Config(
        stages=stages,
        worlds=_strings(cells.get("worlds"), "cells.worlds"),
        seeds=_ints(cells.get("seeds"), "cells.seeds"),
        ticks=_positive(cells.get("ticks"), "cells.ticks"),
        timing=Timing(_ints(timing["seeds"], "cells.timing.seeds"), _positive(timing["ticks"], "cells.timing.ticks"), _positive(timing["repeats"], "cells.timing.repeats")),
        anchor_sample=_strings(raw.get("anchor_sample", []), "anchor_sample", allow_empty=True),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        tests=_tests(raw.get("tests")),
        spies=spies,
        hash_every=_positive(cells.get("hash_every", 1), "cells.hash_every"),
        pins=pins,
        twin_all=_switch(cells.get("twin_all", False), "cells.twin_all"),
        recording=_switch(cells.get("recording", True), "cells.recording"),
        cause_record=_switch(cells.get("cause_record", False), "cells.cause_record"),
    )


def load(path: Path = DEFAULT_CONFIG) -> Config:
    return parse(path.read_text(encoding="utf-8"))
