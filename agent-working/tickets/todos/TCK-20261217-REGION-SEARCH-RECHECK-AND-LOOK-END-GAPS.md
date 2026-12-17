---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS
phase: open
date: 2026-12-17
tags: []
---

# TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS

## Title
A region search can re-mark a swept region without looking, and a look may stall or be pulled back

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 30-80; layers 1

## Request Summary
A fresh-eyes review of S3 (PR #1154, TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES) found these gaps in the region
search (`lead_search.py`, `told_area.py`). rpg-planner ruled them out of that PR. No gate world reaches the region search today
(0 walks, 0 looks; q74 AREA spy), so they are owed together with the first real trigger: cognition C2/C3 opening a material need
(acceptance lines in TCK-20261207-COGNITION-C2-... and C3-...). Filed by rpg-planner 2026-12-17.
1. **Recheck vs forget (confirmed by reading):** look marks stay in `swept_cells` for `search_cell_forget_ticks` (2400), but the
   recheck window is 600. A retry of a fully swept region finds no unswept cell, stands about 200 ticks, and marks the region
   searched again without looking.
2. **An unmarkable cell (suspected):** a cell that cannot be marked (dark, unreachable) may hold the whole look.
3. **A stale target (suspected):** after a look ends, the project's old `target_position` may pull the subject back.
4. **A coordinate lead can preempt a region search for ever (found by lane A on S3 head 975af9586, added 12-17):** `selected_lead`
   returns a coordinate (PRECISE) lead first in lead order over a held region, and `_taken_up` returns True for every coordinate
   lead. The only end is the arrival check (`intelligence.py` ~313-359: within 1 tile and no hostile -> contradiction demotes it to
   a region lead). It stays first when (a) its tile is never reached, (b) a hostile is seen on arrival (never rechecked), or
   (c) it is EXHAUSTED by `lead_contradiction` (certainty is not read for coordinate leads; main did the same before S3).
5. **Leads written without state name nowhere (latent, #1154 review 7798983402):** `process_rumor`, `LeadService.create_lead` and
   `normalize()` call `without_coordinates` with no state, so a coarse lead gets neither a coordinate nor a region. No production
   caller today; any future caller writes dead leads silently.
6. **Readers disagree on the material on edge ticks (suspected, low, same review):** `_selected_key` takes the first unresolved
   material blocker, `intelligence.py` also drops blockers removed this tick, `ResolveBlockerScorer` drops suppressed ones; the
   material whose give-up clock runs can differ from the one walked on those ticks.

## Scope
1. Make the recheck and forget windows agree, so that a recheck finds cells to look at again, or so that a region whose cells are
   all still remembered is not "searched again" at all. Choose one rule; no per-case exception.
2. Confirm or rule out 2 and 3 with a unit test each, and fix any that is confirmed.
3. Tune `lead_search_give_up_ticks` (800, unmeasured, set in #1154: the absolute budget from `sought_tick` after which a selected
   region search gives up without being marked searched) against real walks once C2/C3 produces them.
4. Gap 4: an EXHAUSTED coordinate lead is not taken up (one rule for all leads, no per-case exception), and a coordinate lead
   that cannot be reached or confirmed ends by the same kind of budget as a region search. Measure it: it changes every coordinate lead.
5. Gap 5: a coarse lead always names its region, or the writer refuses to write it (state required); unit test per writer.
6. Gap 6: one shared reader picks the sought material for all three callers; unit test on a removed and a suppressed blocker.
7. Docs: the knowledge-information world rule and the S3 divergence entry (2.274 or 2.275, whichever S3 lands as).

## Out of Scope
- The search clock rule (a clock advances only while the subject is in the region and doing that search's walk or look). It is
  fixed in #1154.
- Opening material needs (cognition C2/C3).

## Acceptance Criteria
- A retry of a fully swept region inside the forget window either looks at cells again or is not counted as searched; unit test.
- Gaps 2 and 3 are each confirmed or ruled out by a unit test, and confirmed ones are fixed.
- Gap 4: an EXHAUSTED coordinate lead never selects (unit test); a coordinate lead whose tile is unreachable, or that saw a
  hostile on arrival, stops preempting a held region within a bounded number of ticks (unit test); the 2.275 limits sentence is
  removed or narrowed.
- Once C2/C3 triggers region walks in a gate world: no region is marked searched with zero looks (spy count).

## Related Tickets
- TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (S3, PR #1154)
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP, TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION
- TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS

## Related Docs
- docs/world_rules/knowledge-information.md, docs/guidelines/intentional_divergences.md (the S3 entry)

## Related Stored Artifacts
- The PR #1154 review notes.

## Related Code Areas
- src/systems/strategic_systems/ (lead_search.py, told_area.py), the region-search settings in data.

## Assumptions / Open Questions
- Which rule fits better for 1: a shorter forget window, or "all cells remembered means already searched"? To be decided in the plan.

## Durable state, lifecycle and clocks
The region search records and `swept_cells` (existing typed state). This ticket changes their timing rule, not their shape.

## Problem
A retry can mark a swept region searched without looking, and a look may stall on an unmarkable cell or be pulled back to an old
target.

## Approach
Make one consistent recheck/forget rule, and confirm or fix the two suspected gaps with unit tests.

## Revert Path
Revert the ticket's commits; the data values return with them.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
