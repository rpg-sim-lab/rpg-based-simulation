---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-A-SEARCH-TARGET-IS-KEPT-UNTIL-REACHED-OR-INVALID
phase: done
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-A-SEARCH-TARGET-IS-KEPT-UNTIL-REACHED-OR-INVALID

## Title
A search body flips between two look targets and never arrives, and the STUCK check can be blind to it

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by the S2a episode diagnostic on arm a (#1045 7547161721; S9 7546439436; head e518e20ae, branch m1-known-places-carcass-usability). Ruled by rpg-designer after reading table.out lines 1-112 (inspected).

In frontier_living_world s42, human id 11 starved at t2485. For its last 300 ticks the probe was too_dark. Under (a) (the TOO_DARK return moved below rules 0/1), its rule-0 look target alternated between two settlement targets, [15,28] and [10,14], as the nearer one changed with its position. At (25,18) they were 20 and 19 tiles away. It made 7 legs and never arrived, so no arrival mark was written and it never settled.

(a) is being reverted, so the night case goes away on S2a's landing head. The flip itself is target choice without commitment, and it can happen by day.

Filed by rpg-planner on 2026-12-09 from the designer's ruling (relayed in-session, not yet a draft file).

## Scope
1. Target commitment in SEARCH's look and cell target choice (src/ai/goals/opening_steps.py _search_step, src/engine/search_cells.py). A body keeps its current target while it stays valid: unswept, in range, same tier. It re-chooses only when the target is reached or becomes invalid. Where the chosen target lives (a typed field on the search state, not a reason string) is settled in plan.md.
2. The detector: the STUCK count (tests/helpers/search_observer.py; search_stuck_ticks in perception_settings) skips only ticks where SEARCH is actually closed TOO_DARK, not every tick where the probe reads too_dark. Under (a) the two differed and STUCK could not see id 11's oscillation. On the reverted head they are equal again. The rule is written into the observer docstring and a test, so a future night rule-0/1 does not reopen the hole.
3. Tests:
   - two equally near look targets whose order swaps as the body moves: the body reaches the first target;
   - a target that becomes swept or out of range mid-walk is re-chosen;
   - the observer counts a probe-too_dark tick on which SEARCH stays open toward STUCK.
4. Bible 04 (search) and the parity ledger row in the same change.

## Out of Scope
- Re-applying (a) or any night rule-0/1 leg (reverted, designer 2026-12-09).
- The look-near-first rule and its wait bound (S2a).

## Acceptance Criteria
- No body alternates between targets without arriving (unit tests plus one kernel scene that shows the flip on the pre-fix head).
- STUCK counts a search tick by SEARCH's own closed reason, never by the probe alone (test).
- The gate-world hunger and starvation rows (the 11-19 per-day rule) show no rise.
- Test-expectation and pin changes are owner asks.

## Related Tickets
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a; the finding's source)
- TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/known-places/s2a_episode_v1_a/table.out (death id 11 rows)

## Related Code Areas
- src/ai/goals/opening_steps.py, src/engine/search_cells.py, tests/helpers/search_observer.py, data perception_settings.yaml

## Assumptions / Open Questions
- Lines and helper names are from e518e20ae / 998504683 and must be re-checked at plan time, after S2a lands on main.
- Runs need an S9 and pushes an S10.
- Designer label: SKIPPABLE for the S2a merge (the daytime flip is caught by STUCK at 1200).

## Durable state, lifecycle and clocks
If the committed target outlives a tick, it is typed search state with a lifecycle: it is set on choice and cleared on arrival, on becoming invalid, or when SEARCH closes. Named in plan.md.

## Problem
Search re-picks its nearest target every decision, so two near-equal targets make a body walk back and forth without arriving.

## Approach
Nothing is built: counted again on main, a search no longer flips between two targets.

The plan before that: Keep a target until it is reached or invalid; make the STUCK skip rule read SEARCH's closed reason.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Disposition
STALE-PREMISE

## Disposition Rationale
The flip does not show in play any more. Counted on 25f31aec1 over 1,800 ticks: in `frontier_living_world` seed 42 searching bodies changed their target 360 times, 8 of them while the old spot was not searched yet, by seven different bodies; no body went back to the target it had left. In `urban_political` seed 44 14 changes, none of that sort. The case of body 11 came from the night rule that was reverted. The observer part (STUCK) guarded against that same night rule. If a body is seen to alternate again, a new ticket names it.

## Completion Summary
Closed by a count; nothing was built.
