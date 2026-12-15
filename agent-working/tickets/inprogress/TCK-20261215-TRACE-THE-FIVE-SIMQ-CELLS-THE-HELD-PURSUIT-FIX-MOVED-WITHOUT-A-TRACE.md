---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE
phase: inprogress
date: 2026-12-15
tags: [simulation-quality, combat]
---

# TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE

## Title
Trace the five SimQ cells that the held-pursuit fix (#1139) moved without a trace, before the ONE re-anchor pins them

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner condition on merging #1139 (#1093 7740267040, 2026-12-15): rpg-planner files a ticket that traces the 5 untraced SimQ cells, and it closes before the ONE re-anchor pins them. The cells and their moves, as #1139 measured them (head b63b86b11 against main b18564299):
1. urban s123 500t COMBAT .215 -> .180: UNTRACED. The draw diverges after about t116 (kills 9 vs 10; combat_resolved 10 vs 13; xp_granted 20 vs 27; level_up 2 vs 5).
2. urban s123 500t PROGRESSION 1.16 -> .75: already OUT, UNTRACED.
3. urban s42 1000t ECONOMY .389 -> .345: OBSERVED, not traced.
4. urban s42 1000t SURVIVAL, no data at off0 (6 of 8 offsets scored): partly traced (meal_eaten 9 -> 2, below min_events 3; kills 5 -> 20), otherwise UNTRACED.
5. crowded s123 200t COMBAT .40 -> .46 (up): OBSERVED, not traced (more hits).
Killers are not in the scored events, so #1139's traces were partial.

## Scope
1. For each cell, a paired trace at the #1139 merge commit against its parent on main (b18564299 or the actual parent). Name the first diverging tick and event, and the decision that differs: which body, which task, and whether it is the held-pursuit re-decision, STALEMATE_BREAK, approach memory or something else. Include killers (attacker ids) from the raw events, not only the scored events.
2. For each cell, a one-line cause, labelled traced, partly traced (what is missing) or still untraced (what was tried). Check each cause against the known follow-ups: TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND, TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS (approach memory on kiting) and TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX.
3. Hand the results to the ONE re-anchor ticket: per cell, whether the move is the intended effect of the fix (re-anchor, recording-rule label) or a defect (HOLD the cell and file or extend a fix ticket).

## Out of Scope
- Any src or tuning change. Defects found get their own tickets.
- Re-anchoring (the ONE re-anchor ticket does that).
- The cells #1139 already traced (urban42_200t SOCIAL, urban42_1000t SOCIAL cooperation).

## Acceptance Criteria
- All 5 cells have a named cause and a label (traced, partly traced or untraced, with the reason). Evidence labels say inspected, executed or validated.
- Each cell has a re-anchor-or-HOLD recommendation, recorded in this ticket and in the ONE re-anchor ticket's Assumptions.
- The trace runs used the host slot (rpg-planner), and their run data is cleaned by run id.
- Closed before the ONE re-anchor commits any of these 5 cells.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (PR #1139; the change being traced)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (blocked on this ticket)
- TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND
- TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS
- TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX

## Related Docs
- docs/simulation_quality/
- PR #1139 body, "SimQ" section (the cell table)

## Related Stored Artifacts
- The #1139 q44 SimQ arms and the pair_spy outputs (lane A, /mnt/data2/rpg-measure/held-pursuit/)

## Related Code Areas
- src/engine/tactical.py, src/engine/candidate_selector.py, src/core/approach_memory.py (read only)
- tools/rpg_measure/ (trace kit)

## Assumptions / Open Questions
- Owner condition #1093 7740267040: merge now, trace first, and this closes before the re-anchor pins these cells.
- Runs at 500t and 1000t: rpg-planner assigns the host slot (u24 or ubuntu) at dispatch.

## Durable state, lifecycle and clocks
N/A: an investigation, no state change.

## Problem
Five SimQ cells moved with the held-pursuit fix and have no causal trace, so re-anchoring them could pin a defect.

## Approach
Paired traces at the merge commit against its parent, one cause per cell, and a re-anchor-or-HOLD recommendation for each.

## Revert Path
None needed: no code change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
