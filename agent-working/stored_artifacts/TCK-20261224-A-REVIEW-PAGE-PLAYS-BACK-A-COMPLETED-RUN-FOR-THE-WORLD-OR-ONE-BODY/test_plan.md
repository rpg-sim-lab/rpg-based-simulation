---
status: active
layer: frontend
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY
phase: open
date: 2026-12-25
tags: []
---

# Test plan

| Criterion | Test |
|---|---|
| 1 same drawing functions | `useCanvas.calls.test.tsx` (every canvas call recorded before the move, unchanged after), `pilotScene.test.ts`, `ReviewApp.test.tsx` "draws through the same functions as the live map" |
| 2 same state by play, slider, step back | `ReviewApp.test.tsx`, checked against a fold of the raw rows |
| 3 a hole | `ReviewApp.test.tsx` "draws no body inside a gap", `reviewRecord.test.ts` |
| 4 one body, no fog, follow, death | `ReviewApp.test.tsx` "counts the world, then follows one body" |
| 5 labels and refusal | `ReviewApp.test.tsx`, `reviewRecord.test.ts` |
| 6 stills | `review.stills.ts`, run by hand (local only) |
| 7 real run numbers | the PR body, from one 5,000-tick run |
| reader and page agree | `tests/fixtures/review_record/timelines_expected.json`, checked by `test_review_record_reader.py` and `reviewRecord.test.ts` |
