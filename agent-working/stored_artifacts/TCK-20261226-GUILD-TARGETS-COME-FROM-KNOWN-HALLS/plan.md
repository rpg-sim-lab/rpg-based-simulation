---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS
artifact_type: plan
tags: []
date: 2026-12-26
phase: open
---

# Plan: guild join from known halls

The design is plan v2, PR B: `agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md`, with its design-fit reply (FIT) in the same folder. This file holds only the order of work and rpg-planner-ubuntu's rulings for the join half. Read against main 059e9d805.

## Still true on main 059e9d805
`known_building_of_kind`, `refused_for`, `with_refusals`, `PlaceRefusal` and the `RefusalPurpose` values TRADE_OR_WORK and BED exist (PR A). `PlaceSign.holder`, `sign_serves` and MEMBERSHIP do not. #1422 and #1424 changed none of these.

## Commits
1. **The sign remembers the holder.** `PlaceSign.holder: Optional[str] = None`, in the canonical dict only when set. `building_sign(state, building, settings)` is its one writer: the value is what `_controlling_faction` in `src/engine/serves.py` reads. `state` is a required argument (no default, so no caller can forget the holder); `_building_place` gets it too. A fill row in `checkpoint_fields`: an older save has no holder. A changed holder counts as a changed sign and is stored at the next sight, not after the refresh age: check `remember`, and test it.
2. **`sign_serves(subject, sign)` in `serves.py`:** the body keeps coin, and the holder is unknown, nobody, or not hostile to the body's faction. The hostility question has one home, shared with `held_against`.
3. **The refusal.** `RefusalPurpose.MEMBERSHIP`. Its only writer is `arrival_refusals`: the current `guild_join` project has arrived at a hall and `serves` says no. A served arrival clears it.
4. **The door says no.** Today `GuildJoinPhase` joins whoever arrives. A hall that does not serve the body gives no join; the project ends ABANDONED with `ProjectEnd.WAY_CLOSED` through `end_record` in that tick (add this case to the enum's text). `join_reach` and the arrival distance are both 1.0, and both steps read the tick's starting state, so refusal and end fall on the same tick: assert that in a test.
5. **The scorer.** `GuildJoinScorer` picks with `known_building_of_kind(state, entity, guild_id, RefusalPurpose.MEMBERSHIP, reachable=<the sign serves the body>)`. The project keeps today's plain building id as `target_id`; the position is the remembered one. No known hall: score 0. The row leaves the allow-list of `test_true_map_place_lookups_have_an_allowlist` and its count goes down by one.
6. **Docs:** Bible chapter 04 and the guild part of chapter 07; divergence 2.313 in `docs/guidelines/intentional_divergences.md`. The parity ledger and `registries/mechanisms.yaml` wait for the milestone (rpg-planner).

## Counted before the start
Compiled worlds, seed 42, bodies whose occupation wants a guild / that know a hall at the start: crowded_frontier 3/3, frontier_marches 4/3 (the fourth is a shaman far from town), urban_political 3/3, lifecycle_full_coverage_world 3/3. Joining goes on.
