---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS

## Title
A body sets out to join a guild only for a hall it remembers (M1 item 4, slice S2b-ii PR B, join row)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 151-400; layers 3

## Request Summary
PR B of the three in plan v2 (agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md), cut from TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES when that ticket was narrowed to PR A. The plan and its design-fit reply are approved: do not re-plan.

Narrowed 2026-12-26 (rpg-planner): this ticket is the guild JOIN row with the sign, refusal and save work it needs. The guild VISIT row is TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS, because two open u24 changes rewrite the visit scorer. The order and rulings are in this ticket's own plan.md.

## Scope
As written in agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md:
- "Three PRs", row B, the guild join half (its one row leaves the allow-list).
- "Seams": `sign_serves`, `building_sign` (widened), `known_building_of_kind` for the guild readers.
- "The refusal carries a purpose": the `MEMBERSHIP` purpose and its writer.
- "The sign remembers the holder (new typed field, PR B)": `PlaceSign.holder`, `sign_serves`, the old-save fill.
- "Rows": guild join.
- "Tests": the hostile-held hall, taken-over-unseen and two-kinds cases.

## Out of Scope
- PR A (beds, gone places) and PR C (town).
- The guild visit: TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS.

## Acceptance Criteria
- [ ] Guild join sets out only for a hall the body remembers; with none there is no goal.
- [ ] A body that reaches a hall that does not serve it does not join; the hall is refused for membership and skipped inside the recheck window; a remembered hall whose sign does not serve it is not set out for.
- [ ] `PlaceSign.holder` has one writer (`building_sign`), is never read from afar, and an older save loads with no holder.
- [ ] The guild join row leaves the true-map allow-list.
- [ ] Gate-world digest moves are watched in the daily world review after merge (#1093 8024911069). Pin and expectation changes are asked first.
- [ ] Bible 04, the parity rows and mechanisms.yaml match.

## Related Tickets
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (PR A, done)
- TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES (PR C; uses `sign_serves`)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/guild_join_scorer.py, src/engine/known_places.py, src/engine/serves.py, src/core/cognition.py, src/engine/checkpoint_fields.py

## Assumptions / Open Questions
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md, last paragraph: the holder has one writer; "holder not known" and "held by nobody" answering alike is said in the field's text.
- Plan section "The sign remembers the holder" says to confirm in code that a changed holder counts as a changed sign.
- Line numbers: re-check against main at start (plan section "Re-checked against 19770e06f").

## Durable state, lifecycle and clocks
`PlaceSign.holder` (new typed field, written by perception, arrival and start knowledge, refreshed on the next sight) and the `membership` purpose of `KnownPlace.refusals` (expires after `place_recheck_ticks`).

## Problem
Guild join and guild visit still pick the nearest hall on the true map.

## Approach
Pick the hall from known places with one rule for all kinds (`sign_serves`); learn a membership refusal at the door.

## Revert Path
Revert the PR. A checkpoint written with the new field is refused by the older code.

## Implementation Notes
- `PlaceSign.holder` is written by `building_sign(state, building, settings)` only, from `controlling_faction` (`serves.py`, the former private helper). The canonical dict carries it only when set.
- `sign_serves(subject, sign)` and `held_against` share one hostility question (`_hostile_holder`).
- `arrival_refusals` writes and clears `RefusalPurpose.MEMBERSHIP` on a `guild_join` arrival at a guild's hall; `GuildJoinPhase` ends a refused project ABANDONED, `ProjectEnd.WAY_CLOSED`, in the same tick.
- `GuildJoinScorer` picks with `known_building_of_kind`; its row left the true-map allow-list (F1 6 to 5).
- `known_places.py` now imports `serves` at module top (the lazy import of it is gone).
- Parity ledger and `registries/mechanisms.yaml` wait for the milestone (rpg-planner).

## Test Summary
New: `tests/mechanic_scenarios/test_guild_join_from_a_known_hall.py` (4 cases, real kernel), `tests/unit/engine/test_guild_hall_from_known_places.py`. Extended: the guild join phase and scorer tests, the known-places writer tests.
Worker runs: `tests/unit/engine` 3124 passed, 3 skipped; `unit/ai` 252; `unit/strategic` 1205 passed, 1 failed; `unit/core` 553; `unit/world` 834; the edited integration and mechanic-scenario files 53.
The one failure is `test_project_end_sites.py::test_the_files_that_end_a_project_are_the_known_ones`: `engine/pipeline_phases/guild_join.py` now calls `end_record` and is not on the known list. Left red pending rpg-planner.
Not run by the worker: `tests/unit/tools`, `tests/architecture`, the rest of `tests/mechanic_scenarios`, mypy.

## Files Changed
- src: `ai/goals/guild_join_scorer.py`, `core/cognition.py`, `core/strategic.py`, `engine/checkpoint_fields.py`, `engine/known_places.py`, `engine/pipeline_phases/guild_join.py`, `engine/serves.py`
- docs: `mechanics/04_strategic_cognition.md`, `mechanics/07_social_political_dynamics.md`, `guidelines/intentional_divergences.md` (2.313)
- tests: the two new files above and the call sites of the new `building_sign` signature (`git diff --stat 643e03ed8`)

## Completion Summary
