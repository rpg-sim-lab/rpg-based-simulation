---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: done
date: 2026-11-17
tags: []
---

# TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

## Title
A social blocker with subject "suitable_partner" can never resolve, and a blocker with no place sends the body to the town centre

## Status
DONE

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
RULED by rpg-designer, 2026-12-25 (source read, nothing run). Three PRs, one behaviour each:

Narrowed 2026-12-26 (rpg-planner): this ticket is PR 1, partner. The material half (the material text of the Request Summary, PR 2, PR 3 and the no-unsatisfiable-subject criterion) moved to TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS.
PR 1, partner:
- No partner found writes no blocker. Nothing useful reads it: its subject matches no goal, its only effect found is the walk to the town centre. Confirm the reader list (detour, export, tests). The posture stays in the trace.
- The body does nothing special; its other goals decide. It asks again when it meets somebody it has not asked, or the same person after one day (number in data; today 15 ticks after an expired offer).
- An own open offer, or the wait after one, is waiting, not "no partner".
- One live agreement per task stops further asking for that task (number per task in data, value 1); asking starts again when the agreement ends.
- A blocker of any kind without a place offers no walk: the town centre fallback goes completely, and the scorer looks at the next blocker that has a place.
- PR 1 restores `FED_WINDOW` to 600 in `tests/mechanic_scenarios/test_a_territorial_body_holds_its_own_land.py` (420 since TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING: the fed wolf now meets the town-centre walk at about tick 440).
Before PR 1: count the choices by blocker kind and subject for one day, to show which of these is the merchants' 51%. (Done: the count of 2026-12-25 is in the stored plan.)

## Out of Scope
- The congestion blocker (handled in the churn fix).
- Material, shop and need work: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS.

## Acceptance Criteria
- Real kernel, two kinds: a body that finds no partner for 500 ticks holds no partner blocker and does not walk to the town centre for it; control: a blocker with a place is still walked to.
- Real kernel: a body with several willing neighbours gets one helper for a task; control: when that agreement ends, it asks the next one.
- The share of resolve_blocker wins per kind: no long run (rpg-planner, 2026-12-26). The scenes show that a body with no partner holds no partner blocker and makes no walk for it; the share is read from the daily batch.

## Related Tickets
- TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS (the material half)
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
- A living counterparty of the subject's contract is not a place that is gone: arrival at its remembered spot no longer ends the project WAY_CLOSED (the #1407 rule read its body id as a missing place).
- FED_WINDOW is back at 600.

## Test Summary
- New: tests/integration/domains/cooperation/test_asking_again.py, tests/integration/strategic/test_a_blocker_with_no_place_is_no_errand.py (real kernel, with controls), tests/unit/content/test_ask_settings.py.
- Merged head d54c0a91c70c: 19686 passed in unit, scenarios, architecture, visual assets, api and integration kernel, optimization, strategic, observability, content, cooperation and adventure; mypy 0; executor equivalence 4 passed, frontier_living_world s44 over its time limit in that run and passed alone.
- Moved: the no-partner tests now expect nothing stored; the retry-cooldown tests are replaced by the ask memory and waiting rows; the world-with-no-town test expects no town walk; lookup allowlist 6 to 5; `_place_is_gone` takes the body.

## Files Changed
- src: cooperation services and providers, strategic core and update models, checkpoint fields, patches, resolve-blocker scorer, tactical objective, contracts, ask memory and ask settings.
- docs: ch04, tactical contract, cooperation contract, content usage matrix.

## Completion Summary
A body that finds nobody to ask stores nothing and remembers whom it asked for a day; one live agreement serves one task; a blocker with no place starts no walk. The material half is TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS.

## Carried From Closed Tickets
- Carries TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK: stop a new no-partner blocker being written every tick; counts with run, seed and commit, rpg-designer's ruling recorded before the fix, and a positive control.
  - Covered by this change (2026-12-26): no writer files a no-partner blocker at all (tests/unit/domains/cooperation/test_cooperation_intent_bridge.py, tests/integration/domains/cooperation/test_asking_again.py, with controls); the counts are the goal baseline q664 (base 316a69d82, seed 42, 7,200 ticks) and the count of 2026-12-25 in the stored plan; rpg-designer's ruling is recorded above. Not covered, carried to TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS: why a resolve_blocker project outlives the blocker it names (its 2026-12-23 note).
