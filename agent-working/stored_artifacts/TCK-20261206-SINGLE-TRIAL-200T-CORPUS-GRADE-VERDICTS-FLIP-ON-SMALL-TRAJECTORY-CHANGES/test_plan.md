---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
artifact_type: test_plan
tags: [testing, corpus, calibration, determinism]
---

# Test Plan

*Written at close, 2026-12-10, from the ticket record and #1045 evidence.* Nothing here was written before the work; the ticket's Implementation Notes carry the same evidence in full.

## Proof Plan
- level: host measurement (determinism check, 8-offset spread) and the slow corpus tests.
- proof kind: measured spread against the shared tolerance (max(0.05, 20%), +/-1 grade).
- oracle source: the measured runs, the owner's answer 7539158794, rpg-planner's conditions (7453327418).
- expected effect: the six seed-dependent rows stop flipping with the seed; no tolerance is widened to absorb noise.
- selected commands: the kit driver at evidence/single-trial-spread-kit (23ead9a60, later 4469e8a7e) and, for the landing, the child ticket's readers (313 passed, 6/6 slow corpus passed).

## Outcome
All five ACs met; see the ticket and TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN.
