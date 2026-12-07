"""The 11 anchor keys of the spread run, and how a key resolves to a profile, an anchor seed, a tick count and a world."""
from __future__ import annotations

from typing import Tuple

KEYS = (
    "frontier_extended_seed42_200t",
    "generated_frontier_3_42_seed123_200t",
    "frontier_extended_seed123_200t",
    "urban_political_seed42_200t",
    "frontier_living_world_seed123_200t",
    "frontier_living_world_seed42_200t",
    "frontier_marches_seed42_200t",
    "urban_political_selfmodel_probe_seed42_200t",
    "urban_political_seed123_500t",
    "urban_political_seed123_1000t",
    "urban_political_seed42_1000t",
)
KS = tuple(range(1, 9))  # the perturbation offsets: runtime seed = anchor + k
POSITIVE_CONTROL_KEY = "frontier_living_world_seed42_200t"
POSITIVE_CONTROL_KS = (1, 2)


def resolve(key: str) -> Tuple[str, int, int, str]:
    """``(profile, anchor_seed, ticks, world)`` exactly as ``simq_audit_rows`` resolves a key (``_parse_run_key`` / ``_resolve_world_name``). Needs the repo's cwd (worlds root)."""
    from tools.evaluate_simq import _parse_run_key, _resolve_world_name  # noqa: PLC0415  (lazy: it pulls the engine)

    profile, seed, ticks = _parse_run_key(key)
    return profile, seed, ticks, _resolve_world_name(profile)


def assert_not_campaign(profile: str) -> None:
    """Refuse a campaign-mode profile: it takes ``_run_campaign_engine``, which this kit does not perturb."""
    from tools.calibrate_simq import _load_profile_campaign_episodes  # noqa: PLC0415

    episodes = _load_profile_campaign_episodes(profile)
    if episodes > 0:
        raise ValueError(f"profile {profile!r} is campaign-mode ({episodes} episode(s)); the kit perturbs only the single-run path")
