---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE
artifact_type: investigation
tags: [process-improvement]
---

# Investigation

Read on branch `agent-working-seat-notes` (stacked on `agent-working-seat-context-check`) and this host's handover directory, 2026-12-13.

## Findings

1. **A compacted seat already gets its note.** `.claude/settings.json` wires `SessionStart` (matcher `*`) to
   `tools/sessions/session_start_hook.py`, whose `SOURCES` include `compact`; `bind()` appends `_handover_text()` for
   every source (cut at `HANDOVER_CAP_CHARS` = 8000). This holds only for a session that resolves to a role. What the
   hook does not do on compact is say "reread", name a rules page or report staleness. The ticket's reason for part D
   ("never opens its note") is therefore too strong; the reread line and the report are still new.
2. **Two SessionStart hooks run at the same time.** After `/clear` the session id is new, and `session_start_hook.py`
   writes its binding during that event. A check in `seat_hook.py` that looks the seat up by session id can run before
   the binding exists. It would have to resolve the seat a second time itself.
3. The settings block with `SessionStart` for `seat_hook.py` has not gone to the owner yet (the planner holds it until
   the context check is tested), so the choice in finding 2 costs nothing now.
4. `agent-working/lead/**` is the lead's (`route.py`). `docs/guidelines/session_roles/**` is agent-working's.
5. The present note format is `docs/guides/agent_session_reset_boundaries.md` "Handover note format"; nothing else
   refers to the section by name. `tools/handover_transit.py` reads a `Branch:` line from a note.
6. The cards have no token margin after the SEAT-CARDS change (503 of 503), so a pointer line on the cards needs
   another budget raise.
7. `rpg-designer.md` has already been rewritten (interim). It has a "Reconciled against" line with a #1093 id and a
   main sha, but no rules_in_force version. The old text is in `handover/archive/`.
8. TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY item 5 is "a handover header and a write-time cap". This ticket
   does the header; the write-time cap stays there.
