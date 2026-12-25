---
status: active
layer: frontend
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY
phase: open
date: 2026-12-25
tags: []
---

# One plan: the review page and the text reader

Covers this ticket and TCK-20261123 (the itinerary reader). Nothing under `src/` changes, no route. One PR, one commit per ticket, the reader first.

## What both read
The review record as `docs/observability/review_record.md` defines it, including its loss rule: a missing `seq` or tick is a gap, deltas are dropped until the next key, a body absent from a key is gone, a cut last line and a missing footer are legal, `flush_failures` is optional. `schema` other than 1 is refused.

Shared fixtures, used by the Python and the frontend tests alike: the committed real run `tests/fixtures/review_record/frontier_living_world_42.jsonl`, plus four small files made from it beside it: a hole, no footer, a size-cap footer, a wrong schema.

## Commit 1: the reader, `tools/rpg_measure/review_record_reader.py`
Standard library only, imports nothing from `src`. Its own loader (`cause_record_reader` refuses partial files; this one reads and labels them, exit code 2).
- `itinerary`, `route`, `world` as the ticket lists them.
- The record has no arrival at a target and no fight start or end, so the reader derives them:
  - arrives: the position reaches the target, or `lodged_in` becomes set. Never across a gap.
  - fight: consecutive hit marks of one pair; it ends after 3 quiet ticks (a reading rule, a named constant).
- `route` column `action` is the record's `work_kind`; the record has no other action field.
- Places have no names in the record: `work_hall#20003`.
- Repeated moments fold into one line with a count.
- README section; `tests/tools/test_review_record_reader.py`.

## Commit 2: the page
1. **Guard first.** A vitest test records every canvas call of today's live map for one fixed scene (terrain, places, objects, several bodies, one selected). Written and passing on the old code, unchanged by the refactor.
2. **Shared drawing**, `frontend/src/lib/scene/`: a plain scene type and `drawTerrain`, `drawObjects`, `drawBodies`, `drawFocus`, `drawMarks` (`drawPlaces` stays). `useCanvas` maps its live data to the scene and calls them; fog, vision border, ghost marks, combat lines and hover stay in the hook. The review page calls the same functions with no fog and no visible set. A test shows both import and call them.
3. The building colour and letter tables move with `drawObjects`; `pilotScene.test.ts` reads those literals from `useCanvas.ts`, so its file path changes (same expected entries).
4. Kinds with no colour: the live map keeps its present fallback; the review page passes a steady colour made from the kind name.
5. Ring by state: a fight mark at the tick, else the goal's kind, else the movement mode. No new data.
6. `frontend/src/lib/reviewRecord/`: parse, gaps, state at a tick (from the nearest earlier key). The same state by play, slider or step back.
7. `frontend/review.html` with `src/review/`: file pick and drop, play, pause, speed, slider, step, next/previous mark, world view with counts, one-body view (follow, trail, target line, side text, stops at death with the cause), labels for unclosed and size-capped files, "ticks A to B missing" with no bodies drawn and the trail broken. File text is rendered as text only.
8. `make review-page`; stills: `frontend/playwright.review.config.ts` and `review-capture/review.stills.ts` (not named `*.capture.ts`, which the rehearsal config picks up). Local only.

## Tests
Reader: the ticket's criteria 1-4 and 6 on the shared fixtures. Page: criteria 1-6 as vitest (the stills script by one local run), lint and build. CI does not watch `tests/fixtures/` for the frontend job; fixtures change together with a frontend file here.

## Measured for the PR body (criterion 7)
One real recorded run of about 100 bodies (one host run, to be agreed with rpg-planner: world, seed, ticks), two stills, time to open, whether playback keeps up at top speed, and the line count of one busy body's itinerary.

## Revert
Revert the PR: a dev page, a tool, and a drawing refactor guarded by commit 2's first test.
