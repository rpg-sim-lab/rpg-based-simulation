---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
artifact_type: plan
tags: [testing, corpus, calibration, determinism]
---

# Plan

*Written at close, 2026-12-10, from the ticket record and #1045 evidence.* Nothing here was written before the work; the ticket's Implementation Notes carry the same evidence in full.

## What was done
1. AC1 (12-07): two isolated same-sha runs of FLW s42 200t under audit_mode, compared on every pillar: MATCH, no leak (S9 #1045 7468972101 / 7468983742; result 7469012678).
2. AC2 (12-09): 8 runtime-seed offsets per key for the 11 grade tests, on a fresh archive of main db574c48b (S9 7525155287; positive control OK; 88 runs + 1 repeat, all exit 0).
3. AC3 (12-09): per-row proposal to the owner (ask 7539047563); owner answer 7539158794, "Re-anchor to 8-seed mean (Recommended)".
4. AC4: the FLW s42 SOCIAL known-red entry went in under this ticket with the escorts PR (#1076, bc84b796b; owner 7457466703).
5. AC5: the approved test changes were dispatched as TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN, which closed in the same PR as this ticket and retired the entry.
