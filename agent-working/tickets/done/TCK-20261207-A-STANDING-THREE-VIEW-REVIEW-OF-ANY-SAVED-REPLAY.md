---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY

## Title
A standing three-view review (travel map, action timeline, decision ledger and goal-switch diagram) runs on any saved replay

## Status
DONE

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
- Four standard-library modules in tools/rpg_measure (replay_reader, run_survey, three_view_render, three_view_review); nothing is imported from src (an AST test enforces it). Optional --state adds regions, buildings and kinds; unknown kinds show as unknown, never guessed.
- Fixture size: tests/tools/fixtures/replay_chunk_flw_s42/chunk_0000.json is 667,219 bytes, not the "under 300 KB" of S9 #1045 7471622720 item 1. The cut ran once and the one allowed re-run is unused. The records are byte copies of real ones, so they cannot be shrunk by hand. Deviation reported at #1045 7474579777; rpg-planner ruled keep (7472975353); the lead accepted it (7474594855, corrected by 7474597145).
- The cut script is on evidence/three-view-kit at 5ae92a1a7 (not in this PR).

## Test Summary
- tests/tools/test_three_view_review.py: 16 passed. Scope chain on head cdfc82a90: tests/architecture 262 passed; tests/tools 6769 passed, 29 skipped, 1 xfailed, 0 failed; mypy 0 new errors; code-health OK (report-only duplicates in files this branch does not touch).
- Acceptance: the render of the FLW s42 replay matches the lead's prototypes (byte-identical polylines, equal ledger rows; every difference has a stated cause).

## Files Changed
- tools/rpg_measure/{replay_reader,run_survey,three_view_render,three_view_review}.py, tools/rpg_measure/README.md
- tests/tools/test_three_view_review.py and tests/tools/fixtures/replay_chunk_flw_s42/
- this ticket and its stored artifacts

## Completion Summary
Done 2026-12-07. A read-only tool renders the travel map, action timelines, decision ledger, goal-switch diagram and run survey for any saved replay. Standard library only; deterministic output.
