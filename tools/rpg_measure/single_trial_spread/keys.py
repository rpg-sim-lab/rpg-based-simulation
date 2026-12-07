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


# The pillars each key's corpus test GUARDS: the pillars its test function asserts, i.e. every ``_anchor("<key>", "<PILLAR>")`` call in the function's body, read from
# tests/unit/worldassembly/test_corpus_diversity.py at db574c48b (a kit test re-derives this and compares). Every other pillar is information only.
# Tolerance those tests apply: the anchor is read from grade_anchors.json by ``_anchor`` (test_corpus_diversity.py:121-133, abs_floor 0.05 at :132-133), the grade band is the
# shared +-1 (``_snap_failure`` -> ``compare_pillar(band=1)``, :146-153; the 500t COGNITION test pins band_tolerance 1 at :660), and the score check is
# ``_within_score_tolerance(mean, anchor, abs_floor=0.05)`` = max(0.05, 20% of the anchor) (tests/simulation_quality/test_grade_regression.py:69-70, :223-235).
# SCORE_TOLERANCE_OVERRIDES is empty (:77) and the corpus tests do not read it: no test keeps its own floor or anchor.
GUARDED = {
    "frontier_extended_seed42_200t": ("test_frontier_extended_seed42_200t_narrative_grade_stability", ("NARRATIVE",)),  # :1399, anchor at :1465
    "generated_frontier_3_42_seed123_200t": ("test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability", ("COMBAT", "NARRATIVE")),  # :1206, :1257 :1266
    "frontier_extended_seed123_200t": ("test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability", ("COMBAT", "PROGRESSION", "NARRATIVE")),  # :1510, :1549-1556
    "urban_political_seed42_200t": ("test_urban_political_seed42_200t_social_grade_stability", ("SOCIAL",)),  # :1311, :1354
    "frontier_living_world_seed123_200t": ("test_frontier_living_world_seed123_200t_combat_narrative_grade_stability", ("COMBAT", "NARRATIVE")),  # :1712, :1751 :1757
    "frontier_living_world_seed42_200t": ("test_frontier_living_world_seed42_200t_social_grade_stability", ("SOCIAL",)),  # :1601, :1667
    "frontier_marches_seed42_200t": ("test_frontier_marches_seed42_200t_narrative_grade_stability", ("NARRATIVE",)),  # :1802, :1853
    "urban_political_selfmodel_probe_seed42_200t": ("test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability", ("SOCIAL", "WORLD")),  # :1117, :1160-1161
    "urban_political_seed123_500t": ("test_urban_political_seed123_500t_cognition_grade_stability", ("COGNITION",)),  # :593, :660
    "urban_political_seed123_1000t": ("test_urban_political_seed123_1000t_social_economy_grade_stability", ("SOCIAL", "ECONOMY")),  # :999, :1070-1071
    "urban_political_seed42_1000t": ("test_urban_political_seed42_1000t_social_grade_stability", ("SOCIAL",)),  # :888, :953
}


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
