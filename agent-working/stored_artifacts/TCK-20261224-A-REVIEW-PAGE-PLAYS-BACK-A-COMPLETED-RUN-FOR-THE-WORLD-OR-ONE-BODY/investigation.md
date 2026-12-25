---
status: active
layer: frontend
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY
phase: open
date: 2026-12-25
tags: []
---

# Investigation

- The live map's drawing sat inside `frontend/src/hooks/useCanvas.ts`, fed by live entity types the record does not carry. So the shared functions take small scene records (`frontend/src/lib/scene/types.ts`) and each caller maps to them.
- `KIND_COLORS` has no `human`, `undead`, `spider` or `small_plant_eater`; the page gives those a steady colour made from the name.
- The record holds no ground items and no place names; the page draws none.
- The committed real-run fixture predates the `level` field, so it prints as UNKNOWN, never a number.
- `frontend/playwright.rehearsal.config.ts` picks up `*.capture.ts`, so the stills file is named `review.stills.ts`.
