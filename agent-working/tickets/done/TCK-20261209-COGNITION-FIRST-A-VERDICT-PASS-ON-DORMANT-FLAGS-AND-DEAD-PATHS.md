---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS
phase: done
date: 2026-12-09
tags: [cognition, feature-flags]
---

# TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS

## Title
Cognition milestone, first item: every dormant feature flag and every dead code path gets a verdict (switch on, rework or cut)

## Status
DONE

## Disposition
DECISION-RECORDED

## Disposition Rationale
The owner decided every item on 2026-12-24 (#1093 8026826158, answers 5 to 8): of 59, 48 are cut, 7 reworked in a named slice and 4 left alone or moved to the world track. Nothing is switched on. No code changes here: the cuts are TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR and TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE, plus three made inside their slices (P7 in C5a, P23 and P31 in C2). The inventory (read on 99249d9f9) and the verdicts (read on c5a1ed39c) are inspected, not run.

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
Owner direction 2026-12-09 (#1045 7539452891, point 2): before any cognition slice is built, run a delete/verdict pass on dormant flags and on code that nothing reaches. The cognition slices then build on live code, not on layers that look wired but never run.

This week's examples:
- AmbitionProfile (src/core/cognition.py) has no readers.
- QuestRegistry.quest_to_project (src/systems/world_systems/quests.py:132) had no caller until the guild-quest defect fix.

The pass folds in W1's flag verdicts (TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON) and cognition design topic B6 (the fate of each dormant layer). It widens them from feature flags to dead paths with no flag.

Filed by rpg-planner on 2026-12-09 at the owner's direction, relayed by lead-planner-u24. Not dispatched until M1 ends.

## Scope
1. Inventory:
   - (a) every OFF feature flag (src/domains/optimization/feature_flags.py), with A3's trial evidence and its recorded reason;
   - (b) every dead path in the cognition and strategy code (src/core/cognition.py, src/core/strategic.py, src/ai/goals/, src/systems/strategic_systems/, src/systems/world_systems/quests.py): typed records or fields with no reader, functions with no caller, and registry entries no scorer or system reaches.
   The inventory is built from static call and reader search (graphify plus grep); each row gives file:line and an "inspected" label.
2. One table row per item: evidence, proposed verdict (switch on / rework into a named cognition slice / cut), the follow-up ticket, and the Bible or parity rows it touches.
3. rpg-designer proposes the verdicts; the owner decides each one on the approvals issue.
4. Cuts land here, each with its tests and its Bible, parity and mechanisms.yaml rows in the same change. A switch-on or a rework gets its own ticket, with its own proof.

## Out of Scope
- Flipping a flag ON here: each switch-on is its own ticket.
- Code outside cognition and strategy (other domains get their own pass if the owner asks).
- Optimisation (owner 11-30: no engine optimisation now).

## Acceptance Criteria
- Every OFF flag and every inventoried dead path has an owner verdict, logged on the approvals issue.
- Cuts are landed with tests, and no gate world's proof digest moves unless that is named and approved.
- Follow-up tickets are filed for each switch-on or rework, and placed in the cognition epic's build order.
- feature_flags.md, rollout_flag_decisions and mechanisms.yaml match the verdicts.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1 (parent; this is its first item)
- TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON (W1, folded in here)
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME (A3 evidence)
- TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY (C0 runs after this)
- TCK-20261209-NO-STRING-LITERAL-KIND-REACHES-A-PROJECT-GOAL-OR-DIRECTIVE-CONSTRUCTOR (sibling from the same owner direction)

## Related Docs
- docs/guides/feature_flags.md
- docs/plans/systemic_world/rollout_flag_decisions_m1.md
- docs/plans/systemic_world/cognition_milestone_design.md (topic B6)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet (A3 trial outputs are cited by their S9 records)
- Seed rows from the reflex-path inventory (lane B, /mnt/data2/rpg-measure/reflex-inventory/reflex_paths_v2.md, sha256 bf53b238591cf225c889d2108245d7611ae695b17bbd1b3b979b0dde8ac9b190, inspected on origin/main dbc85699c):
  - D1: StrategicRedirectionSystem.enforce is called by no phase, only by tests; its live copy is intelligence.py:514-566.
  - D2: the progression task writers are dormant behind ENABLE_PROGRESSION_EVOLUTION OFF (feature_flags.py:58, pipeline.py:113-115).
  - D3: ActionIntentAdapter._traces has no reader in src.
  - D4 (lane A, 2026-12-10, inspected on 771d0c525 during the S2b-i F1 trace): StrategicIntelligenceSystem.evaluate_strategic_intent's `project.kind == "shopping"` branch (intelligence.py about :1242-1252) has no creator: `grep '"shopping"'` in src hits only this check, so it likely never fires.
  - D5 (lane A, 2026-12-10, S2b-i, inspected at 50cd8a8f8): once SEEK_WORK is closed for good (owner #1045 7580116693 Q1(a)), `search_cells.look_open_reason` has no reading step, and the seek-work arrival-end code is reached only by tests that build the old project by hand. The SEEK_WORK kind and SEEK_WORK_TARGET_ID stay for their readers (live_record_route.py, tactical_objective.py).

## Related Code Areas
- src/domains/optimization/feature_flags.py, src/core/cognition.py, src/core/strategic.py, src/ai/goals/, src/systems/strategic_systems/, src/systems/world_systems/quests.py

## Assumptions / Open Questions
- Line numbers are from the rpg-planner worktree on 2026-12-09; re-check them at plan time.
- A cut that removes a canonical field may move state hashes: that is an owner ask, listed before code.
- Runs need an S9 and pushes an S10, as usual. Test-expectation and pin changes are owner asks.

## Durable state, lifecycle and clocks
Cuts remove durable fields or records. Each removal names its checkpoint and canonical-dict effect (design §15.2).

## Problem
Dormant flags and reader-less records make the cognition code look richer than it is, and new slices risk building on paths that never run.

## Approach
Static inventory, then designer verdicts, then owner decisions, then cuts here and follow-ups for the rest.

## Revert Path
Each cut is its own commit and is reverted by commit.

## Implementation Notes
Inventory: 17 flags and 42 dead paths. Verdict table: the owner approved it as drafted.

The reworks go to their slices: F4 and P38 (C5a), F7 (C4), F8 (C2), F15 with P26 and P32 (C3). World track: F9 and F16.

## Test Summary
No tests: records only.

## Files Changed
The stored inventory.md and verdicts.md, TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR, TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE, and the parent epic's first line.

## Completion Summary
Closed with the owner's verdicts recorded. Changed from the Scope: the cuts land in two tickets of their own, split by whether they move the state hash, because the owner allowed one hash change in one PR.
