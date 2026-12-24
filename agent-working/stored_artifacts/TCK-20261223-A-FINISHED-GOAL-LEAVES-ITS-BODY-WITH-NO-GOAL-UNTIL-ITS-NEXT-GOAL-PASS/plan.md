---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS
phase: open
date: 2026-12-25
tags: [strategy]
---

# Plan: end a goal and choose the next one in the same pass

Base: main d1641d699. Branch `finished-goal-next-goal-same-pass`. Everything below is from reading; nothing was run.

## Decision: same pass, not a next-tick wake

Goal passes happen only when the cadence is due (10 ticks NORMAL, 20 CONSTRAINED, 50 DEGRADED, 100 SURVIVAL) or `has_new_report`. A queue slot alone gives no goal pass.

| | Same pass | Wake next tick |
|---|---|---|
| Goal passes per tick | unchanged | +1 for each goal ended the tick before |
| Extra work | one extra evaluation inside the pass that ends a goal (at most 1 per body per pass) | a tier 1 slot (served outside the budget) plus a full pass |
| State | none | the wake must be derived from "ended last tick"; most completion branches write no `ended_tick`, so they would all have to |
| Gap with no goal | 0 ticks | 1 tick |

Same pass.

## Endings, and what each carries besides the closed project

All in `intelligence.py`. L = lead suppression (`leads_add_or_update`, `leads_remove`), B = `boredom_delta` of +0.1 on the current kind.

| # | Ending | Status | Also carries |
|---|---|---|---|
| 1 | detour reaches its location (`_resolve_active_objective`) | COMPLETED | L (no B) |
| 2 | 20 rejected ticks | ABANDONED | L, B, +0.5 boredom on the kind |
| 3 | `close_entity_target_project` (target gone, contract, report, retreat clear) | by outcome | L, B. A moved retreat window stays ACTIVE and is not an ending |
| 4 | harvest node not open | COMPLETED | L, B |
| 5 | hunger below 20 | COMPLETED | L, B |
| 6 | rested | COMPLETED | L, B |
| 7 | career change no longer open | COMPLETED | L, B |
| 8 | resolve_blocker timeout | ABANDONED | L, B, blocker `failure_count` and suppression |
| 9 | shop not functional | ABANDONED | L, B |
| 10 | fused pass auto-resolve (blockers cleared or item held), before the goal pass | COMPLETED | blockers resolved, `craft_target` cleared |
| 11 | fused pass give-up limit (`consume_giveup_records`), before the goal pass | ABANDONED | navigation experiences, records cleared |

10 and 11 have the same defect in another form: the goal pass is handed a view that overlays only blockers, so it still sees the project ACTIVE.

The detour resume branch already ends and chooses in one update.

## Change

One new pure module, `src/systems/strategic_systems/goal_end.py`:

- `staged_view(entity, update)`: the entity with the staged blockers, ended project records, lead changes, boredom deltas and cleared current ids applied. No write.
- `ends_current(entity, update)`: the update clears the current ids and holds a terminal record for the current project.
- `choose_after_end(entity, first, evaluate)`: if `ends_current` and `first` sets no new current id, return `first.merge(evaluate(staged_view(entity, first)))`; otherwise `first`.

Call sites:

1. `evaluate_strategic_intent_with_expiry`: wrap both returns. Every branch 1-9 is covered with no edit to any branch. It forwards the caller's keywords.
2. Fused pass: replace the six-line blocker overlay building `temp_entity` with `staged_view(entity, strat_up)`. Branches 10 and 11 are then seen by the goal pass, with no extra evaluation.

Nothing is lost: `StrategicUpdate.merge` appends every list, sums boredom, and a later non-None current id wins over `""`. The view applies what the first half staged, so the second half cannot undo a suppression, re-file a lead or ignore the +0.5 boredom. A suspended detour is resumed by the second half through the existing branch, which is what the next pass does today.

The second half cannot end a goal (it has no current project), so there is no loop.

`intelligence.py` line count: minus 5 at site 2, plus 1 import, site 1 line for line. Net smaller.

## Not re-adopting the ended goal

- Hunger and fatigue cannot: below 20 hunger, and below the rested debt of 5 with no project, their scorers name no target, so they are not eligible.
- Resolve_blocker: the suppression is in the view.
- General rule: if the second half's new current project has the same kind and matches the ended record's target (`project_target_matches`), return `first` alone. The body then waits for its next pass, as today. No state, no per-goal condition. It does not pick a runner-up.
- A repeat can happen at most once per pass, never every tick.

## Overlap

| Branch | Their lines | Mine |
|---|---|---|
| bed fix dc247d78f | `intelligence.py` imports (~133) and `eval_intents` (~281); `work_queue.py` | no shared line. Behaviour: its wake pass now also chooses when it ends a sleep goal |
| scored brain PR 2 a83d515bd | `intelligence.py` ~508 (`intent_up` adds `policy=`), ~962-990 (wrapper signature and both calls add `policy=`), also imports, ~281, ~1055, ~1143, ~1292 | direct text overlap at ~497-508 and ~975-990. Small; whoever lands second merges. The second half takes its own danger reading and needs `policy` forwarded |

## The 10 strict xfails (by reading)

They still fail on main (strict, and main is green), so the sweep fix alone cleared none.

- Expected to pass, 7: `40-False-goblin-42, -43, -49`, `6-False-goblin-42, -49`, `6-True-goblin-42, -43`. These are the ticket's slot cases; the difference is the pass that ends the goal and adopts nothing.
- Expected to stay red, 3: `40-True-goblin-42, -43, -49`. The held body is queued as urgent from tick 1 and the carried-load town walk runs before any goal pass. This plan does not touch that. Needs your ruling with rpg-designer's reading of A4.
- On scored brain PR 2, its 4 `small_plant_eater` reds are expected to pass: the retreat is then adopted in the pass that drops the finished fatigue goal. Its twin-side wrong step (empty case) is not addressed.

## Out of this change

Goals ended outside the goal pass still wait for the next one: sleep completion (`pipeline_phases/actions.py`), way closed (`building_arrival.py`, `tactical_objective.py`, `lodging.py`), guild join and visit. The ticket's title covers the goal pass only. Say if any of these should be in.

## Tests

- Unit, one row per ending 1-11: the same update sets a new current project; each fails on the old code.
- Rows: resolve_blocker suppression respected; no duplicate lead; abandon boredom seen; same kind and target not re-adopted; suspended detour resumed; a resumed project survives the capacity trim of that tick (the trim reads the unstaged entity; fix only if the row fails).
- Real kernel, default flags: a body whose fatigue goal completes holds a new goal the same tick; control without a finished goal.
- Mutant: `choose_after_end` returns `first`.
- Twin test: remove the 7 ids from `KNOWN_REDS`, test bodies unedited.
- Affected: `tests/unit/strategic`, `tests/unit/systems`, `tests/unit/ai`, `tests/mechanic_scenarios`, `tests/architecture`, plus every test that names `evaluate_strategic_intent`; mypy and code health.

## Docs

Bible chapter 04 (goal ending), one divergence row, hash change disclosed in the PR body. Parity ledger per milestone unless you want it here.

## Durable state

None.

## Revert

Revert the PR; the 7 xfails return.

## Open for rpg-planner

1. The 3 queue cases.
2. Endings outside the goal pass: in or out.
3. Whether `goal_end.py` counts as a shared mechanism needing a design-fit review before code.
