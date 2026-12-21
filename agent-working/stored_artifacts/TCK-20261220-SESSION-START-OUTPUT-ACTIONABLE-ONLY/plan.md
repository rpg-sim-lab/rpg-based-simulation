---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# Plan

_Written at close (2026-12-21), after the planner's NEEDS CHANGES review; it records what was built and found, not a pre-implementation draft._

1. `_handover_text` (tools/sessions/session_start_hook.py): when the note has a `## NOW` heading, print its path, length, the NOW section (cut at NOW_CAP_CHARS=2500) and the whole `## Seat rules` section; Lessons and History become a path pointer.
2. A note with no `## NOW` heading prints whole, exactly as before (HANDOVER_CAP_CHARS cut and the over-cap message), via `_whole_note`. The planner notes have no NOW and no Seat rules heading; a first-30-lines cut lost their rules block.
3. Identity, reset-boundary, stale-note, reread, lease, freshness, symlink and issue lines stay untouched.
4. Tests: NOW excerpt, long NOW cut and named, Seat rules survive a cut NOW, no-NOW note prints whole, no-NOW over-cap cut and flagged, no-note line unchanged.
