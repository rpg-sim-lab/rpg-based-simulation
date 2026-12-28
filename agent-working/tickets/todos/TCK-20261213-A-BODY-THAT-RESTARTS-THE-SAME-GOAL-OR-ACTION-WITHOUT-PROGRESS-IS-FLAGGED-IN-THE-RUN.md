---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261213-A-BODY-THAT-RESTARTS-THE-SAME-GOAL-OR-ACTION-WITHOUT-PROGRESS-IS-FLAGGED-IN-THE-RUN
phase: open
date: 2026-12-13
tags: [observability, simulation-quality]
---

# TCK-20261213-A-BODY-THAT-RESTARTS-THE-SAME-GOAL-OR-ACTION-WITHOUT-PROGRESS-IS-FLAGGED-IN-THE-RUN

## Title
A body that restarts the same goal, project or action many times without progress is flagged in the run, with its entity id and tick

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 8; src 60-150; layers 1

## Request Summary
Owner go 2026-12-13 22:30, logged on #1093, relayed by the lead (item 2 of 3: in-run loop detector).
Both of today's day/night defects were loops, and neither was seen until a long staged run:
- A nap restarted at hunger 95+.
- A fatigue project never completed. Rest ended when sleep debt fell below 5, but the project only completed on the 10-tick strategic pass. The body rested 3-4 ticks, woke, and rested again, with a period of exactly 10, 226 times for one orc (crowded_frontier seed 45). The fix is commit 4ff3da426 on branch day-night-hit-wake (TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE, divergence 2.267).
A generic check should flag this shape on the first run, or in the daily RPG gate.

## Scope
1. A read-only restart watch in `src/observability/` (new module, for example `restart_watch.py`). It follows the starvation watch pattern (`src/observability/starvation_watch.py`, gate row V9): settings read once at run start, counters kept beside the run ledger, a flag list written in the run ledger.
2. What it counts: per body, the starts of the same key. A key is a goal kind, a project kind, or an action kind. A start is a new project record, or a new action dispatch after the previous one of the same kind ended.
3. Progress: a start counts toward a flag only while no start of that key, since the window began, ended COMPLETED (`ProjectStatus`/`ProjectEnd` in `src/core/strategic.py`), or when the body's matching need did not improve between starts. Settle the exact rule in the plan; it must be the same rule for every key.
4. A flag fires when one body has at least `min_restarts` starts of one key inside `window_ticks` without progress. The flag records entity id, kind, key, first and last tick, start count, and the median gap between starts (the period).
5. Thresholds live in a new `config/simulation_quality/restart_watch.yaml`. A missing or invalid file means no-data, never zero flags (same rule as V9).
6. A daily RPG gate row (next free id, V10) in `src/observability/rpg_gate_metrics.py` that reports the flags per world and seed. Report-only at first; whether it goes red is an owner ask via the lead.
7. Docs: `docs/observability/hard_law_monitor.md` (or a sibling page in `docs/observability/` that rpg owns) gets the check, its settings file and its limits. Parity ledger entry in `docs/parity_ledger/infrastructure.yaml`.

## Out of Scope
- Running stages on GitHub.
- Replay or hash regression.
- Fixing any loop the watch finds. Each finding becomes its own ticket.
- Per-kind or per-goal special cases, or a list of "allowed" loops.
- Grading the flag in a SimQ pillar. That is a later owner ask.

