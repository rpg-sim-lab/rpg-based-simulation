---
status: active
layer: observability
authority: P1
audience: agent
tags: [observability, schema, cognition]
---

# Goal Choice Trace Contract — `goal_choice_trace.jsonl`

**Implemented by:** TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
**Related:** [`decision_trace_contract.md`](decision_trace_contract.md) (adventure route options only)

## Overview

`goal_choice_trace.jsonl` records the **tier-5 goal competition** of `StrategicIntelligenceSystem.evaluate_strategic_intent`
(`src/systems/strategic_systems/intelligence.py`): the scorers' goal kinds (`GoalRegistry.get_all_scores`), a due committed intention,
the routine/role boosts, leadership influence and score modifiers, then the sort and the winner rule. One line per competition, so a
reviewer can see **which goal kind won, which kinds came next and with what scores, and which pass lifted or sank a kind** (`base_utility`
against `utility`).

It is report-only. It changes no score, no sort and no winner, reads no clock and draws no random number, and writes no simulation state.

> **winner = top of the competition, not necessarily the adopted project (lock t+10, switch margin).**
> After the winner is chosen the strategic code can still keep the current project (its lock and the switch margin in
> `evaluate_project_switch`), resume a live record of the same kind, refuse for lack of a free project slot, or defer. The trace stops at
> the sort winner on purpose: adoption is spread over several returns after the winner rule.
> **To see adoption, join this record with the replay's project change at the same `(tick, entity_id)`.** Do not read `winner` as the goal
> the body now pursues.

The adventure route trace (`decision_trace.jsonl`) is a different record: it ranks adventure *route families* inside the single
`z_adventure_route` goal kind; this file ranks goal *kinds* against each other.

## Switch (off by default)

| Setting | Value |
|---|---|
| Flag | `OBS_GOAL_CHOICE_TRACE` (`ObservabilityConfig.is_goal_choice_trace_enabled`) |
| Default | **off in every observability mode**, DEBUG and CERTIFICATION included: the flag is in no mode mapping |
| Turn on | env var `OBS_GOAL_CHOICE_TRACE=1` (or the `SIM_` / `RPG_` prefix), or `ObservabilityConfig.set_flag_override("OBS_GOAL_CHOICE_TRACE", True)` |
| Needs | observability mode other than OFF (the Kernel builds the writer only then) |
| Off cost | one global read per competition (`get_active_goal_choice_writer()` is `None`); no writer, no thread, no file |

## Files

```
data/runs/{run_id}/goal_choice_trace.jsonl          one JSON object per line, keys sorted
data/runs/{run_id}/goal_choice_trace_summary.json   written at close
```

Order: ticks ascending; within a tick, in the order the competitions ran. Floats are rounded to 4 places. No tick index in version 1 (read
sequentially; an index is a later ticket if a reader needs random access).

## Record (`schema_version` 1)

```json
{
  "schema_version": 1,
  "tick": <int>,
  "entity_id": <int>,
  "floor": <float>,                 // the winner floor (20.0), read from the constant the competition uses
  "winner": <candidate|null>,       // the competition's winner, or null (see `outcome`)
  "candidates": [<candidate>, ...], // every kind with utility > 0 after the passes, in the competition's own order
  "n_nonpositive_utility": <int>    // kinds scored 0 or less: counted, not listed
}
```

Candidate:

```json
{
  "kind": "hunger",                  // GoalKind value
  "utility": 80.0,                   // after routine/role boosts, leadership influence and score modifiers (the number the sort uses)
  "base_utility": 50.0,              // the scorer's own utility before the land price and those passes; null when the kind has no 1:1 match
  "land_price": 0.0,                 // what the harm of the goal's land took off the score, before the modifiers (Bible ch04, "The Price Of Land")
  "rank": 1,                         // 1-based position in the competition's sort order (-utility, kind)
  "target_id": "inn",                // string or null
  "has_position": false,             // whether the candidate carries a target position
  "outcome": "winner",               // winner | lower_rank | below_floor | no_target | no_free_place | served_by_current
  "from_committed_intention": false  // always false: nothing injects such a candidate; the field stays because the row format is versioned
}
```

`outcome`: `winner` is the first candidate in order that is at or above the floor and has a target id or a position (the winner rule at
`intelligence.py`, `TIER5_WINNER_UTILITY_FLOOR`, defined in `src/core/active_goal_choice_trace.py`); `below_floor` and `no_target` name why a candidate above the winner did not win;
`lower_rank` is a candidate that would qualify but sits below the winner. `leave_land` always stands last, whatever its utility (Bible ch04, "Leaving Land That Harms").
With every project place taken, two more outcomes name a qualifying candidate that did not win: `no_free_place` (it would need a new place, so it was left out before the pick) and
`served_by_current` (the live current project already serves it, so that project goes on; only an escalated need below it can still win).

`kind` values are the `GoalKind` values (`src/core/strategic.py`). The adventure goal kind is `z_adventure_route`.

## Summary file

```json
{"schema_version": 1, "records_written": <int>, "records_dropped": <int>, "kinds_seen": ["fatigue", ...]}
```

`records_dropped` is the count of entries the bounded queue refused under pressure. **A trace with `records_dropped > 0` is incomplete**; the
queue floor is 100,000 entries so a gate-world run should not drop.

## Hot-path safety

`GoalChoiceTraceWriter.write_competition` builds the record and enqueues it on a private bounded queue; a private `QueueDrainWorker` does the
file I/O (`docs/architecture/observability_hot_path_safety_contract.md` section 3). Guards: `tests/architecture/test_goal_choice_trace_guards.py`.
The slot module `src/core/active_goal_choice_trace.py` lives in the lowest layer, so the strategic system reads it without an upward import, and it is dependency-free so an OFF-mode process does not load the cognition package. The Kernel starts and stops the writer through `start_goal_choice_trace` / `stop_goal_choice_trace` in `src/observability/cognition/decision_trace_writer.py` (the module it already imports for its trace sinks, only when observability is on).

