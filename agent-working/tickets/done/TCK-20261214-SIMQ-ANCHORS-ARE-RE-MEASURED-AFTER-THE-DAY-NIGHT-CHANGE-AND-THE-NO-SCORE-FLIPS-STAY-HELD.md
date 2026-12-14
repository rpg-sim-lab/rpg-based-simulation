---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD
phase: done
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD

## Title
SimQ grade anchors are re-measured after the day/night change, and the score/no-score flips stay held

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 8; src 0; layers 1

## Problem
The SimQ grade anchors (`tests/simulation_quality/fixtures/grade_anchors.json:2`) were measured before day/night (#1123) merged, so many of them no longer describe what main does.

## Approach
Re-measure all 81 keys on one sha with the combined method, have the owner rule on the moved rows, and commit the ruled apply's output unchanged.

## Revert Path
Revert the PR's commits: only a test fixture and records change.

## Request Summary
Day/night (#1123) merged after the last combined re-anchor (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL, done), which was measured on f2c89cdaf. Two cells held for it were re-measured on 5f3a0d0f1; they came back into band, but other pillars of the same two keys did not. The owner approved a full re-anchor of all 81 keys on 5f3a0d0f1 with FACTION left out (#1093 7686295454), then ruled on the result (#1093 7687718968, pillar split corrected in 7687902546): accept every moved row that has a score both before and after, and hold every row that flips between a score and no score until a trace shows it is not a pillar defect.

## Scope
- `tests/simulation_quality/fixtures/grade_anchors.json`, written by the ruled apply (no value typed by hand).
- The provenance table, the ruling table and the held list under stored artifacts.

## Out of Scope
- The 22 held flips and every FACTION anchor (TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE).
- Why #1123 moved the scores; balance tuning; event weights; `min_events`.
- `tools/test_architecture/slow_known_reds.yaml`.

## Acceptance Criteria
- All 81 keys measured on one sha, from the offset-0 audit pair and 8 runtime-seed offsets.
- 891 rows: 673 in band and re-anchored, 115 accepted, 22 held, 81 FACTION held as committed.
- The committed fixture is byte for byte the output of the ruled apply.

## Related Tickets
- TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD/

## Related Code Areas
- tools/test_architecture/simq_combined_reanchor.py, simq_reanchor.py, simq_audit_rows.py (used, not changed)

## Assumptions / Open Questions
- Attribution to #1123 is shown for two keys only (urban_political_seed123_500t and seed42_1000t: 22a3deb6d, its parent, reproduces the f2c89cdaf numbers exactly). For the other 79 keys the cause of each move is not established; #1113's scoring change is also newer than f2c89cdaf.
- The anchor tests skip without `data/calibration/`, so CI does not compare any run with these values.

## Durable state, lifecycle and clocks
None. A test fixture changes; no simulation state, lifecycle or clock.

## Implementation Notes
- Measurement: queue job q3, stamp 1214-101356, sha 5f3a0d0f1d638ef3742f5a43ddbd84812ce7ffd2 (git archive), 162 pair runs and 648 offset runs, all audit_mode, rc 0.
- Ruled apply: queue job q4, `simq_reanchor --combined --ruling` with the 115 accepted rows, then a filter that puts every committed FACTION anchor back.
- q4 ended rc 13. Its only mismatch was the script's expected per-pillar split of the held rows (COMBAT 2, SURVIVAL 4, taken from the ruling's summary; the data gives 3 and 3). Every other check passed: totals, held rows unchanged, accepted rows equal the rule's new anchor, all other rows equal the unruled q3 output. The q4 outputs are used as written; no rerun.
- Fixture sha256: 702a1a02616b97a1c5c565b6882a35b6a99a4fe8e69814382d670f606eafd967.

### Held rows (22)

| Run key | Pillar | Held anchor | Offset 0 now |
|---|---|---|---|
| sandbox_world_seed42_1000t | COMBAT | C -0.00917646 | no score |
| simq_routing_test_seed123_500t | SURVIVAL | no score | C -0.216216 |
| urban_political_seed42_1000t | COGNITION | no score | B 0.00112108 |
| urban_political_seed123_1000t | COGNITION | no score | B 0.0013624 |
| urban_political_seed456_1000t | COGNITION | B 0.000737324 | no score |
| dungeon_crawl_seed42_2000t | NARRATIVE | no score | B 0.0198785 |
| dungeon_crawl_seed123_2000t | NARRATIVE | no score | B 0.0163132 |
| dungeon_crawl_seed456_2000t | NARRATIVE | no score | B 0.0195759 |
| sandbox_world_seed42_2000t | COGNITION | B 0.000642674 | no score |
| frontier_extended_seed42_200t | COGNITION | B 0.00507614 | no score |
| highland_traverse_seed42_200t | ECONOMY | no score | B 0.113208 |
| highland_traverse_seed42_200t | SURVIVAL | no score | C -0.226415 |
| highland_traverse_seed456_200t | ECONOMY | no score | B 0.104348 |
| highland_traverse_seed456_200t | SURVIVAL | no score | C -0.208696 |
| swamp_border_world_seed42_200t | ECONOMY | no score | B 0.04 |
| hero_guild_routing_seed42_500t | COGNITION | no score | C -0.0251889 |
| resource_dense_basin_seed123_200t | COMBAT | no score | B 0.0315789 |
| hero_guild_routing_seed42_1000t | COGNITION | no score | C -0.0251889 |
| unit_faction_tension_seed42_1000t | COMBAT | C -0.00917646 | no score |
| urban_political_seed42_2000t | COGNITION | no score | C -0.00246103 |
| generated_frontier_3_42_seed42_200t | COGNITION | B 0.00505051 | no score |
| generated_frontier_3_42_seed42_1000t | COGNITION | C -0.00489396 | no score |

| Applied / held by pillar | COGNITION | AGENCY | COMBAT | FACTION | ECONOMY | PROGRESSION | SOCIAL | INFORMATION | WORLD | NARRATIVE | SURVIVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| applied | 71 | 81 | 78 | 0 | 78 | 81 | 81 | 81 | 81 | 78 | 78 |
| held | 10 | 0 | 3 | 81 | 3 | 0 | 0 | 0 | 0 | 3 | 3 |

358 values differ from the previous fixture.

## Test Summary
Queue job q5 on 7357a18fc (mypy gate rc 0), default marks, 7,043 passed and 2 red in 14 chunks:
- readers of the fixture (5 files) 175 passed; `tests/simulation_quality` 631 passed, 64 skipped; `tests/tools` in 30-file chunks.
- `test_duplicate_run_record_check.py::test_real_corpus_is_at_or_below_the_ratchet_ceiling`: MemoryError in its chunk (the 4 GB per-process cap in `tests/conftest.py`); it passes alone on the head and on main.
- `test_generate_registry.py::...test_check_flag_detects_no_drift_against_real_registry`: the head lacked a regenerated `docs/REGISTRY.yaml`; fixed at close (`make docs-registry`), checked with the generator's `--check`, not by rerunning pytest.
The anchor comparisons skip without `data/calibration/`; the q3 runs are the measurement behind the values.

## Files Changed
- tests/simulation_quality/fixtures/grade_anchors.json
- agent-working/stored_artifacts/TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD/
- agent-working/tickets/done/TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD.md
- docs/REGISTRY.yaml

## Completion Summary
The anchors of 788 rows are re-measured on 5f3a0d0f1; 22 flips and 81 FACTION rows keep their committed anchors and wait for the trace.
