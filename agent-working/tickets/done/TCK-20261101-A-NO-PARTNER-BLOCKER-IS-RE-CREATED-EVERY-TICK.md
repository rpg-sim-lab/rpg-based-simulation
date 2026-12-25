---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK
phase: done
date: 2026-11-01
tags: [cooperation, social]
---

# TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK

## Title
An entity with no partner gets one new strategic blocker per tick, with a new id each time, so strategic.blockers may grow without bound. Count it first.

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found in the churn trace; rpg-designer asked for this finding, counts first, lean P2. Trace on crowded_frontier, s42, tree edb638b6a: entity 19's strategic.blockers rise by one per tick over t102-108 (0, 0, 1, 2, 3, 4, 5, 6), ids `block_no_partner_19_<tick>`, from the cooperation DEFER_NO_PARTNER path, in grouped and ungrouped ticks alike. The implementer read the source of the path; I checked the id and the count only. In the `cnt_recruit_1_8_542` chain, blockers stay flat at 1 (entity 1) and 2 (entity 8), so this is not every entity.

strategic.blockers per living at t2000, base 6fdfdf555 to branch edb638b6a: crowded_frontier 170 to 88 (3 and 11 survivors, so weak), frontier_living_world 63 to 132, urban_political 27 to 58. Raw: /data/vboxuser/Work/groups_base/out6/ and out_trace/ (scratch). Whether this blocker explains that rise is a lean, not measured. Note that the rise itself comes with the churn on the branch, so re-count after the churn fix.

## Scope
1. Counts, after the churn fix lands: blockers per living by id family at t500, t1000 and t2000 in the 3 worlds; how many are `block_no_partner_*`; whether any are ever removed or expire.
2. Trace why the id carries the tick and what resolves or reaps a blocker.
3. Send the counts to rpg-designer via the leads, then fix as ruled.

## Out of Scope
- The churn fix itself.
- Other blocker families, unless the counts say they are the carrier.

## Acceptance Criteria
1. Counts are in investigation.md with run, seed and commit.
2. rpg-designer's ruling is recorded word for word before any fix.
3. Fix criteria are set from that ruling, with a positive control.

## Related Tickets
- TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS (found here; rpg-designer's ruling is word for word in that ticket)
- TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE (same finding round)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/domains/cooperation/ (DEFER_NO_PARTNER; exact site not yet cited)
- src/core/strategic.py

## Assumptions / Open Questions
- Priority is the designer's lean; the counts may change it.
- Not dispatched. Counts need a go for the run set unless the churn ticket's re-measure can carry the field.

## Implementation Notes
- 2026-12-23, seen again in the town guards scene (rpg-implementer-2, read from job q343's trace, town defence step A head 6051ebc42, 80 ticks, one seed; not repeated on main). (1) No pile-up here: each guard's project names one blocker id. (2) Neither guard has an unresolved entry in `strategic.blockers` at any of the 80 tick ends, yet its `resolve_blocker` project stays active and comes back (guard 3 ticks 38-80, guard 4 ticks 17-80). Whether the blocker was resolved, removed, or gone within the tick is not known. (3) That project replaces `combat_engage` while the guard is answering an attack. N1 is at least 63 ticks for guard 4, cut off by the end of the run, so it does not settle the 100 and 300 tick limits below. When this ticket is picked up: also ask why a project outlives the blocker it names. The hold on this ticket stands.
- 2026-11-30: designer's addendum to 72a43c47 (drafts/rpg-designer-no-partner-optional-paths-addendum.md, sha256 396fce47, INSPECTED) after the owner's view: N1-N3 and the hold unchanged; N4 replaced before any run (intelligence.py:248 and detour.py also read the blocker, so "only ResolveBlockerScorer" was wrong). A stable id alone no longer meets the owner's principle; the first candidate is no record for a preference. TCK-20261117's partner half follows, its material half is untouched.
- 2026-11-30: owner input (#715 7285385479, owner's words; 7285386268, the ubuntu lead's inspected code reading), sent to rpg-designer by the lead: partner and similar cognition paths should be optional, not hard blockers, unless the activity truly requires them (a ritual needing exactly 2). Weigh it before the fix shape is settled. No approval; the N1 measure and the cognition hold stand.
- 2026-11-30, rpg-designer ruling (72a43c47, drafts/rpg-designer-no-partner-blocker-ruling.md, INSPECTED only, owner #715 7277785508 item 1, no code). Word for word, the answers that decide this ticket:
  - "a real REPRESENTATION defect today, and a HARD CANDIDATE on liveness that nobody has measured. Not HARD on the counts."
  - "Dead bodies holding blockers: neither HARD nor balance; inert retained state (representation)."
  - The rule, "fixed now: N1 >= 300 t on any body = HARD (liveness, K-list, back to the owner). 100 to 299 t = post-M1 FINDING. < 100 t everywhere = representation only". N1 = the longest chain per living body of consecutive `resolve_blocker` projects whose target starts with `block_no_partner_`, gaps <= 10 t; 3 gate worlds x s42 x 5000 t. N2, N3 and N4 are in the file.
  - Cheapest first step: count from an existing 5000 t dump that stores strategic projects, if one exists.
  - Guard: a dead body's `nemesis_*` blockers are read by feud inheritance, so dropping every blocker at death isn't allowed.
- Counts the ruling used (ubuntu lead, #715 7276101040, PROVISIONAL, one 2000-tick run per world at db86097db): frontier s42 4128 blockers on 56 bodies (4086 no-partner, max 850), dead bodies 1721; crowded s46 3389 on 38 (3356, max 526), dead bodies 2826. Not per living body; urban_political not measured.
- Docs finding (small, post-M1): docs/simulation/domains/cooperation_contract.md says the adventure domain reads this blocker; the code doesn't. Fix at the next touch.
## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DUPLICATE

## Disposition Rationale
Merged into TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH, which carries what is left: stop a new no-partner blocker being written every tick; counts with run, seed and commit, rpg-designer's ruling recorded before the fix, and a positive control. Evidence for the merge: Same writer of repeated partner blockers; the designer ruled one measure decides both tickets. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK: merge into TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
```
