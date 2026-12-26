---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Title
A material blocker names "resource", which no item is called, so it can never resolve

## Status
DONE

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
The record can never be satisfied, so it stays and offers an errand nothing can finish. Writer before this change: src/systems/strategic_systems/blocker_lifecycle.py:120.

## Approach
As ruled above; the stored plan's "Material" part, re-read against current source first.

## Revert Path
Revert the change commit.

## Implementation Notes

**Second behaviour (planner ruling): the worker short cut is deleted.** `_evaluate_strategic_intent` returned an empty update for a harvester with a walk target,
low hunger and sleep debt and no blocker, so it weighed nothing between cadence passes. It was meant to save work but it decided. No replacement check. A harvester now weighs its goals like any other body, first walks included.
Scenes: a wolf takes up a hunt it sees within one strategic cadence (two offsets, control with no deer); a human hurt on the way breaks off to recover. The earlier threat scene covers a foe that has struck, and is named so.
- `infer_blockers` files only what something can end: access, congestion, inventory, refused service. The node, out-of-stock and liquidity records are gone. No clean-up at runtime: an old save keeps them (rpg-planner).
- A resolve_blocker objective now names its blocker in `blocker_ids`. Without it the resolver never saw the blocker clear, which is why the project outlived it.
- The second resolver, called only by tests, is deleted.
- The smith adds its crafting blockers to the staged strategic update instead of replacing it. Nothing live sets a crafting target.
- A harvester holds no blocker from harvesting, so the pass's worker short cut applies to its later walks again; its answer to a threat is checked against another walker.
- Not done here: a failed harvest as a give-up record on the place (its own design); a memory of a refused purchase (TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP); the congestion end and the near-death branch (TCK-20261226-CONGESTION-BLOCKER-ENDS-ON-A-FREE-STEP-AND-THE-NEAR-DEATH-NEED-BRANCH-IS-REMOVED).

## Test Summary
- New: tests/integration/strategic/test_a_harvest_files_only_a_blocker_that_can_end.py (human and wolf; the cleared-blocker rows fail without the change), tests/integration/strategic/test_a_harvester_answers_a_foe_that_has_struck.py, tests/integration/strategic/test_a_harvester_weighs_its_goals_on_its_way.py, tests/unit/strategic/test_every_filed_blocker_has_an_end.py, tests/unit/engine/test_the_smith_keeps_the_staged_strategic_writes.py.
- Moved: the resolver tests run the strategic pass's resolver; the detour test starts from a material blocker with a real item.
- Single files with -n 0 (rpg-planner, while the trial worker ran): all passed; mypy gate 0; code health OK.

## Files Changed
- src: blocker_lifecycle, strategic intelligence, blacksmith.
- tests as above; docs/engine/known_limitations.md; two follow-up tickets.

## Completion Summary
A harvest, stock or purse outcome files no blocker, and a resolve_blocker project ends the pass its blocker is cleared.
