---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE
artifact_type: test_plan
tags: [process-improvement]
---

# Test plan

Fixtures under `tmp_path` (notes, a rules page, a small git repository for the origin/main reads). No test reads the real
handover directory or calls `gh`.

## Proof Plan

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | fixture pages; one test over the tracked page | ticket AC1 text | good page passes; bad id, date, status, duplicate id and a superseding id with no row each fail; the tracked page passes | pytest tests/tools/test_seat_notes.py |
| 1 | manual | `rules --fetch` once | GitHub comment ids | every id is fetched; output pasted in the ticket | python3 tools/sessions/seat_notes.py rules --fetch |
| 2 | review | the guide | ticket Scope B, C | template and status words present | read the guide |
| 3 | unit + manual | fixture copy of the old note; live run | ticket AC3 text | old copy flagged, template copy not; live run pasted in the ticket | pytest; python3 tools/sessions/seat_notes.py check |
| 4 | unit | fixtures | ticket AC4 text | missing line, old date, sha without the last change, superseded id: each flagged once; a "supersedes" line is not; exit 0 | pytest tests/tools/test_seat_notes.py |
| D | unit | hook payloads | ticket Scope D text | startup, clear, compact: reread line with both paths and the flags; resume: none; no note or broken page: the hook still returns the card | pytest tests/tools/test_session_start_hook*.py |

## Run list

`tests/tools/test_seat_notes.py`, `tests/tools/test_session_*.py`, `tests/tools/test_handover*.py`, tests/docs; ruff on
the changed Python files; mypy_gate; `generate_registry.py --check`. Needs an rpg-planner host slot (AC5).
