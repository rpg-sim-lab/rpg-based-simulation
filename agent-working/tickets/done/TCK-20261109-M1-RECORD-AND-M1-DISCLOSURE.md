---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

## Title
Record milestone 1 on one commit: a green gate, the cumulative watch read, m1_disclosure.md, and 5k and SimQ anchors re-recorded

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
Roadmap §12.5 "Done when" items 2-6 and "Prerequisites of the record".

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. On one recorded commit: the rpg gate is GREEN, with zero unowned and zero expired validity fails (done item 2).
2. The decision-76 cumulative watch against v1 shows no stop, or every stop is ruled by the owner (done item 3).
3. Every milestone 1 ticket and every repair started is closed or moved out by owner ruling (done item 4).
4. Write docs/plans/systemic_world/m1_disclosure.md in the v1 disclosure format (done item 5).
   It carries this line verbatim, next to the §12.3 / item 7 deferral (why each monster kind fights, at P5's lead-in), or as its own bullet under disclosed-not-met (rpg-planner 2026-12-20, for TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS AC2):
   "Milestone 1 closes with monster-pair faction hostility disclosed, not met (§12.3, owner #1093 7836541049). The sites that read the faction verdict for a pair are pinned in tests/architecture/faction_verdict_sites.yaml and can only shrink; TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS names the probe (merged #1174, 156536773). Three routes reach the verdict: R1 (faction_hostile and its wrappers relation, perceived_hostile, is_feeding_kill) runs behind the perception gate and the decision 47 wild exemption; R2 (are_entities_hostile) reads it with neither; the direct reads (legality's attack permission, which attack_allowed then checks against the wild exemption only, and the kill reward class) read it without the perception gate. serves reads a building's controller against a body and is not a pair."
5. Re-record the 5k behaviour test and the SimQ anchors, or record an owner-accepted staleness with a due date within 14 days (done item 6).

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).
- Changing any §12.5 criterion: that needs an owner ruling and a memo row.

## Acceptance Criteria
- All of §12.5 done items 1-6 hold on one commit, stated with evidence.
- The prerequisites are met (see Implementation Notes).

## Related Tickets
- TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT (first draft of m1_disclosure.md; this ticket stays open)
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE
- TCK-20261107-A-RESTORED-SCENARIO-CHECKPOINT-DRAWS-FROM-SEED-0 (done; F3's fix)
- TCK-20261023-SALTED-HASH-IN-HASHED-STATE-FACTION-SQUAD-GROUP-ID (done; F4)

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md
- docs/plans/systemic_world/v1_disclosure.md (format)

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/ (gate), SimQ anchors

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
- 2026-12-25, OWNER (#1093 8061810744): milestone 1 may close with three goals listed as not met and finished later: (1) the true-map place lookups that TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES removes (15 sites, 9 after #1365); (2) the name-switch allow-list rows, 85 beyond the monster pairs; (3) the red gate report (#1097) and its out-of-date reference. No gate rule, known entry or test changes with this.
- 2026-12-24 (rpg-planner): milestone pass for divergences and the parity ledger: add the Bug Fix entry for `decision_diverged_by_belief` firing once per episode (#645; TCK-20261014-INFORMATION-DIVERGENCE-EVENT-FIRES-ON-ENTERING-THE-DIVERGED-STATE-NOT-EVERY-UPDATE) and touch its ledger row.
- 2026-12-24 (rpg-planner), owner #1093 8024823309: milestone 1 closes when its remaining code is merged or moved out, and items without a measurement are listed here as known gaps. Known gap so far: stage 8e, moved to after milestone 1 (TCK-20261224-ITEM-8-STAGE-8E-THE-HERO-GUILD-FACTION-IS-DELETED-ONCE-NOTHING-READS-IT).
- 2026-12-24 (rpg-planner), more known gaps, from item 6 stage R3 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES): rows R3-16, R3-25, U-05, U-06, U-07, U-08, U-11 still read a role or occupation name, and EntityRole.HERO still exists.
- 2026-12-24 (rpg-planner), more known gaps, from the R3c plan review: the economy vacancy count (`src/economy/vacancy.py`) still reads the shopkeeper and worker role numbers, and coming of age keeps one read of the citizen role, because a newborn has no occupation.
- 2026-12-24, owner #1093 8024911069: the 3 worlds x 5 seeds x 5,000 ticks floor and its owner-ruling clause no longer apply to the milestone 1 tickets. Deaths, extinctions and SimQ scores are reviewed here, once, from the daily runs on main.
- 2026-11-23, m1_disclosure line from #995 (OWNER (B), #715 7097174591): P2 HARD on the w995d cells has ONE hit, urban_political s42 human 3, 619 ticks over the line. It is EXPOSED by #995, not caused by it: shifts were lost unpaid at a contested maintenance slot, followed by a collapse sleep (h3 trace read, freemeal_pre/trace_h3_designer_read). It is owned by TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID, with T2 TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE. The day-0 HAZARD excess (fix: COMBAT 13, DEFEAT 1, HAZARD 7; base: COMBAT 14, HAZARD 2) is report-only and unchanged against w995c. The grade re-pins: urban SOCIAL 37.832 and unit ECONOMY 0.30832 (owner 7097550602), re-measured after T1.
2026-11-09 prerequisite check (rpg-planner):
- F3, the §12.5 prerequisite TCK-20261023-CHECKPOINT-RESTORE-DRAWS-STATELESS-RANDOMS-FROM-SEED-ZERO, is met on main by #848 (66d08dd56, TCK-20261107-A-RESTORED-SCENARIO-CHECKPOINT-DRAWS-FROM-SEED-0). Both change src/engine/scenario_checkpoint.py the same way: the restore RNG is built with `base_seed=state.seed`.
- The 10-23 ticket was never on main. Its fix d690c808a sits only on the local branch rpg-checkpoint-restore-randoms (worktree .claude/worktrees/f3), which has no remote and is superseded. Deleting it is the owner's call.
- F4 (TCK-20261023-SALTED-HASH-IN-HASHED-STATE-FACTION-SQUAD-GROUP-ID) is done.
- F5 stays P3.
- 2026-12-25: m1_disclosure.md rows re-read on record commit e5ba1823ee29baf9bee12a31e16d0d753d82d4c0 (read; the one run is the content-alone probe in CI run 51783980390). rpg-planner's sign-off is open. Still unread: G1 score, G6 watch and anchors, gate cells on the record commit.
- AMENDMENT 2026-12-25 (rpg-planner; the Scope and Acceptance Criteria text above is kept as filed): the red gate report no longer holds the close (#1093 8061810744), and unmeasured items (the decision-76 watch, the 5k behaviour test, the SimQ anchors) are listed as known gaps (#1093 8024823309).

## Test Summary
No test run by this close. The one run cited is the content-alone probe in CI run 51783980390.

## Files Changed
docs/plans/systemic_world/m1_disclosure.md, docs/plans/systemic_world/roadmap.md, ticket files.

## Completion Summary
Milestone 1 closed 2026-12-25 by the owner (#1093 8066747749) on record commit e5ba1823ee29baf9bee12a31e16d0d753d82d4c0; rpg-planner signed the disclosure rows (#1389, 8066391850). The acceptance criteria are not all met. What is not met, not measured or still open is disclosed in docs/plans/systemic_world/m1_disclosure.md and accepted by the owner; it is not claimed as met. Not met: D1, D2, D4, D6. Not measured: the decision-76 watch, the 5k behaviour test, the SimQ anchors. Open: the 16 of O5.
