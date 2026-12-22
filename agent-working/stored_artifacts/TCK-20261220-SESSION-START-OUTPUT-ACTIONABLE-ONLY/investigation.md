---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation

_Written at close (2026-12-21), after the planner's NEEDS CHANGES review; it records what was built and found, not a pre-implementation draft._

- Before: `_handover_text` pasted the note up to 8000 chars; seats reread the file anyway.
- First build cut no-NOW notes to 30 lines. Planner review 12-21: planner notes have neither heading, so their rules block was lost (retire step 5 fails). Fix: only notes with a NOW heading are excerpted.
- Savings now come only from notes with a `## NOW` heading. Measured on the live handover dir (output chars vs note chars): agent-working-implementer-u24 6019 -> 3465; rpg-implementer-2 notes 3649 -> 1677. Notes without NOW (planners, designers, most roles) print whole: output = note + ~45 chars of header, unchanged from before.
- Open point: planners reach the saving only by adding `## NOW` and `## Seat rules` headings to their notes.
