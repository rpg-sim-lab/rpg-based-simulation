---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
phase: open
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL

## Title
Fight XP carries levelling, and the kill bonus becomes small, so one kill is not a level

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Filed by rpg-planner from levelling step 3 (owner #1045 7398417703). Step 2's grant shape pays the kill bonus at 2x the fight grant, so one scale cannot separate the busiest fighters from one-time winners. At the interim values (I1: fight 25, kill 50, quiet 40), 75%/67%/51% of fighting survivors (crowded/frontier/urban) end at level 2+, and 42 bodies reach level 2 within their first fight. At I2 (41/82) one level-1 kill pays a full level and 112 bodies level within their first fight: the owner's rejected option C ('most survivors reach level 2'). rpg-designer: the root cause is the step 2 shape (d81b1e74).

## Scope
- Change the grant shape so that repeated survived fights carry level progress, and a single kill does not. For example a small kill bonus, fight XP that grows with fights survived, or a cap on one brawl's pay.
- rpg-designer writes the design read first. Re-measure on the 15 gate cells with the step 3 kit (evidence/levelling-pace-kit) and its bands, plus the breadth lines.

## Out of Scope
The XP curve (owner (a): the curve stays). Urban fight count (its own ticket). Combat balance.

## Acceptance Criteria
1. Pace (a) holds on the gate cells: level 2 within a day for the active fighter, level 3-4 by the run end, none at level 5.
2. Level 2 within its first fight drops well below I1's 42 (target set in the plan from the designer's read). The share of fighting survivors at level 2+ is below a plan-set line, so it is no longer option C.
3. Every XP point is traced (untraced 0), and the revert is data-only.
4. Any test-expectation change is an owner ask.

## Related Tickets
TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md; data/content/progression/progression_settings.yaml

## Related Stored Artifacts
- /mnt/data2/rpg-measure/levelpace/i{0,1,2,3}/out/tabulation.out (sha256 6a2bd2d6, 3b6d4e5b, c0211bd4, 0e4c6f5f) and breadth_info.out (i1 83b7536e, i2 c8a782d8, i3 16329b73). Executed by lane A under S9s on #1045, verified by rpg-planner and the lead.
- Designer reads: .claude/handover/drafts/rpg-designer-levelling-step3-urban-read.md (5457c8b1), rpg-designer-levelling-step3-c-drift-and-recommendation.md (d81b1e74).

## Related Code Areas
src/progression/combat_xp.py; src/engine/pipeline_phases/fight_record.py; data/content/progression/progression_settings.yaml

## Assumptions / Open Questions
Owner answer #1045 7398417703 ("Round 1 interim + tickets"). Pace target: reading (a), #1045 7381041879.

## Durable state, lifecycle and clocks
None. `XpGrant.factor_sum_cap` rides on the per-tick ResourceTransferIntent only (never checkpointed, read by no digest, checkpoint or event payload); the new key `fight_xp_max_factor_sum` is catalog data loaded at warm.

## Problem
See Request Summary.

## Approach
Design read by rpg-designer first, then plan, then a measured change with a works/doesn't signal.

## Revert Path
Data-only where possible; revert the PR.

## Implementation Notes
Design read: rpg-designer .claude/handover/drafts/rpg-designer-fight-xp-carries-levelling-design-read.md (b8f5a1b4), recommending A + B. Plan reviewed by
rpg-designer (b122fe4f, BLOCKER: the tuning rule completed), kit reviewed (e8f8d080, BLOCKER: an independent grant checker). Staging artifacts:
agent-working/staging_artifacts/TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL/ (plan cbab71c2 after its section 6 amendment).

**The change (A + B).** A new required data key `fight_xp_max_factor_sum` (null = no cap) caps one fight grant: fight XP = fight_xp_base x min(the sum
of the counted opponents' factors, the cap); the kill bonus has no cap. `XpGrant.factor_sum_cap` carries the cap on FIGHT grants (None on KILL), so the
amount recomputes from the grant. The design read's "cap 9.0 = today" was corrected: today's largest sum is 3 x 3.0 x 3.0 = 27.0, so the revert is null.
The kill tie (kill = round half up(0.2 x base)) is a data pair checked by the kit's launcher, not a derived value.

**Owner rulings.** Q1 (B2 judged on the 10 crowded and frontier cells, >= 7) and Q2 (a) the O1-style literal ceiling, (b) per-round tree deletes:
#1045 7405768534. Landing: "Land fix, pause pace", #1045 7407486804 (no I2, no option C, no target re-specification).

**Round I1** (fight_xp_base 40, kill_xp_bonus 8, fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40; head 05c823afffd5d437c2b32e2c405b00609d80daea;
S9 #1045 7405811151; kit evidence/fight-xp-shape-kit e47877df; tabulation sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363):
summary FAIL: B1 F (14 of 15 by a day; urban s42's leader died at t301 at L1), B2-T1 F (5 of 10; 4 of the 5 short leaders, 6-10 fights survived, died
t2168-t2636 at L2), B4 P, **T2 P (first-fight level 2s 0, was 42)**, T3 F (0.783 / 0.738 / 0.302), T4 P (no level 5; max L4), T5 P (untraced 0,
balance 0, 1293 grants recomputed, 0 bad). Selfcheck rc 0 (8 band mutants). By the pre-registered rule (plan section 4, rule 3) tuning stopped; the owner
chose to land I1. The archive tree was deleted after the lead had the result (delete_log.txt 2026-12-04T16:31:12). rpg-designer later found the T3 bar
mis-specified (read 09613b52). Pace resumes in TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK.

**Revert (data only):** `fight_xp_max_factor_sum: null`, fight_xp_base 25, kill_xp_bonus 50 restores the merge base af27dfe22's behaviour.

## Test Summary

## Files Changed

## Completion Summary
