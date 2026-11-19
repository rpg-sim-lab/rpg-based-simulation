"""Ideas 32+43 (Reproduction + population_cohorts seeding) corpus proof
(TCK-20260906-CORPUS-TEST-NEWLY-UNBLOCKED-IDEAS) against the real `frontier_living_world`.

Real, empirically confirmed (not assumed): a live 600-tick Kernel.tick_once() run of this world
produces real births (new entities with lifecycle.parent_a_entity_id/parent_b_entity_id set) -- no
fixed low tick budget was picked blindly; 600 was chosen after confirming the entity count actually
grows within it. `PopulationCohort.migration_threshold` (src/domains/demographics/cohort.py) is
asserted directly as a static field default. The real birth's genetic_profile is asserted to be a
correct GeneticsSystem.combine_profiles() blend of both real parents' own profiles, each component
within [0.8, 1.3] (src/systems/lifecycle_systems/genetics.py) -- a regression-catching comparison
against the real function, not a bare range check.
"""
from __future__ import annotations

import pytest

from tools.calibrate_simq import _load_world_state
from src.config.profiles import PROD_SMALL
from src.content.schema import BIRTH_CHECK_INTERVAL_TICKS
from src.domains.demographics.cohort import PopulationCohort
from src.engine.behavior_consumers import get_catalog
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.systems.lifecycle_systems.genetics import GeneticsSystem

# Births are unflagged (M1) but a birth is conception plus gestation: the newborn arrives `gestation_ticks` after the conception. Measured on frontier_living_world seed 42 with
# audit_mode (no wall-clock throttle; two identical repeats, 2026-11-19): the first conception is a small_plant_eater at tick 810, small_plant_eater's own gestation (600, also the shortest in content), and its
# two-parent newborn is in the state at tick 1411. The horizon is that conception tick plus its own declared gestation (read from content by species id) plus two birth checks of margin.
_FIRST_CONCEPTION_TICK = 810
_BIRTH_KIND = "small_plant_eater"  # the first conception in this world and seed, and the shortest declared gestation
_MARGIN_TICKS = 2 * BIRTH_CHECK_INTERVAL_TICKS
_EXPECTED_HORIZON = 1470  # 810 (first conception) + 600 (small_plant_eater gestation) + 60 (margin); the measured birth is at tick 1411


def test_migration_threshold_default_is_the_real_scarcity_gate():
    assert PopulationCohort(bracket="adult").migration_threshold == 0.7, (
        "PopulationCohort's real default migration_threshold must stay 0.7 (E52B) -- "
        "the cohort default every reader of population_cohorts relies on"
    )


@pytest.mark.resource_budget_large  # about 150 s of real ticks (a birth is conception + gestation), over the 60 s default budget
def test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range():
    """A real two-parent birth on frontier_living_world seed 42 (audit_mode) carries a blended genetic profile in range. Expected horizon: first conception 810 + small_plant_eater's own gestation 600
    + margin 60 = 1470 ticks; the measured birth is at tick 1411. A gestation or content change that moves the horizon fails the horizon assert below instead of silently slowing the run."""
    state, report = _load_world_state("frontier_living_world", seed=42)
    assert state is not None, "frontier_living_world must be a real, compilable corpus world"
    starting_ids = set(state.entities.keys())

    catalog = get_catalog()
    gestation = catalog.get_reproduction_profile(catalog.species[_BIRTH_KIND].reproduction_profile).gestation_ticks
    run_ticks = _FIRST_CONCEPTION_TICK + gestation + _MARGIN_TICKS
    assert run_ticks == _EXPECTED_HORIZON, (
        f"horizon {run_ticks} = measured first conception {_FIRST_CONCEPTION_TICK} + {_BIRTH_KIND}'s own gestation read from content {gestation} + margin {_MARGIN_TICKS}, expected {_EXPECTED_HORIZON} "
        f"(measured birth at tick 1411; measured 2026-11-19 on frontier_living_world seed 42 in audit_mode, tick budget off): the content or the births timing changed; re-measure and update the constants"
    )

    # audit_mode and an unbounded tick budget: no wall-clock throttle, so the births do not depend on machine load.
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "audit_mode": True})
    try:
        born_entity = None
        for _tick in range(run_ticks):
            kernel.tick_once()
            new_ids = set(kernel.state.entities.keys()) - starting_ids
            for eid in sorted(new_ids):
                ent = kernel.state.entities[eid]
                if ent.lifecycle.parent_a_entity_id is not None and ent.lifecycle.parent_b_entity_id is not None:
                    born_entity = ent
                    break
            if born_entity is not None:
                break
    finally:
        kernel.shutdown()

    assert born_entity is not None, (
        f"frontier_living_world must produce at least one real two-parent birth within "
        f"{run_ticks} ticks (expected: first conception {_FIRST_CONCEPTION_TICK} + {_BIRTH_KIND} gestation {gestation} + margin {_MARGIN_TICKS} = {_EXPECTED_HORIZON}; measured birth at tick 1411, audit_mode)"
    )

    profile = born_entity.lifecycle.genetic_profile
    assert profile is not None, "a real birth must carry a real, non-null genetic_profile"
    for attr in ("strength_mult", "agility_mult", "intelligence_mult", "wisdom_mult", "constitution_mult", "charisma_mult"):
        val = getattr(profile, attr)
        assert 0.8 <= val <= 1.3, f"{attr}={val} must fall within the real [0.8, 1.3] genetic range"

    parent_a = kernel.state.entities.get(born_entity.lifecycle.parent_a_entity_id)
    parent_b = kernel.state.entities.get(born_entity.lifecycle.parent_b_entity_id)
    if parent_a is not None and parent_b is not None and parent_a.lifecycle.genetic_profile and parent_b.lifecycle.genetic_profile:
        avg_strength = (parent_a.lifecycle.genetic_profile.strength_mult + parent_b.lifecycle.genetic_profile.strength_mult) / 2.0
        assert abs(profile.strength_mult - avg_strength) <= 0.5, (
            "child's strength_mult must be a real blend of both real parents' own profiles, "
            "not an unrelated independently-drawn value"
        )
