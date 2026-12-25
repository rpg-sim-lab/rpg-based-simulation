---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM
phase: done
date: 2026-12-24
tags: [combat]
---

# TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM

## Title
A heal on the tick of a hit hides the hit from the event stream

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 3; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT. The combat events read the tick's net health change (`CombatUpdate.hp_delta`), so a heal of the same tick changes or hides them. Executed: a body at 5 HP takes a killing hit of 7.

| heal on that tick | `combat_damage` |
|---|---|
| none | damage 7 |
| town heal (+1) | damage 6 |
| vitality point (+10) | no event; `entity_killed` still fires |

The land's drain is in the same number, so it is shown as part of the hit (by reading).

## Scope
1. `combat_damage`, `combat_initiated`, `near_death_survival` and `combat_engagement_ended` with outcome CAUGHT_FLEEING share the `hp_delta < 0` gate in the combat shaper: read the hits' own damage, and the health the health rule leaves.
2. `commitment_abandoned` in the strategy shaper computes its health the same way, so a body killed beside a large heal can read as quitting its project instead of dying (read; only the classifier was run, not the shaper).
3. First give the fake updates in `tests/unit/observability/test_event_shapers.py` a real `CombatUpdate`: about 28 of its tests build a mock with no `damage_taken` and break on any read of it. Then see whether an expected value moves; tell the planner before changing one.

## Out of Scope
Who dies, the death record, the death ledger and the attack rows: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT.

## Acceptance Criteria
1. The three rows above all show damage 7, and the events of item 1 fire with and without the heal.
2. A body killed beside a large heal does not emit `commitment_abandoned`.

## Related Tickets
TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

## Related Docs
docs/mechanics/01_entity_anatomy.md (Death Attribution); docs/engine/known_limitations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM/

## Related Code Areas
src/observability/event_shapers.py; src/core/health_rule.py

## Assumptions / Open Questions
No expected value moved.

## Durable state, lifecycle and clocks
No new state.

## Problem
The combat events read the tick's net health change (src/observability/event_shapers.py:223 on main before this change), so a heal or the land's drain on the tick of a hit changed or hid the hit.
## Approach
Read the tick's `FightBlow` hits (`src/observability/hit_events.py`); health comes from `health_rule`. One `combat_damage` row per attacker; the other events stay one per body. `is_lethal` is true only when the hits alone took the last health.
## Revert Path
Revert the PR: observers only, no state, save or digest change.
## Implementation Notes
Also found: on draining land the update is labelled HAZARD, which dropped a non-lethal hit with no heal at all. Fixed by the same gate.
`combat_initiated` is now "was at full health and was hit"; the old second test (health ended below max) would hide a hit a heal made good.
The older extractor (flag off) keeps the defect (limits line). Merged-attacker readers: TCK-20261225-TWO-ATTACKERS-ON-ONE-BODY-IN-ONE-TICK-ONLY-THE-LAST-IS-NAMED.
Run data (S12): 3480 directories under this worktree's data/runs written by this session, ids in stored_artifacts/TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM/cleaned_run_ids.txt; `workers` and four fixed test names that tickets mention are kept.

## Test Summary
Real kernel, default flags, human and wolf, one tick: a hit of 7 beside a heal of 10, the same hit on draining land, and the control. 4 of its 6 cases fail on the old shaper. Unit tests for two attackers, two blows of one, heal and lethality, near death, abandonment.
One test's control changed, no expected value: `test_the_event_shapers_emit_nothing_new_for_a_routed_blow` no longer strips the hit record itself.
Merged tree: observability, movement and combat 1890 passed, 1 failed (`test_recipe_learned_fires_through_real_kernel_tick_once`, the 60 s limit, seen before this change); type gate and health check pass.
## Files Changed
src/observability/hit_events.py (new), src/observability/event_shapers.py, two docs, four test files.
## Completion Summary
Combat events show each hit with its own damage. Combat event counts rise from this date.
