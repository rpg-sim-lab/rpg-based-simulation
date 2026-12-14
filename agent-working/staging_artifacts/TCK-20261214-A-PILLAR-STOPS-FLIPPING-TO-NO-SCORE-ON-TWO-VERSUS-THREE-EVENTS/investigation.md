---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
artifact_type: investigation
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Investigation

## The rule
`src/simulation_quality/quality_report.py:140-141`: a pillar has a score when `event_count >= weights.min_events(pillar)`; every pillar is 3 (`config/simulation_quality/pillars.yaml`).

## Step 1: counts near the line
`counts.sh` (3be6d576) under rpg-planner's HOST GO, 2026-12-14: `counts.out` dd580764, `cells.tsv` 79bb5f80 (beside this file). Kept rows of 5f3a0d0f1, offset 0 and k=1..8, 81 keys x 11 pillars = 891 cells.
**Limit: these rows are from before #1128, so every FACTION number here is pre-#1128.**

| Line N | Straddling cells | Scored in all nine | Scored in none |
|---|---|---|---|
| 1 | 6 | 585 | 300 |
| 2 | 6 | 512 | 373 |
| 3 | 11 | 462 | 418 |
| 4 | 10 | 427 | 454 |
| 5 | 8 | 420 | 463 |

At N=3 the 11 straddling cells are all held cells: FACTION 6 (pre-#1128), COGNITION 3, COMBAT 2. A pooled median of the nine would score 3 of them and differs from offset 0 in 1.

## Recommendation (the rule is rpg-planner's to decide)
Keep `min_events = 3`. No line from 1 to 5 removes straddling, and a lower line starts scoring cells on one or two events. A median anchor alone does not stop the flips,
because the gate compares one live run with it. A per-cell anchor status for the straddling cells (live may be no-data, or ok inside the band) would stop them, at the
cost that a real loss of that pillar in those cells goes unseen. That touches `tools/test_architecture/` (compare and reanchor).

Not shown: offsets vary only the runtime seed, so the counts do not say how many cells a later `src/` change could push across the line.
