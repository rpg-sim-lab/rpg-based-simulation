---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-ZERO-ACTIVITY-PENALTY-FIRES-ONLY-WHEN-ACTIVITY-STARTS
phase: open
date: 2026-12-14
tags: [simulation-quality, calibration]
---

# TCK-20261214-SIMQ-ZERO-ACTIVITY-PENALTY-FIRES-ONLY-WHEN-ACTIVITY-STARTS

## Title
SimQ ECONOMY's zero-harvest, zero-crafting and zero-trade penalties fire only when the activity finally starts, so a run that never harvests scores better than one that harvests late

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 20-60; layers 2

## Request Summary
Found while reading the engage-rejected SimQ sample (q15, PR #1133; owner #1093 7702541342 asked for this ticket "either way"). urban_political_seed42_200t ECONOMY went B -> C on head. Part of that drop is one resource_harvested event at tick 164, scored -20 (`zero_harvest`) instead of the harvest credit. Base never harvested and took no penalty. Without that one record, head stays B.

## Scope
1. `src/simulation_quality/scorers/economy.py`: the `zero_harvest`, `zero_crafting` and `zero_trade` rules are evaluated only inside the `resource_harvested` / `item_crafted` / `trade_executed|shop_transaction` branches. So the "no activity after tick N" penalty can fire only on the first activity event after the gate, and never in a run with no activity at all. That is the reverse of the contract (`docs/simulation_quality/quality_scoring_contract.md` ECONOMY table: "Zero harvesting events after tick 100 -> -20", loop signal "zero_harvest present across full run").
2. Make each penalty fire once when the gate tick passes with no activity of that kind seen so far, from any event or a tick or end-of-run hook the scorer framework already offers. A first activity event after the gate then gets the normal activity credit. Check whether other pillars' time-gated rules (`detection_params.yaml`: progression_frozen etc.) share the pattern, and list them. Fix them here only if they are the same shape.
3. Unit tests for each rule: no activity ever -> one penalty; activity before the gate -> no penalty; first activity after the gate -> penalty once (from the gate) plus a normal credit on the event.
4. Contract and guide wording kept or corrected to match. Parity: the SimQ contract section.

## Out of Scope
- Re-anchoring. The fix moves ECONOMY on every key whose harvest/craft/trade starts late or never happens. The anchors move only through a re-anchor with an owner decision (see Assumptions).
- Weight values (-20 etc.) and gate ticks.

## Acceptance Criteria
- A run with no harvest after tick 100 gets one `zero_harvest` record. A run whose first harvest is after tick 100 gets the penalty once and the harvest credit on that event.
- Same for crafting and trade.
- A list of the other time-gated rules and whether they share the shape.
- A measured count of anchor cells whose ECONOMY grade or score band would move (sample or full corpus), handed to rpg-planner before any re-anchor.

## Related Tickets
- TCK-20261214-TOWN-AND-BEAST-PACK-...-EVERY-COMBAT-UPDATE-IS-REJECTED (PR #1133, where it was found)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS
- TCK-20260630-SIMQ-TIMEGATE (introduced the time gates)

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md (ECONOMY)
- docs/guides/simulation_quality.md (time gates)
- config/simulation_quality/detection_params.yaml, scoring_weights.yaml

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20260630-SIMQ-TIMEGATE/investigation.md
- q15 outputs: /mnt/data2/rpg-measure/engage-rejected/simq_sample_v1/7444a3e72-1214-182606/ (audit1 quality_scores.jsonl, base and head)

## Related Code Areas
- src/simulation_quality/scorers/economy.py (lines ~66-110 on main feebbacd7)
- tests/simulation_quality/test_economy_scorer.py

## Assumptions / Open Questions
- Timing against the ONE re-anchor: by default after milestone 1 (no todo pickups until M1, owner #1093 7609112756). If it lands before the ONE re-anchor, that re-anchor absorbs it with this ticket as the named cause. Either order is an owner/lead call.
- Whether the scorer framework has a tick or end-of-run hook for "nothing happened" rules. If it has none, adding one is part of the design and goes through rpg-planner.

## Durable state, lifecycle and clocks
N/A for world state. The scorer's per-run flags (`_zero_*_fired`) live for one scoring pass.

## Problem
A penalty for "no activity after tick N" is scored only when the activity happens, so it punishes late activity and never punishes none.

## Approach
Evaluate the gate when it passes, not on the first activity event; credit the activity normally.

## Revert Path
One commit on the scorer plus its tests; anchors are untouched until a separate re-anchor.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
