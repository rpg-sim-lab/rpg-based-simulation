---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS

## Title
A behaviour-changing RPG PR re-measures a SimQ anchor sample before readiness

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Measured 2026-12-14 by rpg-implementer with kit df8b2aa9 (evidence/held-simq-cells-remeasure-kit b4f8dc62): q1 on main 5f3a0d0f1 (after #1123, day/night) and q2 on 22a3deb6d (its parent). Table /mnt/data2/rpg-measure/held-simq-cells/drift_table.out (script 79f05db4). 22a3deb6d equals the anchors' f2c89cdaf on all 22 cells; after #1123 offset0 fails 10.
#1123 merged with SimQ coverage stated as 'no SimQ scorer scores those events', and rpg-planner accepted it. The grade-anchor tests skip in CI (no data/calibration), so nothing caught that 10 anchor cells moved out of band on 2 of 81 keys. The other 79 keys are unmeasured after #1123.

## Scope
1. Define the sample: the 2 keys above plus one key per gate world (choose by run cost), offset0 plus the 8-offset spread, compared with the held anchors and bands.
2. Write it into tools/rpg_measure/README.md and the PR template's SimQ coverage line: a PR that changes src behaviour (route R2 or R3) runs the sample on its head and states the result; out-of-band cells are named as known changes or block readiness.
3. One host kit for the sample, reusable by head sha, on an evidence branch.

## Out of Scope
- Making the anchor tests run in CI (needs data in CI; separate).
- Re-anchoring.

## Acceptance Criteria
- The README rule and the PR template line exist.
- The kit runs on a given head and prints a pass/out-of-band table per pillar.
- The next behaviour PR on the rpg track uses it.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
- TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST

## Related Docs
- docs/simulation_quality/current_state.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL (provenance.tsv)

## Related Code Areas
- tools/rpg_measure/README.md, tools/delivery/templates/pr_body.md, tests/simulation_quality/fixtures/grade_anchors.json (read only)

## Assumptions / Open Questions
- Run cost of the sample on this host; whether the GitHub measurement stage (#1124) can run it instead.

## Durable state, lifecycle and clocks
N/A: process and kit only.

## Problem
Behaviour PRs can move SimQ grades silently, because the anchor tests skip in CI.

## Approach
A small anchor sample re-measured on the PR head, with its result as the PR's SimQ coverage.

## Revert Path
Revert the README and template lines.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
Closed on 2026-12-28 without a further build (rpg-planner). Contradicts the rules in force: no reference scores per PR (8110827018), a moved score is no repair target (8052302838), evidence is CI + one scenario + one review (8024911069). No code was written and no test was run for this closing.

## Disposition
WONT-DO

## Disposition Rationale
The owner's rules now say no reference scores per PR. Details in the Completion Summary. Tickets and code read on main 2ce92d372; nothing was run.
