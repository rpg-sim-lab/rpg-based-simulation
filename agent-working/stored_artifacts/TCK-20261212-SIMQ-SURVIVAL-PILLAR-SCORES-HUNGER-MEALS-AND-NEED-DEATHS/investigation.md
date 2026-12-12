---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS
phase: done
date: 2026-12-12
tags: []
---

# Investigation (inspected only; written after the code, before the first test run, from the reads made while planning and coding)

- Scorer: `scorers/table.py` scored by event type only, so deaths could not be scored by cause.
- Overall: `quality_report.py` counted every pillar in the data rule (`pillars_scored * 2 >= len`); weight 0 alone would not keep an 11th pillar out. No profile under config/simulation_quality/profiles has a zero weight (grep).
- Profile weights default to 1.0 per unlisted pillar and there are 22 profiles, so SURVIVAL's 0 is one `overall_weight` in pillars.yaml, not 22 edits.
- Anchors: `simq_reanchor` iterates the fixture's pillars; `test_grade_regression` compares anchor pillars only, so an extra live pillar is ignored there.
- Gate: the harness keeps only `metrics` and `not_applicable` from compute(); report, candidate and baseline tools select rows by class `outcome` / `validity`, so a `report` row is written per seed and never judged or recorded. The baseline lint rejects an unknown class, and it only sees rows the candidate copies.
- The metrics module's source is in the gate's harness hash, so editing it marks older baselines stale (already true after V9 landed, by the same rule).
- Goal variety: `tools/rpg_measure/cognition_metrics.py` reads a saved replay; src cannot import tools, so goal variety and reflex counts are reported there, not by the gate.
- Kernel pairs: sweeper, mining, lab, readiness, long-run and certification run one kernel after another; the API's scenario restore route builds a second kernel beside the engine manager's (follow-up filed).
