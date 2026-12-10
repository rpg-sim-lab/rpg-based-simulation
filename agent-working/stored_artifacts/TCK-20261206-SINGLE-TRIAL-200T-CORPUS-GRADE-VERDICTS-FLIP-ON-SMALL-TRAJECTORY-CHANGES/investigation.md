---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
artifact_type: investigation
tags: [testing, corpus, calibration, determinism]
---

# Investigation

*Written at close, 2026-12-10, from the ticket record and #1045 evidence.* Nothing here was written before the work; the ticket's Implementation Notes carry the same evidence in full.

## Findings
- The stability tests run one trial under audit_mode, and same-sha runs are identical (81 of 81, regression_policy §11b; re-confirmed at AC1). The sensitivity is to legitimate small changes, not noise.
- Across 8 seed offsets: 3 rows are off their anchor on every k (a moved value, each with its own owner), 6 rows cross the band edge (the K-seed mean candidates), 2 rows are stable (urban s123 500t COGNITION, urban s42 200t SOCIAL). The widest spread is urban s123 1000t SOCIAL (sd 6.65).
- The engine fingerprint did not separate FLW s42 k=1 from k=2 while the pillar vector did: TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY.
- After S2a (main cbe8613c4) the FLW s42 SOCIAL 8-offset mean is 72.03 (sd 0.08, 8 of 8 S) against 74.37 (sd 4.11) before; the jump past the 57.315 anchor first appeared on the escorts head (#1045 7453086617), before S2a.
- Evidence ids: the ticket's Implementation Notes (AC1 to AC3). Raw outputs: /mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/ (outside the repo).
