---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
phase: done
date: 2026-12-20
tags: [calibration, corpus]
---

# TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE

## Title
SimQ runs every anchor nightly on main and names the merges behind a move

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 8; src 0; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-20; status OPEN and not yet dispatched. The ticket carries out owner rule #1093 7836193209 ("SimQ measured nightly on main, bisected on a move"). The M1 item 12 record needs it too: per #1093 7836541049, that record uses the nightly SimQ and falls back to the campaign. The design inputs are ubuntu's answers on #634 7887088700. Today the informational "SimQ grade-anchor drift" job in test.yml runs only the fast (500 ticks or fewer) keys, on each push to main, and ends in `|| true`, so nobody sees a move. This ticket replaces that job. It does not add a second signal.

## Scope
1. **Comparator (rpg-planner domain):** `tools/rpg_measure/simq_nightly.py`, with three subcommands.
   - `run` runs each anchored key in `tests/simulation_quality/fixtures/grade_anchors.json` at k0, using the existing `tools.calibrate_simq --name --profile --seed --ticks --audit-mode` recipe. That is 81 keys from 200 to 2000 ticks, about 2.5k CPU-s on ubuntu. It runs on N workers and writes one JSON row per (key, pillar): grade, score and status.
   - `compare` reads tonight's rows against two references: (a) the pins (grade_anchors.json, plus held exceptions in at_the_line_cells.json), and (b) the previous night's rows.
   - `report` writes a markdown summary.
   A pillar has **moved** when its grade band changes, or when its score moves by more than max(0.05, 20% of the anchor) (today's rule). Status flips (scored to no-data or back) are listed in their own section. A move against the previous night is **NEW**. A move against the pins that was already present the night before is **KNOWN**.
2. **Merge range:** when there is a NEW move, the report lists the first-parent merges on main between the previous night's sha and tonight's. Merges that touch no `src/`, `data/` or `config/simulation_quality/` file are dropped. A merge that touches a scorer or the anchors is flagged as its own cause.
3. **Job wiring (rpg-planner owns the new file; testing-planner is the BLOCKING reviewer of every CI part, per its reply of 2026-12-20):** the job goes in a NEW workflow file, `.github/workflows/simq-nightly.yml`, never in test.yml. test.yml's `concurrency: test-${{ github.ref }}` with cancel-in-progress would cancel a scheduled run on every push or dispatch to main, the same eviction that moved the slow suite to slow-regression.yml (TCK-20261001-SIMQ-GRADE-ANCHORS-RED-ON-MAIN-UNREPORTED). A separate file also keeps `confirm_keys` out of test.yml's dispatch (#1178).
   - It runs on `schedule` (nightly, at a fixed hour) and on `workflow_dispatch` only, never on PRs or pushes. It has its own concurrency group with no cancel-in-progress.
   - **Baseline:** the previous night is the newest COMPLETED scheduled run of simq-nightly.yml on main (any conclusion) whose `simq-nightly-rows` artifact exists and is unexpired; a red night must be able to become the baseline, else a NEW move stays NEW forever (testing-planner B1, 2026-12-21; rpg-planner agreed 2026-12-21, with the per-key rule: a missing or run_failure baseline row, or a missing shard, means pins-only for that key, listed as "no baseline row", never counted as a move). Read with `permissions: actions: read`. Artifact retention covers at least one missed night (7 days or more). The first night, or a missing or expired artifact, starts a new baseline, says so in the summary, and is not red.
   - A `confirm_keys` dispatch reruns the named keys at k1..k8 on two named shas and reports the median move, so a finding is confirmed before it is opened (ubuntu (c)). It NEVER replaces the nightly baseline: its artifact has a different name, and only scheduled runs are read as the baseline.
   - The report goes into the job summary. The job goes red only on a NEW move or a run failure; KNOWN drift stays green with a listing.
   - **Seat-readable post:** a NEW move is also posted ONCE, on change, as an issue comment where rpg-planner reads it (pattern: rpg-gate-report.yml). There is no repeat post while the same move stays. This takes over the HELD testing todo TCK-20261216-THE-SIMQ-DRIFT-JOB-REPORTS-NEW-BAND-REDS-BY-TEST-ID-WHERE-A-SEAT-READS-THEM, which testing-planner closes as superseded when this merges.
   - Values reach `run:` only through `env:` (the env-guard rule). No single uncached sim run may be longer than the job timeout; split the keys into a matrix if needed.
   - **Remove** the `simq-grade-drift` job and its `make simq-full-audit-full || true` step from test.yml. In the SAME PR, update everything that depends on it:
     - test.yml:1275, the sdlc-close aggregate `needs` list;
     - tests/static/test_ci_step_summary_reporting.py:419-439, the expected job names;
     - tests/tools/test_post_close_check.py:77-96 (the fixture needs-list), and :596 and :951 (they read the real job's `if:`); change or remove these.
     - Do NOT touch docs/plans/test_architecture/reference/current_test_system_overview.md:330 or roadmap.md:151; testing-planner updates both after the merge.
4. A doc line in `docs/simulation_quality/` covers the cadence, the tolerance rule, NEW vs KNOWN, and the merge-range rule.

## Out of Scope
- Automatic bisect beyond the merge-range listing; a follow-up ticket if the listing proves too coarse.
- Per-pillar tolerances from the k0..k8 spread. ubuntu offers this after R3a; it gets its own ticket when u24 asks.
- Re-anchoring. Only `tools/test_architecture/simq_reanchor.py` writes pins, after a planner ruling.
- Running on the u24 or ubuntu measurement host. GitHub runners keep the nightly off the host slot (ubuntu (c): about 40 min of slot a night otherwise).
- TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS: the per-PR sample stays a separate ticket.

## Acceptance Criteria
1. `simq_nightly.py run` on a dispatch covers all anchored keys at k0 and writes the rows artifact. The job summary shows the key count, the pillar-row count (expect 891 at 11 pillars) and the wall time.
2. `compare` unit tests on fixture rows, one per case:
   - a grade-band change counts as a move;
   - a score change of exactly the tolerance does not, and one just above it does;
   - a status flip is listed separately;
   - a move present the night before is KNOWN;
   - a move that is new tonight is NEW;
   - with no previous-night artifact, every move is reported as against the pins only, and the job states that it has no baseline.
3. The merge-range listing is tested on a fixture git range: a merge touching only docs is dropped, and a merge touching a scorer is flagged.
4. The job is red on a NEW move or a run failure and green on KNOWN-only drift. Show both on dispatch runs: one with an injected fixture move, one clean.
5. The `confirm_keys` dispatch reruns k1..k8 for one named key on two shas and reports the median.
6. The old simq-grade-drift job is gone from test.yml, with every listed dependent updated in the same PR, and no second SimQ drift job exists.
7. Baseline tests: (a) the newest completed scheduled run with the artifact is chosen (a failed one included); a run with no artifact and a dispatch run are skipped; (a') a baseline with a run_failure row or a missing shard gives "no baseline row" for those keys only; (b) with no artifact, a new baseline starts and the job is green; (c) a confirm_keys dispatch leaves the baseline unchanged.
8. A NEW move posts exactly one issue comment; the same move on the next night posts nothing; a fixture shows both.

## Related Tickets
- TCK-20260903-WORLD-COMPILE-REPORT-BASELINE-STALENESS (added the informational job this replaces)
- TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED

## Related Docs
- docs/simulation_quality/
- #634 7887088700 (ubuntu recipe, pins, bisect unit, tolerance)
- #1093 7836193209, #1093 7836541049, #1093 7608097334

## Related Stored Artifacts
- none

## Related Code Areas
- tools/calibrate_simq.py, tools/evaluate_simq.py
- tests/simulation_quality/fixtures/grade_anchors.json, at_the_line_cells.json
- .github/workflows/test.yml (simq-grade-drift job, removed), new .github/workflows/simq-nightly.yml
- tests/static/test_ci_step_summary_reporting.py, tests/tools/test_post_close_check.py
- tools/rpg_measure/

## Assumptions / Open Questions
- A GitHub runner fits 81 k0 cells inside the job limit: about 2.5k CPU-s on ubuntu, which is about 21 min on 2 workers. AC1 records the real wall time. If it is over 90 min, split the keys into two matrix jobs.
- The k0 seeds and profiles come from each anchor's own record. If an anchor key cannot be resolved via `--name` (seen before as RUN_FAILED probe keys), report it as a run failure for that key, never a skip.

- First-night input (2026-12-21): ubuntu's #634 7889428208 lists 29 rows outside the band that are not on the 143 list, plus 18 listed rows back in band, on plain main c06874b56. None is bisected. The first nightly report must reproduce or refute each row, and the merge-range listing names the cause. No re-anchor of these rows before then.

## Durable state, lifecycle and clocks
None in the simulation. The nightly rows are a CI artifact kept for GitHub's default retention. The previous night is found through the artifact API, which is the only cross-night state.

## Problem
SimQ drift on main is invisible. The only job runs the fast keys with `|| true`, so it never goes red, and nothing compares one night with the last.

## Approach
Use one nightly job, built on the existing calibrate_simq recipe. A comparator owned by rpg-planner judges each night against the pins and against the previous night, and lists the merges behind a NEW move.

## Revert Path
Revert the PR. The old informational job comes back as it was. Nothing writes pins or simulation state.

## Implementation Notes
Comparator `tools/rpg_measure/simq_nightly.py` (plan/run/compare/report/baseline/post/confirm), reusing `simq_pillar_compare.compare_pillar` for the pins. Workflow `.github/workflows/simq-nightly.yml` (plan, 4 shards, aggregate, confirm). Baseline rule per testing-planner B1 and rpg-planner's per-key addition. The rolling issue reuses a new generic `rpg_gate_issue.run_tracker`. Moves back inside the pins are listed as improved and do not turn the job red (to confirm with rpg-planner); a NEW drift inside the pins turns the night red once and is tracked and posted like any NEW move (rpg-planner ruling 2026-12-21), RESOLVED once it is gone.

## Test Summary
Host queue q163 at d4a21532d (kit eda8af75): part A (rpg_light, 9 files under tests/tools and tests/static) 315 passed; part B (tests/unit/tools rpg_gate_workflow_support, slow_regression_report) 103 passed. q161 had 3 reds, all in my new tests' fixtures (fixed). codebase.health check: OK. Doc step and mechanism changed-code check: nothing to update (the two stale lines belong to testing-planner).

**Verified after merge (main d78934927, 2026-12-21):** AC1 run 50716777362: 81 keys, 891 pillar rows, wall 4.4 min, GREEN (0 NEW, 0 flips, 0 failures; no baseline that night, so pins only). AC9: second plain dispatch 50716790312 at the same sha; `rows.json` byte-identical to the first (`cmp`, whole file, so the 200t rows too). AC5: confirm_keys run 50718518480, key sandbox_world_seed42_200t, shas c04e5e299eb573a686809104cd9d7e228e2b317d then d789349277ac8ffb41e8a69c3900be67716a161f: median move over k=1..8 is +0.0000 on ECONOMY, NARRATIVE, SOCIAL and WORLD (correct: that range changes no src). Still pending: the first scheduled night (06:37 UTC) and the AC4 red demo (inject_fixture, needs that baseline), then the clean run.

**AC4 shown (main 856a1755d, 2026-12-23), accepted by rpg-planner:** injected run 51317122423 is red and names the hand-moved cell, `dungeon_crawl_seed123_2000t` PROGRESSION C(-0.256) -> F(0.000); it is its only NEW move not in the clean run 51318436449. The clean run is also red: 61 NEW, 14 status flips, 0 failures against scheduled run 51083178143 (head cfef502b2). Those moves are real drift on main, not rerun and not re-pinned here (rpg-planner).

## Files Changed
tools/rpg_measure/simq_nightly.py, .github/workflows/simq-nightly.yml, .github/workflows/test.yml, tools/test_architecture/rpg_gate_issue.py, registries/session_roles.yaml (+6 role cards), docs/simulation_quality/audit_workflow.md, tools/rpg_measure/README.md, tests/tools/test_simq_nightly.py, tests/tools/test_simq_nightly_issue.py, tests/static/test_ci_simq_nightly_workflow_shape.py, tests/static/test_ci_step_summary_reporting.py, tests/tools/test_post_close_check.py.

## Completion Summary
The nightly replaces the informational job. Revert path: delete the workflow file (and restore the job). Demo dispatches pending post-merge; owner confirms the workflow at merge.
