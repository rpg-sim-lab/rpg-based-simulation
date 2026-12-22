---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261218-PR-BATCHING-REPORT-CHECK
artifact_type: test_plan
tags: [ai, delivery, governance]
---

# Test plan

Every test goes in `tests/tools/test_post_close_check.py` and uses a fake `Api` callable with canned pulls, files and body responses, as the existing OD-12 tests do. There are no network calls.

| id | case | expected |
|---|---|---|
| T1 | no-code PR; one other no-code PR on the same track merged 3 h ago | `flag`, detail names the other PR and the track |
| T2 | no-code PR; the other merges are older than 24 h, on another track, or game code | `pass` |
| T3 | this PR changes `src/x.py` (and each other item-6 prefix, parametrised) | `NA (game code)`, no API call made |
| T4 | pulls API returns 500 / files API returns 403 / api is None | `unknown (...)`, never `pass` |
| T5 | this PR body has `Standalone: unblocks rpg-implementer` | `pass (standalone: unblocks rpg-implementer)` |
| T6 | the other PR's body has `Standalone: x` | not counted, so `pass` |
| T7 | track: `aw-foo` gives agent-working by prefix; `rpg-planner-x` gives rpg; `testing-y` gives testing; `foo-bar` with only owned `src/` files gives rpg by route; `foo-bar` with only ticket files gives `unknown (track)` | as listed |
| T8 | `batching_line` raises inside `build` (monkeypatched) | the report has `unknown (read failed: ...)` for the line, the other lines are unchanged, and `main` returns 0 |
| T9 | over the `OD12_MAX_PRS` cap of merged PRs in the window | `unknown (...)` |

Scoped run: `pytest tests/tools/test_post_close_check.py tests/tools/test_session_route.py -m "not slow" -q` (light; the host slot is with RPG).
AC2 proof: `replay.md` in this staging dir. AC3 proof: T8.
