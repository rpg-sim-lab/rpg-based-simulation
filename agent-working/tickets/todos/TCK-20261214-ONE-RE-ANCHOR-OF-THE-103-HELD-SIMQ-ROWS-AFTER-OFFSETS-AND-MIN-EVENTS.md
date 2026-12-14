---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS

## Title
One re-anchor of the 103 held SimQ rows (81 FACTION + 22 score/no-score flips), after the offsets and min_events tickets land

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner #1093 7691408432 (amends 7690021739): the 103 held rows stay at their committed anchors until both the offsets ticket and min_events land, then ONE re-anchor. Inputs, all owner-approved:
- The recording rules from TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS (#1131): keep k1..k8 and the mean; each one-outcome cell is ONE observation ("1 outcome in 8") with no spread claim; multi-outcome cells keep their distribution plus scored and distinct counts. Owner approval: #1093 7695290727.
- min_events stays 3; measured straddling cells get the typed "at_the_line" status, with a report-only list on every compare (TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS). Owner approval: #1093 7695079193.

## Scope
1. Measure the 103 cells (offset 0 + k1..k8) on the main that holds #1128 and the min_events change. Do not reuse the pre-#1128 FACTION rows.
2. Record them by the rules above; re-derive at_the_line from this measurement.
3. Commit the anchors in one change, with a provenance table.

## Out of Scope
- Perturbing the start (TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED).
- Any anchor outside the 103 held rows.

## Acceptance Criteria
- All 103 rows are re-anchored once, each with its recording-rule label, and the at_the_line set is re-derived and listed.
- The grade-anchor drift check is green on the merge head.
- The PR cites owner #1093 7691408432, 7695290727 and 7695079193.

## Related Tickets
- TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (done; held the rows)
- TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS (#1128)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- Stored artifacts of the offsets ticket (held_join.tsv) and the #1125 ticket (provenance.tsv, held_22.tsv).

## Related Code Areas
- config/simulation_quality/, tools/calibrate_simq.py

## Assumptions / Open Questions
- Blocked on min_events landing.
- (rpg-planner 2026-12-14, from lane A's min_events review) at_the_line applies only to the 11 cells listed with #1093 7695079193 (counts.out dd580764), as data next to the fixture. Any other straddling cell found by this re-anchor stays HELD, and each held cell goes to the owner via the lead before commit. A large value change on a listed cell is ruled row by row here.
- Known limit (testing-planner, min_events review): a key with a live no-data at_the_line cell computes overall over one pillar fewer than its anchor, and no_data_sets_equal calls the two equal. No gate reads it today; if a gate starts to, it needs a fix first.

## Durable state, lifecycle and clocks
N/A: anchor data only.

## Problem
103 SimQ rows are held at stale anchors.

## Approach
One measured re-anchor on current main, using the owner-approved recording rules.

## Revert Path
Revert the anchor commit; the previous anchors return.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
