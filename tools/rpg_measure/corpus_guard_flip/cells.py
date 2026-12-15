"""The cells of the corpus-guard flip measurement: 5 guards x 4 arms. Pure data, nothing runs."""
from __future__ import annotations

from typing import Tuple

TEST_FILE = "tests/unit/worldassembly/test_corpus_diversity.py"
CI_RUN = "49472608145"           # Slow regression on b18564299 (conclusion failure)
CI_REPO = "ttnhan18062000/rpg-based-simulation"
CI_JOB_NAME = "Slow regression"

# (label, test function, anchor run key, the pillars the test asserts). Pillars as in grade_anchors.json; the capture reads them from the test's own calls, this is the expectation.
TESTS: Tuple[Tuple[str, str, str, Tuple[str, ...]], ...] = (
    ("HG42", "test_hero_guild_routing_seed42_1000t_cognition_grade_stability", "hero_guild_routing_seed42_1000t", ("COGNITION",)),
    ("FE123", "test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability", "frontier_extended_seed123_200t", ("COMBAT", "PROGRESSION", "NARRATIVE")),
    ("FLW123", "test_frontier_living_world_seed123_200t_combat_narrative_grade_stability", "frontier_living_world_seed123_200t", ("COMBAT", "NARRATIVE")),
    ("FM42", "test_frontier_marches_seed42_200t_narrative_grade_stability", "frontier_marches_seed42_200t", ("NARRATIVE",)),
    ("URB42K", "test_urban_political_seed42_1000t_social_grade_stability", "urban_political_seed42_1000t", ("SOCIAL",)),
)

# (arm label, commit). b18564299 is two arms, each from its own fresh archive dir. Run order puts the two b18564299 arms apart (host drift shows up in Q1 instead of hiding in it).
ARMS: Tuple[Tuple[str, str], ...] = (
    ("A_0d1171961", "0d1171961"),
    ("C1_b18564299", "b18564299"),
    ("B_8701f6b36", "8701f6b36"),
    ("C2_b18564299", "b18564299"),
)


def nodeid(test: str) -> str:
    """The pytest node id of one guard."""
    return f"{TEST_FILE}::{test}"


def cell_id(arm: str, label: str) -> str:
    """The directory name of one (arm, test) cell."""
    return f"{arm}__{label}"


def all_cells() -> Tuple[Tuple[str, str], ...]:
    """(arm, test label) in run order: arm by arm, the five tests in TESTS order."""
    return tuple((arm, t[0]) for arm, _sha in ARMS for t in TESTS)
