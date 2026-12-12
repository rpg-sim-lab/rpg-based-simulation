---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS

## Title
SimQ event weights become one data row per event with category defaults, per-pillar rate normalisation, a contribution cap and a missing-row check

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Owner #1093 7608142489: light re-balancing with a simple structure, not balanced grades. Audit (TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR, lane B 743c0a2a1, inspected): all 150 rule weights sit in config/simulation_quality/scoring_weights.yaml; positive weights were multiplied after the fact (x2 to x5) to reach A; there is no score cap; six rule keys repeat across pillars; 14 rules have no literal emitter. Owner decisions #1093 7608097334 and 7608108357 (SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades). Filed by rpg-planner.

## Scope
1. One data row per event: pillar, category, weight. Category defaults, so most events carry no number of their own.
2. Per-pillar rate normalisation, so a new event does not inflate its pillar.
3. A per-event contribution cap.
4. A check that fails on an emitted event type with no row, and lists rules with no emitter (the 14 dead rules: settle each with a run, then keep with an emitter or delete).
5. A one-time 8-seed re-anchor of the grade bands after the switch. No per-weight fine-tuning.

## Out of Scope
Balance tuning of individual weights. Known places, search, work, shops, inns and reflexes (separate gap tickets after #1098 lands).

## Acceptance Criteria
- The structure lands; the missing-row check is green; dead rules are settled; anchors are re-made with the 8-seed method and named in the PR.
- Every new event has a weight row and an event-ledger doc entry. The PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-PILLAR-METADATA-COMES-FROM-A-DATA-TABLE (child, PR1b: pillars table and TableScorer, closed with #1100)
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- The audit's investigation.md (on landing)

## Related Code Areas
- src/simulation_quality/, src/observability/, config/simulation_quality/

## Assumptions / Open Questions
- Ordered after the weights ticket where practical.

## Durable state, lifecycle and clocks
None beyond the run-ledger counters (per run, reset at run start).

## Problem
SimQ cannot see these behaviours, or sees them only as grades.

## Approach
Events plus event-data checks, then pillar wiring.

## Revert Path
Revert the slice PR.

## Implementation Notes
Step 1 (PR #1099): rows file, loader, missing-row check, AST rule-key read, build-time check. Review triage (rpg-planner, fresh-eyes): fixed the blind emitter check (typed defaults and QualityHub translation); corrected no_emitter_events from 13 to 2 (attrition_threshold_crossed, camp_constructed); loader refuses unknown pillar, duplicate row, mixed legacy/rows, unknown top-level key, empty rows; a scorer key with no row fails at build. Step 2: the unread-row detection is now syntax-tree based (done early); no rule is deleted on a text verdict.

Steps 2-4 (2026-12-12, rpg-planner approved the formula): category defaults (63 of 140 rows carry no number of their own; no weight changed); cap 40 / violation 50 (binds on no event of the 81 anchor runs); pillar score `(positive x V0/V + negative) / ticks` with `reference_volume` per pillar, `rate` on added positive rows, `baseline: true` on the existing ones; the loader logs a pillar whose added rows take V above 2 x V0; 15 unread rows deleted; COGNITION `subjective_divergence` is kept as the reserved key of #1072. The one row where the cap can bind in play is `xp_active` (an XP grant of 90 or more). No row has been added: no score moved in the 81 anchor runs (no re-anchor), and a single XP grant of 90 or more now scores at most 40. INFORMATION text corrected (rpg-planner ruling: no scorer change). SOCIAL's imbalance stays. Categories use routine 2, notable 4, significant 10, milestone 20, landmark 40, minor_fault -2, fault -10, dormancy -15, violation -30 (the earlier plan's numbers were changed to the most common existing values). Rules that cannot fire (attrition_spiral, extinction_degenerate, natural_lifecycle, persistent_structure) are kept and commented in the rows file.

## Test Summary
PR1b (#1100): pin ruling by rpg-planner 2026-12-11 (12-10 rules): scope_files 413 to 414 for src/simulation_quality/scorers/table.py; unbound_files 276 to 277 (no SimQ scoring entry in registries/mechanisms.yaml to bind it; candidates stay 67). Checked with the one test file locally (14 passed).

## Files Changed

## Completion Summary

### Dead-rule list for the step 2 run-based settlement (added 12-11 from the #1102 review)
- WORLD `natural_lifecycle` (events: demographic_mortality, weight +2.0): the event has no producer in a real run (nothing fills StateUpdate.entities_remove; bodies die in place), so the rule never scores. Settle from run evidence in step 2 (delete, or keep for a future remover), not on this text verdict.