## Acceptance Criteria
- A unit test reproduces today's fatigue-loop shape: one body starts REST (or the fatigue project) every 10 ticks, about 3-4 ticks each, 40+ times, never completing. The watch flags it with the right entity id, key, first tick and period 10.
- A unit test with one normal long sleep (one start, hundreds of ticks, then complete) is not flagged.
- A unit test with a normal daily sleep (one start per day for many days) is not flagged.
- A unit test with the nap shape (a sleep restarted again and again at hunger 95+, never finishing) is flagged.
- The same flag fires for a non-sleep key (for example a forage or move-to-town project restarted without completing). This proves the check is generic.
- The thresholds are read from `config/simulation_quality/restart_watch.yaml`. A test changes the file values and sees the flag move. No threshold number is in the module code.
- A missing settings file gives a no-data gate row, not a pass.
- Determinism: two runs of the same input give byte-identical flag lists, ordered by entity id then tick.
- Read-only: a test checks that the state hash before and after the watch is the same, and that the watch writes no StateUpdate.
- A mechanic scenario through the real kernel, at the 4ff3da426 parent, flags the orc loop; at 4ff3da426 it does not. If that pair cannot be built cheaply, the ticket says why and uses the unit test only.
- The gate row text names the check and its settings file, like V9.
- The PR names its SimQ coverage: the new gate row, and that no pillar grades the flag yet.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (the fatigue-loop fix, 4ff3da426)
- TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN (a loop of the same family)
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (inprogress; V9 starvation watch, the pattern this copies)
- TCK-20261115-A-WATCHING-CHARACTER-RE-CHOOSES-WATCH-HOSTILE-BESIDE-A-QUIET-ENEMY-FOR-80-TICKS (a re-choose loop the watch should have caught)
- TCK-20261120-A-HELD-ACTION-THAT-PRODUCES-NO-UPDATE-IS-RE-DISPATCHED-EVERY-TICK (a possible re-dispatch loop, never seen in a run)
- TCK-20261021-FLIGHT-OSCILLATION-COUNTS-NO-DECISION-TICKS-AND-A-CORNERED-SUBJECT-HOLDS (an older, flight-only oscillation measure; not generic)
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK (a re-create loop on blockers)
- TCK-20261021-HARD-LAW-MONITOR-LIGHT-MODE-OVERHEAD-VS-CONTRACT (cost of checks in the monitor)
- TCK-20260701-SIMQ-LOOP-WINDOW-TUNE (done; SimQ tag-frequency loop window, not per body)
- No duplicate found: no open ticket builds a generic per-body restart detector.

## Related Docs
- docs/observability/hard_law_monitor.md
- docs/engine/kernel.md ("Hard Law Compliance Guard")
- docs/simulation_quality/quality_scoring_contract.md §4.7 (SimQ loop and stagnation detection: per pillar tag frequency, not per body)
- docs/mechanics/04_strategic_cognition.md (projects and their completion)
- docs/guidelines/intentional_divergences.md 2.267

## Related Stored Artifacts
None.

## Related Code Areas
- src/observability/hard_law_monitor.py (per-tick, stateless, dirty-set checks; raises in strict modes)
- src/observability/starvation_watch.py, src/observability/run_ledger.py, src/observability/event_recorder.py (the V9 pattern)
- src/observability/rpg_gate_metrics.py (gate rows V1-V9)
- src/core/strategic.py (ProjectStatus, ProjectEnd, ProjectState)
- src/engine/pipeline_phases/actions.py (where 4ff3da426 landed)
- config/simulation_quality/starvation_watch.yaml (settings file shape)

## Assumptions / Open Questions
- HardLawMonitor or a run-ledger watch? HardLawMonitor is stateless per tick and raises in debug and certification modes. A loop needs a window and is not a broken law. The lean is a run-ledger watch beside V9, with HardLawMonitor untouched. Designer to confirm.
- The starting values of `min_restarts` and `window_ticks` are a value choice. A config value change goes to the owner via the lead (comment in `registries/session_roles.yaml`). Propose values from today's case (period 10, 226 starts) and a normal sleep day.
- Which key level catches most: project kind, goal kind or action kind. The plan may count all three and flag on any.
- Whether the watch reads events (offline-safe) or the post-apply state. Prefer events if they carry project start and end; else read post-apply state only.

## Durable state, lifecycle and clocks
No durable simulation state. The watch counters are run-scoped observability state, reset at run start, kept beside the run ledger, and outside the state digest. Clock: simulation tick only; no wall clock.

## Problem
Restart loops are found only by long staged runs, days later. Nothing in the run says "this body restarted the same thing 226 times".

## Approach
Copy the V9 watch pattern: settings in config, counters beside the run ledger, a flag list with entity id and ticks, a report-only gate row. One generic rule for every key.

## Revert Path
Revert the commit. The watch, its settings file and the gate row go; no simulation behaviour changes.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Not built: no `restart_watch` in src, tools or tests. Report only, but it would show the collapse loop and the "stuck" cases.

## Test Summary

## Files Changed

## Completion Summary
