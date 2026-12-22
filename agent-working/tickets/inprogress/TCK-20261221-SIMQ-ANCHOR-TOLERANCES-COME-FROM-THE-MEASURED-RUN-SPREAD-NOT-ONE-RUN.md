---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
phase: open
date: 2026-12-21
tags: [calibration, regression]
---

# TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN

## Title
SimQ anchor tolerances come from the measured run spread, not one run

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 4; src 0; layers 1

## Request Summary
Filed by rpg-planner from a lead-planner-u24 finding (12-21). Ubuntu's 8b re-pin found that all 4 `grade_anchors.json` rows it touches were already stale on main. Three of them moved because main moved, not because of 8b. `simq_reanchor` reports that the score tolerance covers only 0.62 to 0.90 of one standard deviation of the k1..k8 offset spread (spread sd up to 0.29). An anchor pinned from the single k0 run therefore goes out of tolerance on almost any world change. R3a and 8b both hit stale rows this way. The first scheduled SimQ nightly (run 50841465212, main 40516c415, 12-21) lists 142 of 891 pillar rows outside their pins with no PR in between, which is consistent with this.

## Scope
- Measure, per anchored pillar row, the k1..k8 spread (mean, sd, min/max) on one main sha, using the existing `simq_reanchor` / audit-rows path. No new runner.
- Propose a pin rule: the anchor is the k1..k8 mean (or k0..k8) and the tolerance is derived from the measured spread, e.g. max(current floor, z * sd), with z chosen so that a no-change control at another main sha stays green. State the false-red rate on that control and the detection power on one known real shift (8b row 4, NARRATIVE +0.074).
- Owner ask, through the lead, before any change to the pins or the tolerance rule. Widening a tolerance is a gate loosening (#1093 7695079193).
- After the owner's yes: re-pin every row from the new rule in one commit, with a table of before/after values and the spread per row. Update the tolerance text in `grade_anchors.json` `_instructions` and in the SimQ audit doc.

## Out of Scope
- Any scorer or weight change.
- The 8b PR's own 4 re-pins. The lead rules those separately; they stay labelled as re-anchors.
- Bisecting the old stale rows (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT).

## Acceptance Criteria
1. A per-row spread table at one named main sha (k1..k8, mean, sd) is in the ticket's stored artifacts.
2. The proposed rule, with a false-red rate on a no-change control at a second main sha and the detection result on the 8b NARRATIVE row, is in the ticket.
3. The owner's decision is logged on #1093 before any pin or tolerance changes.
4. If approved: all rows re-pinned under the rule in one commit, the `_instructions` text updated, the SimQ regression tests green, and the next scheduled nightly shows the out-of-pins count on main falling from 142.
5. If declined: the ticket closes with the measured table and the reason.

## Related Tickets
TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT; TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS; TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED; TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE; TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1.

## Related Docs
docs/testing/regression_policy.md (11b re-anchor worked example); docs/simulation_quality/audit_workflow.md.

## Related Stored Artifacts
None yet.

## Related Code Areas
tests/simulation_quality/fixtures/grade_anchors.json; tools/test_architecture/simq_reanchor.py; tools/test_architecture/simq_audit_rows.py; tools/rpg_measure/simq_nightly.py.

## Assumptions / Open Questions
- The k1..k8 offsets perturb enough to measure real run-to-run spread (see TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED; if offsets only perturb the runtime seed, the spread may be understated).
- Whether the letter-band check (±1 grade) also needs a spread-based rule is left to the owner ask.

## Durable state, lifecycle and clocks
No simulation state. The anchor file is a test fixture; its rows are replaced as a whole in one commit.

## Problem
Each pin comes from one run (k0), while the tolerance is a fixed fraction (max(0.05, 0.20*|score|)). The measured run-to-run spread is larger than that tolerance for many rows, so anchors go stale without any behaviour change, and real PRs have to carry unrelated re-pins.

## Approach
Measure the spread once, propose a spread-based pin rule with its false-red rate and detection power, ask the owner, then re-pin in one commit.

## Revert Path
Revert the single re-pin commit; the old pins and tolerance text come back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
