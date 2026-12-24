"""Typed loader for registries/host_queue.yaml. Pure: reads one file, returns frozen records."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
REL_PATH = Path("registries/host_queue.yaml")


class ConfigError(ValueError):
    """ConfigError."""
    pass


@dataclass(frozen=True)
class Config:
    """Config."""
    queue_root_env: str
    live_lib_env: str
    max_job_seconds: int
    max_memory_bytes: int
    max_standing_hours: int
    allowlist_commands: frozenset[str]
    allowlist_git: frozenset[str]
    rpg_command_names: frozenset[str]
    rpg_command_patterns: tuple[str, ...]
    rpg_module_prefixes: tuple[str, ...]
    rpg_script_dirs: frozenset[str]
    behaviour_marker: str
    planner_stages: frozenset[str]
    prune_min_age_days: int
    prune_requires_owner: bool
    prune_owner_ref: str
    short_lane_max_minutes: int
    aging_after_shorts: int
    kill_grace_seconds: int
    max_cap_minutes: int
    max_cap_memory_mb: int
    stale_ask_hours: int


def _get(d: dict[str, Any], *path: str) -> Any:
    cur: Any = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            raise ConfigError(f"{REL_PATH}: missing {'.'.join(path)}")
        cur = cur[key]
    return cur


def load_config(root: Path = REPO_ROOT) -> Config:
    """Load config."""
    path = root / REL_PATH
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if not isinstance(raw, dict) or raw.get("version") != 1:
        raise ConfigError(f"{path}: version must be 1")
    return Config(
        queue_root_env=str(_get(raw, "queue_root_env")),
        live_lib_env=str(_get(raw, "live_lib_env")),
        max_job_seconds=int(_get(raw, "planner_path", "max_job_minutes")) * 60,
        max_memory_bytes=int(_get(raw, "planner_path", "max_memory_bytes")),
        max_standing_hours=int(_get(raw, "planner_path", "max_standing_hours")),
        allowlist_commands=frozenset(str(x) for x in _get(raw, "planner_path", "allowlist_commands")),
        allowlist_git=frozenset(str(x) for x in _get(raw, "planner_path", "allowlist_git_subcommands")),
        rpg_command_names=frozenset(str(x) for x in _get(raw, "rpg_only", "command_names")),
        rpg_command_patterns=tuple(str(x) for x in _get(raw, "rpg_only", "command_patterns")),
        rpg_module_prefixes=tuple(str(x) for x in _get(raw, "rpg_only", "module_prefixes")),
        rpg_script_dirs=frozenset(str(x) for x in _get(raw, "rpg_only", "script_dirs")),
        behaviour_marker=str(_get(raw, "behaviour_kit", "path_marker")),
        planner_stages=frozenset(str(x) for x in _get(raw, "behaviour_kit", "planner_stages")),
        prune_min_age_days=int(_get(raw, "prune", "min_age_days")),
        prune_requires_owner=bool(_get(raw, "prune", "apply_requires_owner_approval")),
        prune_owner_ref=str(_get(raw, "prune", "owner_approval_ref") or ""),
        short_lane_max_minutes=int(_get(raw, "v6", "short_lane_max_minutes")),
        aging_after_shorts=int(_get(raw, "v6", "aging_after_shorts")),
        kill_grace_seconds=int(_get(raw, "v6", "kill_grace_seconds")),
        max_cap_minutes=int(_get(raw, "v6", "max_cap_minutes")),
        max_cap_memory_mb=int(_get(raw, "v6", "max_cap_memory_mb")),
        stale_ask_hours=int(_get(raw, "v6", "stale_ask_hours")),
    )
