"""Ideas 32+43 (Reproduction + population_cohorts seeding) corpus proof
(TCK-20260906-CORPUS-TEST-NEWLY-UNBLOCKED-IDEAS).

`PopulationCohort.migration_threshold` (src/domains/demographics/cohort.py) is asserted directly as a static
field default. The birth through the real kernel is staged in
tests/mechanic_scenarios/test_a_staged_pair_conceives_and_bears_young.py.
"""
from __future__ import annotations

from src.domains.demographics.cohort import PopulationCohort


def test_migration_threshold_default_is_the_real_scarcity_gate() -> None:
    """The static default of the cohort's migration threshold."""
    assert PopulationCohort(bracket="adult").migration_threshold == 0.7, (
        "PopulationCohort's real default migration_threshold must stay 0.7 (E52B) -- "
        "the cohort default every reader of population_cohorts relies on"
    )
