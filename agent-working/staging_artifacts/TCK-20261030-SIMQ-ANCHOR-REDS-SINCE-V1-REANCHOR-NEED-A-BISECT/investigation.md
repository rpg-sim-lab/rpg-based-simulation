---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
artifact_type: investigation
tags: [simulation-quality, regression, determinism]
---

# Investigation: Scope B (GF123, FE42), before any run

Everything here is **inspected** (read from git at 19043cc2b and the window commits). Nothing has run.

## The window

`git diff --stat <c>^ <c> -- src data config` per commit in `2df2a59a6..c505357b3`:

| commit | PR | src/data/config |
|---|---|---|
| 784b5fd94 | #959 kit preflight | none |
| a9dc29cdf | #961 ticket_field_values CLI | none |
| 346c2dc78 | #955 PERC-02a, senses per species | 29 files (src/ai, src/content, src/core, src/engine..., data/content/living/{body_models,sense_profiles,species}.yaml) |
| 51a6516cf | #962 preflight flags | none |
| c505357b3 | #963 last_failure_reason write rule | 6 files (src/core/enums.py, updates.py, src/engine/movement.py, patches.py, pipeline_phases/movement.py, occupancy.py) |

The brief counts 3 src commits; only two touch src/data/config (51a6516cf is tooling). Both tests exist at 2df2a59a6.

## The tests

- GF123 `test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability` (test_corpus_diversity.py:1206 on main): world and profile `generated_frontier_3_42`, seed 123, 200 ticks, n_trials 1, audit_mode; anchors COMBAT and NARRATIVE.
- FE42 `test_frontier_extended_seed42_200t_narrative_grade_stability` (:1399): world and profile `frontier_extended`, seed 42, 200 ticks, n_trials 1, audit_mode; anchor NARRATIVE.
- Both: `_run_engine(... audit_mode=True)`, a replay through `_build_hub`, then `_snap_failure` (±1 grade band, status) and `_within_score_tolerance` (the wider of 0.05 and 20%).

## Anchors across the window (`tests/simulation_quality/fixtures/grade_anchors.json`)

| row / pillar | 2df2a59a6 | 346c2dc78^ | 346c2dc78 | c505357b3 | 19043cc2b |
|---|---|---|---|---|---|
| generated_frontier_3_42_seed123_200t COMBAT | B 0.3402 | B 0.3402 | B 0.3402 | B 0.3402 | B 0.3402 |
| generated_frontier_3_42_seed123_200t NARRATIVE | A 1.7035 | A 1.7035 | A 1.7035 | A 1.7035 | A 1.7035 |
| frontier_extended_seed42_200t NARRATIVE | A 1.715 | A 1.715 | **S 2.2778** | S 2.2778 | S 2.2778 |

#955 re-anchored three rows in the same commit: frontier_extended_seed42_200t NARRATIVE (above), and frontier_extended_seed123_200t COMBAT (B 0.189 -> 0.291) and NARRATIVE (A 1.623 -> 1.990). So FE42's anchor moves inside the window and GF123's doesn't. That bears on reading FE42: its first red (c505357b3) is against the anchor #955 set.

## Run settings from the ticket

`PYTHONHASHSEED=0`, audit_mode (set by the tests), an explicit `RPG_MEASURE_CACHE` (it belongs to `paired.py`'s tree cache; this kit doesn't use it, but sets it on /data anyway), sequential, idle host, a heavy slot via lead-planner.
