---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
artifact_type: plan
phase: open
date: 2026-12-22
tags: [process-improvement]
---

# Plan: CONTEXT-PILOT

Code starts after #1219 merges. Base for `context_size.py`: `eddae97a9`. No `src/` change. Nothing in a settings file or `launch.py` is applied before the owner's yes.

## 1. Constants (one place: `context_size.py`)

```python
NOTE_WARNING_AT = 225_000
COMPACTION_PILOT_ROLES = ("testing-planner", "testing-implementer")
PILOT_AUTOCOMPACT_WINDOW = 283_000  # compacts near 250k (investigation Q1, inferred)
```

The seat is resolved with `guard.find_session_instance`; its role (instance suffix stripped) is matched, so `testing-implementer-2` is in the pilot.

## 2. Note warning at 225k

`context_size.note_warning(payload)`, added to `seat_hook._checks` for `UserPromptSubmit` and `PostToolUse`. Text: `context N >= 225k: bring the handover note up to date now (Reconciled line, open items); compaction or reset follows at 250k`. Marker `<state>/note_due/<session>`, re-armed below 225k. Silent at 250k and above, where the existing line fires. Once per crossing, not once per session: after a compaction the session id stays, and a strict once-per-session line would never fire again (AC1 wording; planner to confirm).

The existing 250k line ("reset at your next non-critical stop") is unchanged, also on pilot seats.

## 3. PreCompact check

`seat_notes.precompact_state(note_path, page, root, last_activity)` returns `(current|stale|missing, reasons)`:
- missing: no note file.
- stale: any `note_flags` result; no `## NOW` heading with at least one item; or note mtime older than `last_activity`, the later of the HEAD commit time in the payload `cwd` and the last `SendMessage` sent or cross-session message received in the transcript tail (2 MB, the hook has 5 s).

`seat_hook`: `PreCompact` prints plain text and exits 0, always. Text (under 2,000 chars): keep the handover note path, open items, branch heads, PR, ticket and job ids in the summary; when stale or missing, "the note was stale at compaction (reasons): update it before any other step". Pilot seats only. Each run appends one row (`ts, session_id, seat, trigger, state, reasons`) through `resolve_write_target("precompact", ...)`; a failed write is ignored. No exit 2.

## 4. Start after compaction

No code now. Verify on the first live pilot compaction that the reread lines appear; record it in the report. An open-items restate line waits for RESET-LOSS scope 1.

## 5. Guide

`agent_session_reset_boundaries.md`, "Over 250k context": one 250k threshold for every seat; an implementer resets at a ticket boundary when the next full cycle will not fit under 250k (#1093 7804351652). Add the 225k line and, for pilot seats, that compaction replaces the `/clear`.

## 6. Owner ask (via the lead), one ask, exact diffs

`tools/sessions/launch.py`, in `build_command` (plus the import of the two constants and a launch test):

```diff
     cmd += ["--name", target.instance, "--agent", agent_name(target.role), "--agents", agent_definition(target.role, root)]
+    if target.role.role in COMPACTION_PILOT_ROLES:
+        cmd += ["--autocompact", str(PILOT_AUTOCOMPACT_WINDOW)]
     return cmd, {"SESSION_ROLE": target.instance}
```

A flag, not the env var: `--dry-run` shows it, child processes do not inherit it, and `/autocompact` can still change it in the seat. It takes effect at the seat's next launch or resume through `launch.py` only.

`.claude/settings.json`, a new key in `hooks`:

```diff
+    "PreCompact": [
+      {
+        "matcher": "auto",
+        "hooks": [
+          {
+            "type": "command",
+            "timeout": 5,
+            "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"
+          }
+        ]
+      }
+    ],
```

Order: code PR (sections 1 to 3 and 5, inert without the two diffs except the 225k line), then the owner ask, then the diffs.

## 7. Pilot report

Window: 5 working days or 10 compactions on the pilot seats, whichever comes first. Sources: transcripts (`compact_boundary`, request usage), run records, the `precompact` rows.
1. Per testing-implementer compaction: mid-ticket or boundary (investigation Q3).
2. Requests and ITE from the 250k crossing to reset or compaction, against 11 requests / 0.32M ITE; also from 225k. ITE computed as the lead's study does (#634 7801916927); get the formula from the lead, do not reinvent it.
3. PreCompact rows by state and reason; blocked is 0 by design.
4. Lost open items: after each compaction the seat restates its open items and its planner diffs them.
Also: `preTokens` of each pilot compaction against 250k (checks the 283k window).

## Scope guards

No change for non-pilot seats beyond nothing at all: every new behaviour is gated on the role. No second note checker. No blocking.

## Acceptance criteria map

AC1 section 2; AC2 section 3; AC3 section 6; AC4 section 4 and 7; AC5 section 5; AC6 section 7; AC7 CI.

## Open for the planner

1. `testing-implementer-2` in the pilot? Plan says yes (same role).
2. AC1 "once per session" read as once per crossing?
3. Ticket says ~250k autoCompactWindow; the plan sets 283k so that compaction happens near 250k. Agree?
4. Auto-compaction already happens on seats today (cause not established). The study's baseline and the pilot's saving may both be affected: tell the lead with the owner ask.
