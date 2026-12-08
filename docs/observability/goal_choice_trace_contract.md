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
  "winner": <candidate|null>,       // the sort winner, or null when no candidate clears the floor with a target
  "candidates": [<candidate>, ...], // every kind with utility > 0 after the passes, in the competition's own order
  "n_nonpositive_utility": <int>    // kinds scored 0 or less: counted, not listed
}
```

Candidate:

```json
{
  "kind": "hunger",                  // GoalKind value
  "utility": 80.0,                   // after routine/role boosts, leadership influence and score modifiers (the number the sort uses)
  "base_utility": 50.0,              // the scorer's own utility before those passes; null when the kind has no 1:1 match, or for a committed intention
  "rank": 1,                         // 1-based position in the competition's sort order (-utility, kind)
  "target_id": "inn",                // string or null
  "has_position": false,             // whether the candidate carries a target position
  "outcome": "winner",               // winner | lower_rank | below_floor | no_target
  "from_committed_intention": false  // the candidate synthesised from a due committed intention
}
```

`outcome`: `winner` is the first candidate in order that is at or above the floor and has a target id or a position (the winner rule at
`intelligence.py`, `TIER5_WINNER_UTILITY_FLOOR`, defined in `src/core/active_goal_choice_trace.py`); `below_floor` and `no_target` name why a candidate above the winner did not win;
`lower_rank` is a candidate that would qualify but sits below the winner.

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
