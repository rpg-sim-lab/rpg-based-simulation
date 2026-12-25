---
status: historical
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY
phase: done
date: 2026-12-24
tags: [live-map, rendering, reporting]
---

# TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY

## Title
A review page plays back a completed run, for the whole world or for one body

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 12; src 0; layers 1

## Request Summary
Owner decision, #1093 8028699356: a timelapse of a simulation in two views (the whole simulation, one entity), for manual review by the owner and, in a very simple form, by an agent. Little polish. It is the one exception to the frontend slowdown (#1093 8028516695).

This is part 2: completed runs only. Suggested seat: rpg-implementer-ubuntu-2, planned with rpg-planner-ubuntu.

## Scope
1. **One drawing component.** Move the drawing code out of `frontend/src/hooks/useCanvas.ts` into plain functions (terrain, objects, bodies, focus, marks) in one module that takes a plain scene record. The live map calls it and looks the same as before. No new library.
2. **A dev-only page**, `frontend/review.html`, served by plain Vite with no backend, like `rehearsal-map.html`. A `make` target opens it. The person picks or drops a `review_record.jsonl`.
3. **Playback**: play, pause, speed, a tick slider, step one tick, and jump to the next or previous mark.
4. **World view**: every living body, colour by kind, ring by state (fighting or goal), a short-lived sign for a birth, a death and a fight, and counts of living and dead.
5. **One-body view**: pick a body by click or id. The map follows it, with its trail and target line and **no fog**. A side text shows goal, action, mode, lodging, gold and hp at that tick, and the body's marks.
6. **Gaps are shown as gaps.** Where the file has a missing tick or `seq`, the slider and the page say "ticks A to B missing". Bodies are not drawn between them and the trail is broken there. Never a jump that looks like movement.
7. A file with no footer opens with the label "not closed: the run is still going or stopped badly". A size-cap footer is shown too.
8. **Agent stills**: a local Playwright script takes a file, a list of ticks and an optional body id, and saves one PNG per tick from this same page. Local only, not in CI, like `rehearsal-capture/`.

## Out of Scope
- A run that is still going, and any API route (the live-mode ticket).
- A new renderer, sprites, smooth movement between tiles, a video or GIF file, layout polish.
- The held panels (inspector, chronicle) and the live map's own follow mode.
- Any change under src/.
- Charts and comparing two runs.

## Acceptance Criteria
1. The live map's existing tests pass, and one test shows that the live map and the review page call the same drawing functions.
2. Test on the committed real-run fixture: at a chosen tick, reached by playing, by the slider and by stepping back, the drawn bodies are the same, and equal the file's state at that tick.
3. Test: a file with a hole shows the gap text, draws no body inside the gap, and breaks the trail.
4. Test: the one-body view shows the other bodies too (no fog), follows the body, and stops at its death with the cause.
5. Test: an unclosed file and a size-capped file open with their labels. A wrong schema version is refused with a clear message.
6. The still script writes a PNG for the asked ticks, and says so when an asked tick is missing.
7. The PR body has two stills (world, one body) from a real run of about 100 bodies, the world and seed, the time to open the file, and whether playback kept up at the highest speed.
8. Frontend lint, tests and build pass in CI; one independent review.

## Related Tickets
- TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE (**blocks this**: writes the file and the fixture)
- TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER (the agent's text; side by side)
- TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING (after this)
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD (merged as #1291)
- TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY (on hold; it can reuse the follow and trail code)
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/plans/render_and_art_program_roadmap.md (no renderer is chosen yet)
- docs/engine/contracts/frontend.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/investigation.md

## Related Code Areas
frontend/src/hooks/useCanvas.ts, frontend/src/components/GameCanvas.tsx, frontend/src/lib/placeMarks.ts, frontend/src/constants/colors.ts, frontend/rehearsal-map.html, frontend/rehearsal-capture/map.capture.ts

## Assumptions / Open Questions
- A 5,000-tick run of 100 bodies is about 7 MB (estimate), so the page can hold the whole file in memory.
- `KIND_COLORS` has no `human`; give any kind not in the list a steady colour from its name, not one grey for all.
- The PixiJS comparison comes later. The scene record is the place to swap the renderer, and the same file can feed both.

## Durable state, lifecycle and clocks
None. The page reads a file and keeps nothing.

## Problem
Nobody can watch a finished run. The live map shows only the present moment, and its drawing code is locked inside the live page.

## Approach
Take the drawing out into plain functions, then add one small page that plays the file through them.

## Revert Path
Revert the PR. The page is dev-only; the live map goes back to its own copy.

## Implementation Notes
- Shared drawing is `frontend/src/lib/scene/` (`draw.ts` for terrain, objects, bodies; `overlay.ts` for trail, target line and signs); the live map calls `draw.ts`.
- The page and the text reader are held to one fixture of expected timelines. One independent review: 8 findings, fixed except the memory use on a file near the size cap, which is written as a limit in `docs/observability/review_record.md`.

## Test Summary
- Result: final head: frontend 401 tests, build, lint, mypy gate, code health, import contracts pass; 16,269 pytest passed in five groups, 3 local failures, 2 of which pass alone. 5,000-tick run of 74 bodies: 10 min 57 s, record 3.7 MB, page opens it in 0.3-0.4 s, playback keeps up at 100 ticks/s.
- Known gap: tests/tools/test_delivery_cost_measurement.py::test_bash_command_mix_own_tests_unaffected fails locally: its nested pytest run hits its time limit, alone too, as it did on the #1357 branch without these files.
- Known gap: both readers load the whole file; a record near the 200 MB cap is too big (a 209 MB synthetic one took 13 s and 2.3 GB of heap to parse under node). Limit written in docs/observability/review_record.md.

## Files Changed
- frontend/src/lib/scene/, frontend/src/lib/reviewRecord/, frontend/src/review/, frontend/review.html, frontend/src/hooks/useCanvas.ts
- frontend/playwright.review.config.ts, frontend/review-capture/review.stills.ts, Makefile (review-page)
- frontend/src/test/, frontend/src/visualAssets/__tests__/pilotScene.test.ts, docs/observability/review_record.md

## Completion Summary
A dev-only page (make review-page) plays back a finished run's review record, for the whole world or for one body, with gaps shown as gaps; the live map now draws through the same shared functions and looks the same.
