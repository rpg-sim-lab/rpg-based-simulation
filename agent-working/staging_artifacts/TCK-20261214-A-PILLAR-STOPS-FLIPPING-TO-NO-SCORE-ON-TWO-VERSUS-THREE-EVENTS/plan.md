---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
artifact_type: plan
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Plan

1. Count the pillar events near the line over the kept rows (done, investigation.md).
2. rpg-planner decides the rule; the owner is asked only if it changes design direction.
3. Implement with boundary tests (2, 3 and 4 events), then the one re-anchor of the held rows, measured on the main with #1128 and this change.

## Update (2026-12-14, after owner #1093 7695079193)
`min_events` stays 3; straddling cells get an `at_the_line` anchor. testing-planner agreed that this lane edits `tools/test_architecture/simq_{pillar_compare,reanchor,combined_reanchor}.py` and reviews them by comment. One PR: those three, `tools/evaluate_simq.py` (manifest line deferred: card cap #1093 7673971988), the tests and contract section 11.3. No fixture changes; the re-anchor is separate work.
rpg-planner's review points: grade from the mean score; a differing `min_events` fails on a live ok too; a malformed anchor is refused; normal anchors keep their verdicts; the list is always printed and an out-of-range count is report-only.
