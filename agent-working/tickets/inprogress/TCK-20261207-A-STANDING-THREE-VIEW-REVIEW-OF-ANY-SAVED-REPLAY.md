---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
phase: inprogress
date: 2026-12-07
tags: []
---

# TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY

## Title
A standing three-view review (travel map, action timeline, decision ledger and goal-switch diagram) runs on any saved replay

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Cognition part A1, on lane B. The owner judged entity lives from three views built by lead-planner-u24 for frontier_living_world s42, 5000 t: a travel map, an action timeline and a cognition ledger. This ticket turns those prototype scripts into a standing tool that runs on any saved replay.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. Port the prototypes in /mnt/data2/rpg-measure/lead-u24/entity_lives/ (life.py, tl.py, ledger.py, draw.py, cog.py, survey.py, stats.py, attrs.py, digest.py, peek.py) into tools/rpg_measure/. Make the replay path an argument. life.py:3 hard-codes the equality run's base arm.
2. Output per body: the travel map, the action timeline, the decision ledger (goal, project, objective, task over time), and a goal-switch diagram. Output per run: the survey. Self-contained HTML is fine.
3. Read the replay files only. Import nothing from src at run time if the replay chunks carry enough. If something from src is needed, say so in the plan: every such run then needs an S9.
4. Unit tests on a small committed replay fixture, cut from a REAL replay chunk and not hand-written.
5. Use the decision_trace.jsonl from src/observability/cognition/decision_trace_writer.py when a run has one (see the A4 ticket). Degrade cleanly when a run doesn't.

## Out of Scope
- Any change to simulation behaviour or to src.
- The metrics (A2) beyond what the views need.
- Deleting the equality replays. List 28 item 6 stays held until this tool has copied what it needs.

## Acceptance Criteria
- `python -m tools.rpg_measure.<name> --replay <dir> --out <dir>` renders the three views plus the goal-switch diagram for chosen bodies, and the run survey.
- The views for FLW s42 bodies 12, 19 and 48 match the lead's prototype output (flw_s42_three_lives.html, ledger_merchant_12.html) on the same replay, with differences listed.
- Tests pass, including a tool test on the real-chunk fixture.
- The doc page is under docs/observability/ or tools/rpg_measure/README.

## Related Tickets
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING
- TCK-20260627-P1H-GOAL-RUNNERUP (the decision trace with runners-up)

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.3 (cognition, between milestones 1 and 2)
- docs/observability/

## Related Stored Artifacts
- /mnt/data2/rpg-measure/lead-u24/entity_lives/ (prototype scripts and HTML)
- /mnt/data2/rpg-measure/known-places/equality/out/runs/kp_frontier_living_world_42_5000t_known_places_plain_base (the replay the prototype reads; held from delete list 28)

## Related Code Areas
- tools/rpg_measure/
- src/observability/cognition/decision_trace_writer.py (read only)

## Assumptions / Open Questions
- The replay chunk format is enough for all three views without src. To check first.
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
None. A read-only tool; its outputs are files under /mnt/data2/rpg-measure.

## Problem
Entity-life reviews are one-off scripts tied to one replay path, so every review is hand-built.

## Approach
Port, parameterise and test the prototype. Keep it read-only.

## Revert Path
Revert the commit; the tool is standalone.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
