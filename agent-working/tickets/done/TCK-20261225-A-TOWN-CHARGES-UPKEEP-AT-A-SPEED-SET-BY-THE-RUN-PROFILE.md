---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
phase: done
date: 2026-12-25
tags: [determinism]
---

# TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE

## Title
A town charges upkeep at a speed set by the run profile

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
files 6; src <100; layers 2

## Request Summary
The town phase pays debts, meets building upkeep and resets the count of maintenance shifts on every second pass. How often a pass runs is a technical setting of the run profile, so a building must earn its upkeep in 2 ticks in the live server and in 20 in the daily batch. rpg-planner asked for the ticket on 2026-12-25.

## Scope
1. The upkeep period is a time in world data, independent of the profile. rpg-designer, 2026-12-25: 20 ticks everywhere, one value for debts, the count reset and the top-ups alike, so PROD_SMALL's result stays unchanged.
2. The suppression penalty in the same phase adds up from pass to pass and is not taken back (see Implementation Notes). No world switches it on, so it is latent: rpg-designer rules whether it becomes a plain factor while suppressed, or goes.

## Out of Scope
- The heal on town tiles: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT.
- The other rules whose speed hangs on the profile: TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS.

## Acceptance Criteria
- Real kernel, two profiles, one seed: a building meets or misses its upkeep on the same ticks, and a debt is paid on the same tick.
- Tested with one town under two profiles: same purses, debts, shift counts and closures at the same tick.
- Under PROD_SMALL the state hash is unchanged.
- The Bible gets a known-limit line: a shift lasts 200 ticks and the count resets every 20, so the cap of shifts per period hardly ever binds.

## Related Tickets
- TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
- TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS
- TCK-20261225-A-BUILDINGS-UPKEEP-PERIOD-IS-ONE-DAY (later: the period becomes one day)

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE/

## Related Code Areas
- src/engine/town_resolution.py, src/engine/cadence.py, src/config/profiles.py, src/config/loader.py

## Assumptions / Open Questions
- Scope item 2 (suppression) moved out: rpg-designer ruled it goes, in TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT.

## Durable state, lifecycle and clocks
No new state expected. The clock is the point of the ticket: world time, not a profile's cadence.

## Problem
On main 1937b1fd5 (read; src/engine/town_resolution.py:79, src/config/profiles.py:112, src/config/loader.py:19): upkeep every 2 ticks for the command line and the live server (cli_default sets no cadence), every 20 for the daily batch, the gates and calibration (PROD_SMALL), every 10 for PROD_DEFAULT and PROD_LARGE, every 4 for PROD_STRESS.

## Approach
Plan first, with a design-fit check if a new world setting is added. Own PR.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Executed by rpg-implementer-ubuntu-3 on 1937b1fd5 (real kernel).

Suppression, staged on for a body that is not of the owner's faction (same runs): attack 12, 10, 8, 7, 6, 5, 4, one step per pass, reached at tick 11 (every tick) or 101 (every 10); speed 10 to 9 once; defence unchanged. It is written to the stored values. Read, not run: a stat recompute (level-up, gear, wound) resets it and it starts again. Nothing in src, tools, data or config switches suppression on; only tests do.

## Test Summary
- Related set on the merged tree, then the parts the later edits touch, including the two-profile integration test.
- Live-signal golden re-recorded: one more step per tick (`phase_runs` +1, `run_town_upkeep`); no pressure signal or mode moved.
- Real kernel, one town staged at tick 1, town_resolution 1/3/10: this branch identical on all 60 ticks (first upkeep lands in the tick after 20); main 19770e06f lands it at 3, 7 and 21.
- PROD_SMALL state hash equal to main 19770e06f: sandbox_world 708a0804e2ca, crowded_frontier d24581ff7813 (200 ticks).
- mypy gate and code health pass.

## Files Changed
- src: engine/town_upkeep.py and engine/upkeep_settings.py (new), engine/town_resolution.py, engine/pipeline.py, engine/phase_graph.py, engine/access_audit/declarations.py, content (schema, repository, matrix), observability/event_extractor.py (comment).
- data/content/world/upkeep_settings.yaml (new); docs: mechanics 03, content usage matrix, authoritative pipeline; tests.

## Completion Summary
Debts, the shift-count reset and the treasury top-ups now run every 20 ticks of game time (world data) in every run profile. The town-tile heal keeps its passes. Left for rpg-planner: binding TownUpkeepSystem and the two new files in the mechanism registry (pins raised meanwhile).
