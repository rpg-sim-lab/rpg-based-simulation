---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Title
A material blocker names "resource", which no item is called, so it can never resolve

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 8; src medium; layers 2

## Request Summary
Split from TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH on 2026-12-26 (rpg-planner). `blocker_node_<id>` has subject "resource", and resolve_blockers asks has_item(inventory, "resource", 1). No item is named "resource".
Seen in the fed-wolf scene (test_a_territorial_body_holds_its_own_land, 2026-12-26): the ecology system seeds a stone outcrop on tick 1, the wolf files `blocker_node_10026`, which has no place, and its resolve_blocker project walked to the town centre at about tick 440. With TCK-20261117 a blocker with no place gives no walk; the record itself is still filed.

## Scope
RULED by rpg-designer, 2026-12-25 (source read, nothing run), word for word:
PR 3, material and shops: a record is written only when the real item is known AND the body needs it for what it is doing; one per item. A harvest that failed at a node is a give-up record on that place. "out_of_stock" and "liquidity" are failed errands to that shop, not items.

PR 2, the need behind it: OPEN until the count is in; rpg-designer then rules. The first cause (one near-death memory creates the need "combat support") is withdrawn: nothing in src was found that writes a "near_death" turning point (read, not run), so that branch is probably never true and is only a clean-up.
Present state (2026-12-25): no change to the need levels and no need PR (rpg-designer, on the count of 2026-12-25). The follow-up TCK-20261225-THE-LONG-ASKERS-NEED-IS-COMPARED-WITH-A-THREAT-IN-VIEW-OR-LOW-HEALTH holds what is left of it.

The congestion, blacksmith and near-death items are written out in the "Material" part of the stored plan (below).
Also: a test that every blocker kind a writer can produce has a reachable resolution path.

## Out of Scope
- The partner blocker and the walk to the town centre (TCK-20261117).

## Acceptance Criteria
- No blocker writer produces a subject its resolver can never satisfy (a static or unit test).

## Related Tickets
- TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
- TCK-20261225-THE-LONG-ASKERS-NEED-IS-COMPARED-WITH-A-THREAT-IN-VIEW-OR-LOW-HEALTH

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH/plan.md ("Material")
- agent-working/stored_artifacts/TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH/investigation.md

## Related Code Areas
- src/systems/strategic_systems/ (blocker_lifecycle, resolve_blockers)
- src/engine/blacksmith.py

## Assumptions / Open Questions
- Why a resolve_blocker project outlives the blocker it names (seen 2026-12-23 in the town guards scene, one seed; carried from TCK-20261101).

## Durable state, lifecycle and clocks
`strategic.blockers`: written by the strategic pass, ended by resolve or a quiet spell.

## Problem
The record can never be satisfied, so it stays and offers an errand nothing can finish.

## Approach
As ruled above; the stored plan's "Material" part, re-read against current source first.

## Revert Path
Revert the change commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