## Verification

- Record shape, order, outcomes, base utility join: `tests/unit/observability/test_goal_choice_trace.py`.
- Real Kernel: flag off creates nothing; flag on writes one valid record per competition; **trace on and off give equal state hashes every tick**;
  two seeded runs give identical traces: `tests/integration/observability/test_goal_choice_trace_kernel.py`.

## Limits

- Sort winner only, not adoption (see the box above).
- Only kinds scored above zero are listed; `n_nonpositive_utility` counts the rest.
- Entries can be lost under queue pressure; read the summary file.
- Volume per run has not been measured; a gate-world run writes one record per body per strategic evaluation.

## Reflex records — `reflex_trace.jsonl`

**Implemented by:** TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED (owner direction: every action that bypasses goal scoring is listed and traced; reworking them is the cognition milestone's job).

A **reflex** is a fixed rule in the tactical pass (`TacticalDecisionSystem.evaluate_entity_intent`) that sets an entity's action before, or instead of, the goal competition. The inventory is the stored table `reflex_paths_inventory.md` with the ticket; each path still in the code has a `ReflexId` (`src/core/reflex_id.py`), and a deleted path has none. The goal competition above ranks goal kinds; it never sees a reflex. This second record says **which reflex set the action, with the numbers its gate used**.

Report-only, like the competition record: `note_reflex` (`src/engine/tactical_reflex.py`) returns the update it was given unchanged, reads no clock, draws no random number and writes no state; a failing writer never reaches the decision.

| Setting | Value |
|---|---|
| Flag | `OBS_REFLEX_TRACE` (`ObservabilityConfig.is_reflex_trace_enabled`), **separate** from `OBS_GOAL_CHOICE_TRACE`: a record per brain decision is far more volume than a record per competition |
| Default | off in every mode (in no mode mapping); on by env (`OBS_REFLEX_TRACE` / `SIM_` / `RPG_` prefix) or `set_flag_override` |
| Writer | the same run-scoped writer, queue and drain worker as the competition trace; it exists when either flag is on, and each record type checks its own flag |
| Off cost | one global read per reflex site (`get_active_goal_choice_writer()` is `None`) |

```
data/runs/{run_id}/reflex_trace.jsonl          one JSON object per line, keys sorted
data/runs/{run_id}/reflex_trace_summary.json   {"schema_version", "records_written", "records_dropped", "reflexes_seen"}
```

```json
{
  "schema_version": 1,
  "tick": <int>,
  "entity_id": <int>,
  "reflex": "REST_IN_PLACE",            // a ReflexId
  "reflex_class": "survival_override",  // survival_override | flight | group_duty | combat_positioning | combat_engage | objective_step
  "inputs": [{"name": "sleep_debt", "value": 31.1, "threshold": 20.0, "op": ">="}],  // the values the gate used; threshold/op are null for a plain fact
  "preempted_goal": {"kind": "fatigue", "project_id": "p1"}   // null when no project was held
}
```

- `preempted_goal` is **what the body held** (the current project's kind and id), not the result of a new competition; none is run. To see which goal the strategic pass would have chosen, join with `goal_choice_trace.jsonl` at the same `(tick, entity_id)`.
- **`STEP_ASIDE`** is an idle decision of a body on a door tile. Its one input is the plain fact `tile_found`: true when the update walks the body to an allowed tile, false when the search has none and the body stays. The record changes nothing.
- **A won flight is recorded** as `FLEE_THREAT` or `KEEP_DISTANCE` with the danger as its input; a flight that loses the comparison (a felt lethal free swing included) is not a reflex record, it shows in the comparison record.

### Comparison records (same file, same flag)

One record per comparison the tactical pass makes (ch04, "One comparison"), written beside the reflex record of the action taken. A turn with nothing to compare writes none; the goal layer's own questions (`flee_bid`, `beats_keeping_away`, `beats_to_start`) write none.

```json
{
  "schema_version": 1,
  "record": "comparison",              // a reflex record has no "record" key
  "tick": <int>,
  "entity_id": <int>,
  "danger": <float>,
  "threats": [{"id": <int>, "standing": "<ThreatStanding>", "band_gap": <int>}],   // band_gap: the subject's power band minus the threat's
  "proposals": [{"action": "STRIKE", "subject": {"kind": "BODY", "ids": [24]}, "terms": {}, "bid": <float>, "head_start": <float>, "total": <float>}],
  "winner": "STRIKE"                   // a held action, "CARRY_ON", or null when nothing is started
}
```

Comparison records count in the reflex summary's `records_written` and `records_dropped`; they add nothing to `reflexes_seen`.

- **File order is not guaranteed** when the brain runs on worker threads (`max_worker_count > 0`); every join (with the competition trace or the replay) sorts by `(tick, entity_id, reflex)`.
- `records_dropped > 0` means the trace is incomplete; a drop never changes simulation state. The queue is shared, so `goal_choice_trace_summary.json` counts its own drops net of reflex drops.
- The constants the gates use are code constants and the order is fixed and the same for every kind unless a property gates it (Bible 04, "Reflex paths (limits)").

Verification: `tests/unit/observability/test_reflex_trace.py` (record, flag, writer, overflow, start hook), `tests/unit/engine/test_reflex_trace_sites.py` (pass-through, decision equal with the trace off, on and failing, one comparison record per comparison, every id has an emission site), `tests/integration/observability/test_reflex_trace_kernel.py` (real Kernel: flag off creates nothing; on writes valid records; state hash equal every tick).
