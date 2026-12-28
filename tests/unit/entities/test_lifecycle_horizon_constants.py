"""
Unit regression guard for TCK-20260928-MECHANISM-REACHABILITY-CALAMITY-TRAUMA-AGING (Card J,
J3 -- `aging_death`/`succession`).

Every declared death age (data/content/living/species.yaml) lies far beyond the 1,000-5,000-tick
corpus runs this repo's own evidence cites. This is a real-corpus-horizon reachability CONDITION,
not a defect: the mechanism itself is proven correct via staged-scenario technique
(tests/mechanic_scenarios/test_natural_aging_old_age_dispatch.py). If the declared values change,
this test forces that re-examination rather than letting the claim go silently stale.
"""
from __future__ import annotations

from src.content.life_stages import declared_life_stages

_CORPUS_RUN_LENGTH_REFERENCE_TICKS = 5000


def test_declared_lifespans_exceed_corpus_run_horizon():
    declared = declared_life_stages()

    assert declared
    for species_id, stages in declared.items():
        ratio = stages.death_ticks / _CORPUS_RUN_LENGTH_REFERENCE_TICKS
        assert ratio >= 1000, (
            f"{species_id}: declared lifespan ({stages.death_ticks} ticks) is only {ratio:.1f}x the reference corpus "
            f"run length ({_CORPUS_RUN_LENGTH_REFERENCE_TICKS} ticks) -- J3's Level-2 'not reachable "
            "within any real corpus run' claim (TCK-20260928-MECHANISM-REACHABILITY-CALAMITY-TRAUMA-"
            "AGING) needs re-examination."
        )
