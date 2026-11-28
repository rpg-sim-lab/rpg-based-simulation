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
Filed by rpg-planner on 2026-11-28, deferred, from rpg-designer's births run v3 read (.claude/handover/drafts/rpg-designer-births-run3-read-v2.md, sha256 65d179f7, which corrects 5bdb2625's death and rising lines). The births own-job (GO #715 7234406943) measured frontier_living_world s42 over 5000 ticks. 34 of 62 bodies died (29 of them source-species corpses), yet risings were 0, which is expected by content (see Scope), not a defect. R1-R4 were NOT MEASURED ("not exercised here"; the kit's mechanical bar_status STOP, births_run.py:133). The births bars passed, and owner 7186989213 accepts a works signal plus a follow-up. This ticket is that follow-up.

## Scope
- Preferred (lead-planner-u24, accepting read v2): an INTEGRATION TEST that forces a rise through the real apply path (rise chance forced to 1 in a fixture) and asserts what R1-R4 assert, so it runs in CI permanently. A forced-rise measurement run only if a test can't reach the rise step.
- Fallback (rpg-designer read v2, 65d179f7): a FORCED-rise run, the way coin/boss forces boss:K, so R1-R4 are exercised without waiting on chance. By content a natural rising is rare: undead_rising rise_chance_per_check 0.002 per 30-tick check, and a corpse decays 100 ticks after death (apply_plan.py _body_of), so each corpse gets 3-4 checks. The v3 cell had 29 source corpses (human 20, goblin 9), so about 0.17-0.23 expected risings and P(0) of about 0.8.
- Run the births kit's R1-R4 there under its own S9 record.

## Out of Scope
- Any change to the rising mechanics themselves.
- Re-measuring the births bars that already passed.

## Acceptance Criteria
- An integration test forces a rise (chance 1) through the real apply path and passes R1-R4's assertions; OR, only if no test reaches the rise step, R1-R4 measured on a forced-rise run with risings > 0.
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
- The forced-rise shape and the cell: the designer picks them.

## Durable state, lifecycle and clocks
- None (measurement only).

## Implementation Notes
- Not started. SKIPPABLE kit note from the designer: give births_run a run-root redirect (like the calibration kit's) so it stops writing data/runs into the frozen tree. Also fix the kit's DeathWatch.after_tick tick-equality filter (it dropped every death in v3, so check 3 was NOT MEASURED), with a test on a real kernel step where a body dies (SKIPPABLE, evidence branch).

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- None.
