---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT
phase: inprogress
date: 2026-12-25
tags: []
---

# TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT

## Title
A suppressed region no longer wears down the bodies in it

## Status
INPROGRESS

## Tier
standard

## Type
repair

## Priority
P3

## Route
R3

## Estimate
files 10; src <60 (deletion); layers 1

## Request Summary
rpg-designer, 2026-12-25, after a measurement by rpg-implementer-ubuntu-3: the penalty a suppressed region puts on strangers, and the readiness drain it puts on everybody, are deleted. Nothing in src switches suppression on, so no world changes.

## Scope
1. Delete the attack, defence and speed penalty in the town pass.
2. Delete the readiness drain of 5 a tick in the apply step, and what only served it: the wake-up of every body in a suppressed region (apply_plan.py) and the suppressed half of the town pass's region list.
3. Keep the region's field, and the legality gate that refuses SABOTAGE, RECRUIT and THEFT in a suppressed region.
4. Correct the texts that cite the penalty: law-enforcement.md (two places), politics-authority.md, the world_rules README line on owner_faction_id, the places-territory batch 11a scenario, the sovereignty runtime contract, and territory-control.md (five places, found by the planner). Unit tests that pin the penalty (tests/unit/world/test_suppression.py, test_regional_consequences.py) are read one by one: those of the penalty go, those of the gate stay. Recheck the LAW rule that is PARTIAL partly because of it. rpg-designer's exact words (20 blocks, 8 files, also Mechanics Bible 05 and docs/world/affiliation_mutation.md) come to main as text_edits.md in this ticket's stored artifacts folder.

## Out of Scope
- A new form of the penalty: it may come back as a held state with its factor in data for strangers on held ground (TCK-20261225-A-REGION-STORES-ITS-REAL-FACTION-AS-ITS-OWNER).
- The rest of the town phase: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE.

## Acceptance Criteria
- Real kernel, suppression staged on: attack, defence, speed and readiness of a stranger and of a defender stay as outside (person and non-person); control = main. The legality gate still refuses.
- Equal state hash against main in one ordinary world.

## Related Tickets
- TCK-20261225-A-REGION-STORES-ITS-REAL-FACTION-AS-ITS-OWNER
- TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE

## Related Docs
- docs/world_rules/institutions-politics/law-enforcement.md, politics-authority.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT/

## Related Code Areas
- src/engine/town_resolution.py, src/engine/apply.py, src/engine/apply_plan.py, src/engine/legality.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
No new state. The region's field stays, so the state hash keeps its shape.

## Problem
The penalty takes 20% off the stored values again on every pass and never gives it back; the drain hits the defenders too. Both are latent on main 1937b1fd5.

## Approach
One small deletion PR, any time after #1394.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Executed by rpg-implementer-ubuntu-3 on 1937b1fd5 (real kernel). Suppression, staged on for a body that is not of the owner's faction (same runs): attack 12, 10, 8, 7, 6, 5, 4, one step per pass, reached at tick 11 (every tick) or 101 (every 10); speed 10 to 9 once; defence unchanged. It is written to the stored values. Read, not run: a stat recompute (level-up, gear, wound) resets it and it starts again. Nothing in src, tools, data or config switches suppression on; only tests do.

## Test Summary
- tests/mechanic_scenarios/test_a_suppressed_region_wears_down_nobody_through_kernel.py: every region of frontier_living_world seed 42 owned and suppressed, 25 ticks, stranger and defender, person and not: attack, defence, speed, readiness equal the unsuppressed control every tick. Run on main's code (exported copy) it fails (strangers' attack 10 to 8, readiness 100 to 95).
- Same world, 600 ticks, no suppression: per-tick canonical state hashes of branch and main 19770e06f give one equal digest (5e8ff59c9908854cc052).
- The gate tests (test_suppression.py, test_regional_consequences.py, test_combat_rejection_cases.py) pinned no penalty and stay as they are. The arena conquest test pinned it and now asserts the stats are unchanged.


## Files Changed
- src/engine/town_resolution.py, src/engine/apply.py, src/engine/apply_plan.py
- tests/arena/test_arena_regional_control.py, tests/mechanic_scenarios/test_a_suppressed_region_wears_down_nobody_through_kernel.py
- rpg-designer's 20 text blocks in 8 doc files (Mechanics Bible 05, sovereignty contract, affiliation_mutation, five world_rules files)


## Completion Summary
Paused 2026-12-26 by rpg-planner (#1093 8083682242); local branch only, not pushed.
Done: code deletion, arena test update, new real-kernel scenario (passes on branch, fails on main's code), equal 600-tick state hash, the designer's 20 text blocks, investigation/plan/test_plan, main merged (06dbe3da5).
Left: related tests and gates (a related-test run was stopped before it finished), move to done and close_ticket, planner check of the sha, push and PR. The designer's section 9 (divergence entry) is not applied: divergences are per milestone; ask the planner.

The stat penalty and the readiness drain of a suppressed region are deleted. The region field and the legality gate stay. No world switches suppression on, so no world changes. The designer's proposed divergence entry is not written here (divergences are recorded per milestone).
