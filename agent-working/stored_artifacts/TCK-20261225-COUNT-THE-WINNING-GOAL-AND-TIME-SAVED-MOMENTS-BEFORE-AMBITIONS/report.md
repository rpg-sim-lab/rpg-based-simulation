---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS
artifact_type: report
tags: []
date: 2026-12-25
phase: open
---

# Slice 3 baseline: what wins, how often bodies think, saved moments

Base `316a69d823a7027fa1674d1e14fb9d87f4161376` (main before scored brain PR 2), tools `594074032a666ea7a9c0d824e36573def0723454`, host job q664, seed 42, 7,200 ticks, `sandbox_world` and `crowded_frontier`.

**Date of the table:** measured at main `316a69d82`, before the blocker and errand changes (#1424, #1430). Read the `resolve_blocker` share and the blocker table as of that commit. Tables: `goal_baseline_tables.md`. Life stories: `life_stories.md`.

## Checks
- The recording changes nothing: each world's final state hash is equal with and without it (`sandbox_world` 91dc5c33…, `crowded_frontier` 2d6aa38d…). No trace row dropped.
- A saved moment loads and ticks on the base and on PR 2 (`bd4e654340f88cb0cdaa14b1f1f032c5fd0489bc`). One moment tried (tick 6). Loading a mid-run state into a new kernel prints a `LAW-SPAWN-OCCUPANCY` line on both trees: the construction check, not the tick.

## What wins (% of passes with a winner)
| goal | sandbox (7,518) | crowded (9,266) |
|---|---|---|
| hunger | 39.2 | 34.0 |
| resolve_blocker | 20.6 | 17.2 |
| fatigue | 17.7 | 21.9 |
| region_stabilization | 5.7 | 9.9 |
| town_return | 6.7 | 3.9 |
| combat_engage | 1.3 | 5.5 |
| harvesting, guild, recover, reach_location | 8.5 | 6.8 |
| adventure route | 0.2 | 0.5 |

Retreat wins 0.3% in the crowded world and never in the other.

## Weak best candidates
Per kind, the share of passes and of bodies under 25 and under 50 is in the tables. No pass in either world had no candidate at all.

## How often bodies think
A body runs a goal pass about 5 to 6 times in 100 living ticks (table per kind in the tables file). This is a count, not a cost.

## Scores a plan's bid must beat
`goal_baseline_tables.md`: per kind, the "winning score" column (median and 90th percentile per goal) and the "Gap best to second" line under it (over all of that kind's passes, not split by the winning goal).

## Not answerable from the kept rows
- What resolve_blocker is blocked on: the trace does not record the blocker, and the blocker record (kind, subject) has no field for the goal it blocks.
- What bodies would choose instead of region_stabilization (the second-best candidate on those passes): the trace rows had it, but the job removed them with its archived tree.

## The law line on loading a moment
The line names body 19 and resource node 10012 on one tile: a body and a node, not two bodies. The loader moves nothing, so the saved state holds it; neither 7,200-tick run printed a law line, so the body was not placed there at spawn. The kernel's start-of-run placement scan treats any two objects on one tile as a collision, and it also runs on a restored mid-run state. One line was printed; whether other tiles collide in the moment is not known from the log.

## What makes and ends a blocker (read from source at main, not run or measured)
| blocker (kind / subject) | made when | ended by |
|---|---|---|
| social / suitable_partner | help is badly needed and no partner is taken; a new id each tick | nothing found; only suppression after a timeout |
| access / congestion | 5 waits or 3 oscillations | quiet spell of 200 ticks |
| access / building id | 4 gold refusals for one service in 20 ticks | quiet spell |
| inventory or material / capacity, out of stock, harvest | a harvest or trade is refused | a free slot; holding enough |
| material / item or gold | a craft target short of means (no live writer of the target found) | holding enough |
| social / antagonist | campaign nemesis (campaign runs only) | nothing found |

A resolve_blocker project 50 ticks old is abandoned and its blocker suppressed for 100 to 800 ticks. The scorer bids 80 for the first open blocker; social, congestion, service and inventory ones all send the body to the town centre.

**Guess, not measured:** a merchant mostly meets the partner blocker: a new id each tick escapes the suppression, and nothing removes the old ones. The next shares run records kind and subject.

## Limits
One seed, two worlds, main before scored brain PR 2, #1365, #1352, #1424 and #1430. A fresh table is taken just before slice 5, with these tools.

No world places a hunter, so there is no hunter's life story.

The start-of-run placement scan flags a body standing on a resource node's tile when a mid-run state is loaded; the tick itself does not.

## Saved moments
60 moments (30 per world, same tick numbers in both), 120 MB, `/mnt/data2/rpg-measure/goal-sweep/out_goalbase_1/<world>/moments/`. Kept until the pull request for this report is merged, then deleted with the run data.

## Sixty game days (host job q668)
4,800 ticks of `sandbox_world` took 246 s at the base, so 144,000 ticks take about 7,370 s (2 h 3 min); 7,380 s at the last half's rate. 24 bodies at start and end. This assumes the population and the cost per tick stay as in the first two days.

## Not done
- The whole-tick timing against scored brain PR 2 was dropped (planner's ruling): PR 2 stayed long on main, and the cost of fight ticks has its own ticket.
- The trace files were removed with the archived trees; a new table needs a new run.
