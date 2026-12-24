---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
date: 2026-12-24
tags: [testing]
---

# Plan: four checks in the daily batch

Accepted by rpg-planner (2026-12-24); its answers below replace the sections above them where they differ. No change in src/, data/ or config/, and none in the harness files (the gate baselines stay valid).
A check that cannot read its data says "not read" and turns the report red; it is never shown as passed.

## 1. Four hard-rule rows (alarm)
`nightly_batch_metrics.compute` imports the four `_check_*` functions with `_read_events` and `_channel` and stores `{V1, V2, V6, V8}` counts and
examples in the cell. Count > 0 is an alarm. No tally in the events file means "not read".

### A rule already broken on main (accepted)
An alarmed batch never becomes the last good batch, so one known break would leave the batch without a comparison every day. Proposed by
testing-planner: `known_rule_breaks: {world: {V<n>: ticket}}` in the config. A listed break is shown with its ticket and count and does not
alarm; a break in another world or of another rule alarms. An entry that stops breaking is shown as "no longer breaks", so it gets removed.
Accepted (answer 6).

## 2. Hash seeds (alarm)
- One extra job runs one cell as its own child with `PYTHONHASHSEED=1`; the other side is the same cell of the normal shard (seed 0).
- Full state: a walk over every `AuthoritativeState` dataclass field in the metrics module (dicts and sets sorted, caches left out by name), one
  digest per field, so a difference names the field. The canonical hash is compared too.
- Cell: `crowded_frontier` seed 42 (233 s in run 51546643261).

## 3. Repeated move or pursuit (listed only, first week)
- Start from a recompile of the world (positions, tasks), then apply `iter_updates` in order, carrying values forward; added entities arrive in
  `entities_add`.
- A held ENTITY_MOVE is ended by calling `end_overwritten_move` itself on the rebuilt task, not by copying it.
- Flag once per body and episode: ENTITY_MOVE, same target and reason for more than 100 ticks, and the smallest distance to the target not
  improved in that time. A pursuit (`target_id`) is measured to the target body's current position, else `target_position`. Guards (mode GUARD
  with the two guard reasons) are left out; sleep, rest, work, interact, hold and idle are not ENTITY_MOVE.
- A replay whose manifest is not complete or reports dropped records is "not read".
- Report: count per world and seed, and the first three examples (body, tick, target, reason).

## 4. Tick time (listed)
`compute` records its own duration; the report shows `(wall - compute) / ticks` in ms per cell beside the last good batch. It includes compile
and imports, and runner speed varies. Both new keys are left out of the `repeat` comparison.

## Also in this PR
`highland_traverse` in `known_losses` names TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN (testing-planner).

## Tests and proof
For each check one that fires and one that stays quiet, on records in the replay's real shape (a fixture cut from a real chunk); a long walk
that keeps getting closer and a guard stay quiet; a planted field difference turns the hash check red. Then one dispatch on the branch, with the
added seconds per cell in the ticket. Ask testing-planner before starting it (the Tests queue must be short).

## rpg-planner's answers (accepted; binding)
1. The four private `_check_*` imports and `MovementCandidateSelector.end_overwritten_move` are fine. One test imports them by name.
2. One digest per field. Sort sets and dict keys; keep LIST order. Leave out by name only: every `AuthoritativeState` field starting with `_`,
   `occupancy_snapshot`, `movement_cache`, `route_plans`, `world_indexes`, `semantic_entity_indexes`, `transient_claims`; on `EntityState` the
   `_` caches (`_readonly_cache` points at the entity). `compare=False` is not the rule: feature_flags, pending_information_responses,
   pending_self_model_information_events, information_source_profiles and the episode snapshots are read.
3. Measure to the target body's current position only for moves `MovementCandidateSelector.tracked_move_kind` names; any other move, or a gone
   target, to `target_position`. A flight is never measured as a pursuit (`FLIGHT_REASONS`).
4. Do not carry `navigation.target` from `target_set` alone (NavigationPatch can drop or clear it): the check does not use it.
5. Hash pair: `crowded_frontier` seed 42, hash seed 1 against 0.
6. `known_rule_breaks`: starts empty; covers V1, V2, V6 and V8 only; each entry names an open ticket given by rpg-planner; the report shows the
   count beside the last batch's. V6 from kill gold is expected until #1278 lands.
Repeated moves stay listed only for the first week; the list goes to rpg-planner when the week ends.

**Correction (replaces answer 3's scope):** measure to the target body only when `tracked_move_kind` returns `pursuit`, `intercept` or
`bracketing`. Leave `kiting`, `guard_obligation` and `guard_ally` out of the check completely (kiting steps away on purpose). Test that a kiting
body stays quiet.

## Deviations
- The state walk also leaves out `EntityState.timeline`: it holds observability events with random ids and wall-clock times.
- The report side is a further new module, `nightly_batch_checks.py`, so `nightly_batch_compare.py` does not grow.
- The repeat check also reads "not read" when the replay's REFINED_UPDATE count differs from the tick count.
- A batch whose `seeds` leave out the pair's seed reads "hash seeds: not read" and is red.
- The real-kernel metrics test now runs 150 ticks, not 20, and compares the replay walk's bodies with the final state.

**Accepted (rpg-planner, 2026-12-24, relayed by testing-planner):** `EntityState.timeline` is left out of the hash-seed check by name
(observability only; no decision reads it). Its length and event types are not compared either.
