---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-BAD-INTERRUPTION-SETTINGS-NAME-FAILS-ON-THE-FIRST-SLEEPER-CHECK-NOT-AT-CATALOG-LOAD
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-A-BAD-INTERRUPTION-SETTINGS-NAME-FAILS-ON-THE-FIRST-SLEEPER-CHECK-NOT-AT-CATALOG-LOAD

## Title
A bad name in interruption_settings fails on the first sleeper check, not when the catalog loads

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 10-30; layers 2

## Request Summary
From owner decision #1093 7685488528 (an external AI review of PR #1123, verified by lead-planner-u24 against the code).
The names in data/content/strategy/interruption_settings.yaml are not checked when the catalog loads. A misspelled stimulus, or a missing hold for an action the code holds, raises a bare KeyError mid-run, on the first tick a sleeper is checked.
Code at d131b1033 (PR #1123 head):
- `is_interrupted`: src/engine/interruption.py:31 reads `settings.holds[held_action]`, and :32 reads `STRENGTH_OF[name]` for each stimulus name.
- `STRENGTH_OF`: src/engine/interruption.py:25, the stimuli the code can read ("hunger", "hit").
- The only caller: src/engine/scheduler.py:85, `is_interrupted(ent, state.tick, "sleep")`. "sleep" is a literal there; there is no list of held actions.
- The schema: `InterruptionSettingsDefinition`, src/content/schema.py:509-519; its only check is that "hit" has a strength (:514-519).
- The loader: the `strategy.interruption_settings` family, src/content/repository.py:161; read by src/content/interruption_settings.py:19-25.

## Scope
1. One named list of held actions the code holds (today "sleep"), used by the scheduler call.
2. At catalog load: every stimulus name is a key of `STRENGTH_OF`, and every held action has a hold. A bad or missing name fails the load with an error that names the key and the file.
3. Decide where the check lives (schema validator or `CatalogValidator` in src/content/validator.py) so src/content does not import src/engine the wrong way.

## Out of Scope
- The hold and stimulus values themselves (owner design values).
- New stimuli or new held actions.

## Acceptance Criteria
- Loading a catalog with an unknown stimulus name fails with an error naming that key.
- Loading a catalog whose holds lack a held action ("sleep") fails with an error naming that key.
- A test for each, plus the shipped file still loads.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (the interruption rule, owner #1093 7652092887)

## Related Docs
- docs/content/pipeline_contract.md (Catalog Validation)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/interruption.py, src/engine/scheduler.py
- src/content/schema.py, src/content/interruption_settings.py, src/content/validator.py, src/content/repository.py
- data/content/strategy/interruption_settings.yaml

## Assumptions / Open Questions
- `STRENGTH_OF` lives in src/engine. If the content layer must not import it, the stimulus names move to a small shared constant both read. The plan says which.
- Extra holds for actions no code holds: error or warning? Default: error, so a typo cannot hide.

## Durable state, lifecycle and clocks
No new durable state. The settings are a catalog record, part of the catalog fingerprint.

## Problem
A typo in the interruption settings file passes the load and crashes the run on the first sleeper check with a bare KeyError.

## Approach
Name the held actions once, and validate the file's names against them and `STRENGTH_OF` at load.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
