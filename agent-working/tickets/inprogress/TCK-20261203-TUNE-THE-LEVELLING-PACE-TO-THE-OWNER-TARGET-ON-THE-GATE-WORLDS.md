---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS
phase: open
date: 2026-12-03
tags: [progression, calibration]
---

# TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS

## Title
Tune the levelling pace to the owner's target on the gate worlds

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Levelling step 3 of 3. Owner Q2 A "steady", #1045 7367991071. Filed by rpg-planner.

## Scope
- Measure the levelling pace on the 15 gate cells (the trace v3 cell set) after step 2.
- Tune only the data values from step 1 and step 2 toward the target:
  - an active fighter reaches level 2 in about 1 game day, and level 3-4 in a 5000-tick run;
  - most bodies that fought gain some XP;
  - no body reaches level 5.
- Report the result with a works/doesn't signal and a revert path, the previous data values.

## Out of Scope
- Any src change. If tuning can't reach the target with data alone, stop and report to rpg-planner.
- Combat balance. Reach numbers stay information only and never block (owner 11-26).

## Acceptance Criteria
1. Every measurement run has its own S9 recorded by lead-planner-u24 first, and each push its own S10.
2. The result table, per cell, shows: bodies that fought, the share with XP > 0, time to level 2 for the top fighters, the max level, and the count at level 5 or above.
3. The values change only in data/. The ticket records the old and new values.
4. The correctness-bar tests from step 2 still pass.

## Related Tickets
Parent TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS; steps 1 and 2.
Follow-ups (owner #1045 7398417703, filed by rpg-planner): TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL (the C-drift);
TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3 (B2 failed, urban 0/5).

## Related Docs
docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml.

## Related Stored Artifacts
Trace v3 scripts and result in /mnt/data2/rpg-measure/v3_trace_v3/ (tabulate_v3_levels.py 74803c67, which can be reused under a new S9).

## Related Code Areas
data/ only.

## Assumptions / Open Questions
- "1 game day" means about 2500 ticks (5000 ticks ≈ 2 game days, per the ask). Corrected at planning: TICKS_PER_DAY = 2400 (src/core/calendar.py:10), so 1 day = 2400 t.

## Durable state, lifecycle and clocks
None.

## Problem
With fight XP in, the pace still needs to be set to the owner's target.

## Approach
Measure, adjust the data values, then measure again. Use a small number of iterations, each with its own S9.

## Revert Path
Restore the previous data values recorded in this ticket.

## Implementation Notes
Plan, investigation and test_plan: agent-working/staging_artifacts/TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS/ (plan reviewed by
rpg-designer, drafts/rpg-designer-levelling-step3-plan-review.md ab774e72; revised at 64cf0c07). Kit: evidence/levelling-pace-kit (local only), last commit
6b8461a6ca8dd0935921a74239522d7734f45cc7; run copies in /mnt/data2/rpg-measure/levelpace/kit/ (launcher 8f8800f1, run 26c22515, tabulate 1aa45987,
selfcheck e2f360c8, breadth info 327312ce). Every round ran under its own S9 (lead, #1045) and rpg-planner's HOST GO; each archive tree was deleted after its
result reached the lead (owner O2, #1045 7381041879), the outputs kept under /mnt/data2/rpg-measure/levelpace/<round>/out/.

**Owner rulings.** D1 = (a) "level 3 by the run end; level 2 well within a day" (#1045 7381041879, with O1 a ceiling on the moved test literals and O2 the
per-round tree delete). Final values: "Round 1 interim + tickets" (#1045 7398417703).
**rpg-planner rulings.** The quiet-window rule reads the raw blow stream (designer BLOCKER 1); the active fighter is chosen from all bodies and judged by its
highest level reached (BLOCKER 2); a fight-balance stop; the judged-cell set is fixed at I0 (all 15, i0/out/judged_cells.txt 9a00dace); at I1, k scales the
CURRENT fight_xp_base (plan section 5); "closest B2" = the B2 cell count.

**Values per round** (data/content/progression/progression_settings.yaml; everything else unchanged):
| round | commit | fight_xp_base | kill_xp_bonus | fight_quiet_ticks | tabulation (sha256) | verdict, reading (a) |
|---|---|---|---|---|---|---|
| I0 (main, step 2) | 64cf0c077 | 5 | 10 | 30 | 6a2bd2d62099189b396f439a96e19503f31a1746e0470d19dedb8f7de433b7af | B1 F, B2 F (0/15), B3 P, B4 P |
| I1 | 8ffc250c2 | 25 | 50 | 40 | 3b6d4e5b63bcabfe8b43f99a1284dfcb2dde1d394f3bbf6f98bb08a61e7ccb15 | B1 P, **B2 F (8/15)**, B3 P, B4 P |
| I2 | ce10dbc83 | 41 | 82 | 40 | c0211bd4abbcf27db49e4037ecb82d336f2a938518c193ee201cf08f8f65aecf | B1 P, B2 F (9/15), B3 P, B4 P |
| I3 | e606fa103 | 42 | 84 | 50 | 0e4c6f5fd67c4e1865342090ad9cd654daba8fefee0460462c457ab87d37dfb1 | B1 P, B2 F (9/15), **B3 F** (frontier s44 e30 level 5, 1895 XP) |
Every round: untraced 0 and balance mismatches 0 in all 15 cells; selfcheck rc 0 (I0 5 band mutants, I1 8, I2 7, I3 7; the skips were bands the real
control failed). I3 is the pre-registered SPREAD STOP (B3 fails in one cell while B2 fails in others) and the last allowed round; by the plan's rule the best
round was I2. The owner chose to land **I1 as interim**: fight_xp_base 25, kill_xp_bonus 50, fight_quiet_ticks 40 (commit 89c07292; byte-equal to 8ffc250c2
apart from the comments).

**What the rounds showed.** B2's shortfall is structural: the urban active fighters survive 2-5 fights and often die early, so they stay at level 2
(urban 0/5 at I1 and I2, 1/5 at I3) while a scale on the amounts pushes the frontier/crowded goblin leaders toward level 5. The measured time ratio
level 3 / level 2 for active fighters is median 1.99 (I1), 1.77 (I2), 1.61 (I3), far below the steady-rate arithmetic's 6.6. The quiet-window rule picked
W=40 at I0 and I1, 50 at I2, 35 at I3.

**Breadth information (not bands; rpg-designer's urban read 5457c8b1, F-a), pooled per world**, i1/i2/i3 breadth_info.out (83b7536e / c8a782d8 /
16329b73): fighting survivors at level 2+ at I1: crowded 15/20 = 0.75, frontier 35/52 = 0.673, urban 29/57 = 0.509; bodies that reached level 2 within their
first fight at I1: 19 / 14 / 9 (I2: 42 / 49 / 21). This is the C-drift the owner named.

**Known limits, landed as stated (owner 7398417703):**
- B2 (level 3-4 in at least 2/3 of judged cells) FAILED, 8 of 15 at the landed I1 values; urban 0 of 5 for lack of fights
  (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3).
- C-drift: 75% / 67% / 51% of fighting survivors (crowded / frontier / urban) are at level 2+ at the run end, with 42 first-fight level 2s at I2's amounts
  (19 / 14 / 9 at I1's); one kill of a larger-band body can be worth a level (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL).

**Revert (data only):** restore fight_xp_base 5, kill_xp_bonus 10, fight_quiet_ticks 30 (the a0f5e471b block, plan section 6) and the moved test literals.

## Test Summary

## Files Changed

## Completion Summary
