---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
artifact_type: plan
tags: []
---

# Plan: standing three-view review of any saved replay

Authority: owner answers #1045 7471392508 and 7471418804; plan OK'd by lead-planner-u24 (7471427457); rpg-planner's A1 acceptance of this plan with amendments.

## Files (all new; nothing under src)
- `tools/rpg_measure/replay_reader.py`: the reusable reader (A2 builds on it): `iter_updates`, `collect_lives` (one pass for any id set), `body_activity`, `busiest`, `load_state`, `load_decision_trace`.
- `tools/rpg_measure/three_view_render.py`: pure renderers: travel map, action timelines, decision ledger, goal-switch diagram.
- `tools/rpg_measure/run_survey.py`: the run survey.
- `tools/rpg_measure/three_view_review.py`: CLI `python -m tools.rpg_measure.three_view_review --replay <dir> --out <dir> (--bodies ... | --auto N) [--state gz] [--decision-trace jsonl]`.
- `tests/tools/test_three_view_review.py` and the fixture `tests/tools/fixtures/replay_chunk_flw_s42/` (cut from a real chunk).
- README section in `tools/rpg_measure/README.md`.

## Design
- Read-only, standard library only, no `src` import (an AST test enforces it), so a run needs no S9 for importing the engine.
- One chunk in memory at a time. `--auto N` takes the N busiest bodies, ties broken by lower id.
- Output is deterministic: sorted before rendering, no timestamps, no absolute paths.
- What the replay lacks (regions, buildings, kinds, end-state needs) comes from the optional `--state`; without it the page lists what it dropped. A kind no source knows is shown as unknown, never guessed. Rejected alternatives appear only with a decision trace.

## Acceptance
Render bodies 12, 20 and 30 of the FLW s42 equality base replay and diff against the lead's prototype pages, listing each difference with its cause; render 19 and 48 for the A5 reads without a diff.

## Closed (written at close, 2026-12-07)
The ticket is done; see its Completion Summary. This file stays as written during the work.
