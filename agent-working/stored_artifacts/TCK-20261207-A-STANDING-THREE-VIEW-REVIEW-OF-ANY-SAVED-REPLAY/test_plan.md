---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
artifact_type: test_plan
tags: []
---

# Test plan: three-view review

Fixture: `tests/tools/fixtures/replay_chunk_flw_s42/`, one real chunk of the FLW s42 equality base replay trimmed by a cut script to the entries of bodies 12, 20 and 30 and the bodies they hit, plus the matching state slice. Nothing hand-written; every kept sub-object is a byte copy. CUT_FROM.txt records the source.

Tests (tests/tools/test_three_view_review.py), expected values read straight from the fixture JSON, not from the tool:
- chunk order, missing dir, empty dir, bad JSON and non-list chunk each raise one clear error that names the file;
- `iter_updates` streams every REFINED_UPDATE in order;
- survey counts, goal counts and per-body counts equal an independent read;
- `busiest` breaks ties by lower id;
- positions and goal episodes of each body equal an independent read; one pass for many bodies equals a pass for one;
- the tool writes the three views, a ledger per body and the survey; with `--state` the map carries regions;
- two runs give byte-identical files with no absolute path;
- without `--state` the page names what it dropped; a body with no updates is reported; a decision trace adds runners-up and its absence is said;
- an unknown kind is shown as unknown, never guessed;
- `--auto` picks the busiest; a bad replay exits 2;
- an AST walk fails on any `src` import in the four modules.

Scope before S10 (rpg-planner): all of tests/tools, mypy and the code-health gate on the new files, graphify update. Acceptance diff on the full replay (S9 and HOST GO).

## Closed (written at close, 2026-12-07)
The ticket is done; see its Completion Summary. This file stays as written during the work.
