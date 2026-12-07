---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261207-THE-SIMQ-FLAG-OVERRIDE-SILENTLY-IGNORES-OFF-AND-THE-FLAG-DEFAULT-COMMENT-IS-STALE
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-THE-SIMQ-FLAG-OVERRIDE-SILENTLY-IGNORES-OFF-AND-THE-FLAG-DEFAULT-COMMENT-IS-STALE

## Title
The SimQ feature-flag override silently ignores "OFF", and the flag-default comment and guide still say defaults never reach real runs

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by lane C (rpg-implementer-3) in the cognition A3 per-flag read, read2 v2: /mnt/data2/rpg-measure/cognition_part_a/read2_a3_off_flags.v2.md, sha256 77fbc74ac2d1b06cf250aa933708385852f5690ccc238523ba5ffc5c5169e7dd. Checked by rpg-planner on origin/main 40f51a393 (inspected). Withdrawal record: #1045 7471680073. Filed by rpg-planner on 2026-12-07.
1. tools/calibrate_simq.py:259-267, `_parse_flag_value`, maps ON/TRUE/1/YES, STRICT and SHADOW, and returns None for anything else, including "OFF". The callers (:273, :281) skip None. So `ENABLE_X=OFF`, or "OFF" in a profile's `feature_flags:` block read through this path, is silently ignored, and an ON-default flag can't be switched off for a SimQ run.
2. src/domains/optimization/feature_flags.py:92-118 still says the ON default "does not currently reach real runs". That is no longer true: src/engine/kernel.py:105-121 seeds state.feature_flags from the manager defaults (TCK-20260913-FEATURE-FLAG-DEFAULT-DOES-NOT-PROPAGATE-TO-STATE-FEATURE-FLAGS, done). docs/guides/feature_flags.md is stale too. The stale comment misled the cognition design draft (D-e) and one withdrawn owner question.

## Scope
1. `_parse_flag_value` accepts OFF (and FALSE/0/NO) as FeatureMode.OFF. An unknown value is an error naming the flag, not silently skipped.
2. Rewrite the stale comment at feature_flags.py:92-118 to the current truth, citing kernel.py:105-121.
3. Refresh docs/guides/feature_flags.md: which flags are ON or OFF by default, how a run sets one (env vs profile block vs state), and the 9-of-17 env-settable limit from read2.
4. Tests: OFF via env and via the profile block reach state.feature_flags as OFF; an unknown value raises.

## Out of Scope
- Changing any flag's default.
- The A3 trials (TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME). Until this lands, their kit sets values through the profile block or state and asserts what it got.

## Acceptance Criteria
- An ON-default flag can be set OFF through calibrate_simq, with a test.
- The comment and guide match the code.
- No existing test expectation moves without an owner ask.

## Related Tickets
- TCK-20260913-FEATURE-FLAG-DEFAULT-DOES-NOT-PROPAGATE-TO-STATE-FEATURE-FLAGS (done)
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON

## Related Docs
- docs/guides/feature_flags.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/read2_a3_off_flags.v2.md

## Related Code Areas
- tools/calibrate_simq.py
- src/domains/optimization/feature_flags.py
- src/engine/kernel.py (read only)

## Assumptions / Open Questions
- Whether any committed profile already writes "OFF" expecting it to work. Grep data/ first. If one does, its runs change when this lands; report it.

## Durable state, lifecycle and clocks
state.feature_flags only, set at run start; no new state.

## Problem
A flag set OFF for a SimQ run is silently ignored, and the docs describe a propagation gap that was already fixed.

## Approach
Accept OFF in the parser, raise on unknown values, and correct the comment and the guide.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
