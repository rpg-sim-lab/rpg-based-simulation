---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
date: 2026-11-17
tags: []
---

# TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

## Title
Material blockers (subject "resource") and social blockers (subject "suitable_partner") can never resolve, because no item or partner matches those subject strings

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Found by rpg-implementer-3's churn trace (TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION).
- blocker_node_<id> has subject "resource", and resolve_blockers (intelligence.py:711-830) asks has_item(inventory, "resource", 1). No item is named "resource", so it can never resolve.
- block_no_partner_<eid>_<tick> has subject "suitable_partner", the same pattern.
- In urban_political s42 1000t they account for 21 + 5 of 93 resolve_blocker projects.
rpg-designer ruled these OUT of the churn fix: with its merge, typed timeout and backoff they're bounded, so they're no longer a liveness failure. But a blocker whose subject can't match anything is a real bug. It's a Phase 1 ticket that does NOT gate run 1.

2026-12-25 (rpg-planner): the partner blocker is not bounded, so this goes before ambitions (slice 6). Goal baseline q664 (base 316a69d82, seed 42, 7,200 ticks): resolve_blocker wins 20.6% of the choices in sandbox_world and 17.2% in crowded_frontier, 51% for the crowded world's merchant and 36% for the sandbox guard. Source read, not run: `block_no_partner_<eid>_<tick>` gets a new id each time no partner is found, so a timeout suppresses only the old one; nothing ends these blockers, so they pile up. The goal takes the first open blocker at a flat 80 and, when the blocker has no place, sends the body to the town centre. How much of the 17 to 21% is this blocker is a GUESS until the next goal baseline, which records kind and subject.

## Scope
0. One partner blocker per body and need: a repeat finds the open one, so its suppression holds, and it ends when the need is gone or a partner is found.
0a. A blocker with no place and no way to end is not a reason to walk to the town centre: no such goal is offered. rpg-designer rules what the body does instead, with item 1.
1. For each writer: decide, through the designer, whether to fix the subject key (the real item id, or a partner predicate) or remove the writer.
2. Add a test that every blocker kind a writer can produce has a reachable resolution path.

## Out of Scope
- The congestion blocker (handled in the churn fix).

## Acceptance Criteria
- Real kernel, two kinds: a body that finds no partner for 500 ticks holds one partner blocker, not one per try, and does not walk to the town centre for it; control: a blocker with a place is still walked to.
- The share of resolve_blocker wins per kind before and after, from the goal baseline tool.
- No blocker writer produces a subject its resolver can never satisfy (a static or unit test).

## Related Tickets
- TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED (same writer, domains/cooperation/services.py: agree the order)
- TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/n10/capread/rb_evidence_n10_s42.txt

## Related Code Areas
- src/systems/strategic_systems/intelligence.py (infer_blockers, resolve_blockers)

## Assumptions / Open Questions
- Line numbers are from 67b507f8c.

## Implementation Notes
- MOVED OUT of systemic_foundation (M1) to the cognition-rework backlog, 2026-11-25. Owner ruling #715 7157496515 Q2 (only HARD K1-K5 repairs stay); rpg-designer's classification posted as #715 7157686023 and recorded by the lead as 7157730160. Reason: bounded since the churn fix (typed timeout plus back-off); a real bug, but not liveness.
- Filed by rpg-planner on rpg-designer's ruling (2026-11-17).
- 2026-11-30, rpg-designer ruling (drafts/rpg-designer-no-partner-blocker-ruling.md, 72a43c47; owner #715 7277785508 item 1, ruling only, no code): a real bug, not HARD by itself; its partner half is the same writer as TCK-20261101, so one measure decides both; the material half stays as filed. **Correction to the 2026-11-25 reason above, by the designer:** "bounded since the churn fix" is wrong for the partner family: the back-off is kept per blocker id and this writer makes a new id each tick. The classification rests on the measure in TCK-20261101; the owner's hold on cognition items stands.

## Test Summary

## Files Changed

## Completion Summary
