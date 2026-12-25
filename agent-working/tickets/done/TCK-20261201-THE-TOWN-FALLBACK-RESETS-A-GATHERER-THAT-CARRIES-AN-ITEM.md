---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
phase: done
date: 2026-12-01
tags: [strategy]
---

# TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM

## Title
The town fallback of the strategic pass resets a gatherer that carries an item, and the gather's progress is lost

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-01 from rpg-designer's read of the strip diagnostics (drafts/rpg-designer-strip-diag-reds-read-v2.md sha b7c01362, section 2). Post-M1.

Executed (#715 7301309327; /mnt/data2/rpg-measure/act_strip/diag_reds, forage scene, one worker, one patch): a gatherer holding an INTERACT task and carrying an item loses its progress at ticks that are multiples of 20. Main: tick 240 (2 -> 0). Strip branch f9b544c8: ticks 260 (1 -> 0) and 420 (7 -> 0). The task stays INTERACT and the target is cleared. No item was completed at any of them.

By reading only, not executed as the cause:
- `src/systems/strategic_systems/intelligence.py` (fused pass, "Redirection (Bridge to Navigation)"): with no other navigation update, a body with any inventory item and a town target different from its stored one takes `regroup_to_town_update` (src/strategy/destination_suppression.py), which writes `InteractionUpdate(reset=True)`.
- The fused pass has two such town fallbacks (the fast path and the bridge); both call `regroup_to_town_update`.
- `StrategicRedirectionSystem` has the same code but is never called (TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT), so it is not the cause.

Pre-existing. The act-proposal strip makes an uninterrupted gather 88 ticks instead of 44 in that scene, so a gather meets the 20-tick cadence about twice as often.

## Scope
1. A read-only capture that proves or refutes the cause: the writer of the reset at such a tick (staged update per phase).
2. rpg-designer rules whether a body mid-gather should be redirected to town because it carries an item (the carried item may be the food it is gathering), and what happens to its progress.
3. The fix that follows from 2, with a red test through the real tick.

## Out of Scope
- The act-proposal strip itself, and the arrival's first progress (its own ticket).

## Acceptance Criteria
- The cause is executed, not read. The ruled behaviour is tested through the real tick on both executor routes.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (disclosed there)
- TCK-20261201-A-GATHER-STARTED-BY-AN-ARRIVAL-DECISION-COUNTS-ITS-FIRST-PROGRESS-TWICE
- TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT
- overlap scan: search_docs (lexical, its server was starting), graphify query and a grep of open tickets, 2026-12-01; no duplicate found.

## Related Docs
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md (2.5, 2.120, 2.257)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/diag_reds/ (out_gather_main 0278d52d, out_gather_branch 3e854859)
- agent-working/stored_artifacts/TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM/ (written after the close, 2026-12-25)

## Related Code Areas
- src/systems/strategic_systems/intelligence.py, src/strategy/destination_suppression.py, src/engine/interaction.py

## Assumptions / Open Questions
- Whether the cause is the town fallback: by reading and timing only.

## Durable state, lifecycle and clocks
- InteractionComponent.progress (durable) is cleared; strategic cadence (20 ticks in the scene).

## Problem
A body that already carries an item can lose a nearly finished gather every strategic pass.

## Approach
Prove the writer first, then the designer's ruling.

## Revert Path
Revert the fix commit; no state migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
Done by TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN: the fallback is removed. `tests/unit/strategic/test_intelligence_routine_blockers.py::test_a_gatherer_that_carries_an_item_keeps_its_progress_over_a_twentieth_tick` (ticks 240, 260) is red on main 859499e69's src and green with the change (job q576). It shows the strategic pass no longer resets the gather; the 88 against 44 tick saving is expected, not measured. Added after the close (2026-12-25): the acceptance criterion's test through the real tick on both executor routes was added later in #1352 (`tests/mechanic_scenarios/test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick.py`, job q674); Scope item 1's capture was not run.
