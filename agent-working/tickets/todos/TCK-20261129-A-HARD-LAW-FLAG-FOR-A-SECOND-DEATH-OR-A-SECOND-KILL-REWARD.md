---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261129-A-HARD-LAW-FLAG-FOR-A-SECOND-DEATH-OR-A-SECOND-KILL-REWARD
phase: open
date: 2026-11-29
tags: [combat, lifecycle]
---

# TCK-20261129-A-HARD-LAW-FLAG-FOR-A-SECOND-DEATH-OR-A-SECOND-KILL-REWARD

## Title
A hard-law flag fires on a second death transition or a second kill reward for the same victim

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-29 from rpg-designer's Q3 ruling (18ce869c): no silent dedupe at apply, because that would hide the next phase that breaks "a kill is final within the tick". Add a hard-law flag instead. SKIPPABLE, but recommended: it's the signal for the movement fix, and one gate run then settles the designer's Q1 class (A) for every phase.

## Scope
1. A check that flags:
   - (a) a death transition onto a body that already has a death record;
   - (b) more than one KILL_REWARD (ResourceTransferIntent transfer_kind KILL_REWARD) for the same victim (source_id), across all ticks.
2. Home: src/observability/hard_law_monitor.py (HardLawMonitor; it holds the existing per-tick invariant checks, inspected). If its inputs (the state only) can't see the update's transfers, say where it attaches (the kernel post-commit, beside the monitor) and keep it report-only, like the existing violations.
3. Tests:
   - each flag fires on a crafted double;
   - neither fires on a single kill;
   - a mechanic_scenarios invariant over one short world shows zero after the movement fix.
4. Docs: docs/observability (hard laws) and the infrastructure ledger.
5. Added 2026-11-30 (owner #715 7267456237, from an external review of #1024): a test that a dead body can't become an attack target or an active threat through `perceives(..., include_dead=True)`.
   - The sites that pass include_dead=True are the held-target checks: src/engine/tactical_objective.py:134 (`_held_target_unperceived`) and src/ai/goals/perceived_view.py:30 (`held_target_perceived`). Also the grief and danger-salience reads, via `perceived_nearby(..., include_dead=)`.
   - The test: with the held target dead and in reach, no attack is chosen against it and it isn't counted as a present or acting hostile (`present_threat_to`, the hostile lists).
   - It's a test only, unless it fails. Then it's a HARD finding, reported to rpg-planner before any fix.

## Out of Scope
- Any dedupe or fix in the apply path.
- Gating CI on the flag (report-only first).

## Acceptance Criteria
- The flag fires on the pre-fix double-kill shape (main plus a scripted flee, or the 3b head before the movement fix) and is silent after it. Executed.

## Related Code Areas
- src/observability/hard_law_monitor.py, src/core/conservation.py (:205-216), src/engine/kernel.py (post-commit)

## Assumptions / Open Questions
- Whether a per-run set of victims with a death record is acceptable state for the monitor. It's observability, not durable sim state; plan time says.

## Related Tickets
- TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (the movement fix, owner X1 #715 7256876041)
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025, divergence 2.230)
- overlap scan: search_docs and graphify on the same-tick kill family (see the movement ticket). Nothing open covers it.

## Related Docs
- docs/mechanics/02_combat_laws.md (A Kill Is Final Within The Tick), docs/guidelines/intentional_divergences.md 2.230
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (sha 18ce869c)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_merge2/probe_xp*.py, probe_c.py (lane A, executed)

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
