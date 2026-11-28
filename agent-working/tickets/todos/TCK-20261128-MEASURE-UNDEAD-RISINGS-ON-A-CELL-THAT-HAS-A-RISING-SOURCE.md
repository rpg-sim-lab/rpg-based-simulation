---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE
phase: open
date: 2026-11-28
tags: [lifecycle]
---

# TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE

## Title
Measure the births kit's risings bars (R1-R4) on a cell that has a rising source.

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-28, deferred, from rpg-designer's births run v3 read (.claude/handover/drafts/rpg-designer-births-run3-read.md, sha256 5bdb2625). The births own-job (GO #715 7234406943) measured frontier_living_world s42 over 5000 ticks. That cell had 0 deaths and 0 corpses at t0, so no rising source could exist, and R1-R4 were NOT MEASURED ("not exercised here"; the kit's mechanical bar_status STOP, births_run.py:133). The births bars passed, and owner 7186989213 accepts a works signal plus a follow-up. This ticket is that follow-up.

## Scope
- Pick a cell (world, seed, ticks) that has a rising source: deaths or corpses, plus a kind that rises (corpse, dark magic or graveyard origins).
- Run the births kit's R1-R4 there under its own S9 record.

## Out of Scope
- Any change to the rising mechanics themselves.
- Re-measuring the births bars that already passed.

## Acceptance Criteria
- R1-R4 measured (not vacuous) on a cell with risings > 0, each with a PASS/FAIL count.
- If no gate world produces a rising within a practical run length, say so and record it as a known limit instead.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- overlap scan: none known.

## Related Docs
- docs/world_rules/scenarios/magic-supernatural-batch-12.md (MAG-S23)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/births_run2/out_births_evidence_v3/summary.json (sha256 a58ef1c5)

## Related Code Areas
- tools/rpg_measure/births_run.py (bar_status, the R1-R4 bars); the rising path in src lifecycle

## Assumptions / Open Questions
- Which gate world and seed has a rising source: the designer picks it.

## Durable state, lifecycle and clocks
- None (measurement only).

## Implementation Notes
- Not started. SKIPPABLE kit note from the designer: give births_run a run-root redirect (like the calibration kit's) so it stops writing data/runs into the frozen tree.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- None.
