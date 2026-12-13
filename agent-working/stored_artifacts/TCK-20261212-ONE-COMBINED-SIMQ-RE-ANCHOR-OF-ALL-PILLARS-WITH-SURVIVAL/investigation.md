---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
phase: done
date: 2026-12-13
tags: []
artifact_type: investigation
---

# Investigation: what moved and why

Written at close, from the ticket, the run records and the planners' messages.

- Drifting cells were first dated from CI's grade-anchor job logs (`drift_rulings.tsv`).
- 61 cells had no cause. 2 pass the old anchor at offset 0 and stay held. 59 were run on up to 22 trees against the old anchor (`dating_crossings.tsv`, column `crossings`; `dating_rulings.tsv` is what was applied).
- Both COGNITION cells that changed grade band read B or C because of #1072, the scorer correction.
- The six cells that never pass are older than the oldest tree measured (cb4f95015).
- `provenance.tsv` is the ruled table: every cell with its old and new value, seed flag, cause, sha and run ids.
