---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
artifact_type: plan
phase: done
date: 2026-12-22
tags: [process-improvement]
---

# Plan: CONTEXT-PILOT

Code starts after #1219 merges. Base for `context_size.py`: `eddae97a9`. No `src/` change. Nothing in a settings file or `launch.py` is applied before the owner's yes.

## 1. Constants (one place: `context_size.py`)

```python
NOTE_WARNING_AT = 225_000
COMPACTION_PILOT_SEATS = ("testing-planner", "testing-implementer")  # exact instances; -2 is not in (#1093 7804351652)
PILOT_AUTOCOMPACT_WINDOW = 283_000  # proposal; see section 6
PILOT_FALLBACK_AT = 275_000  # no compaction by here: the reset line returns
PILOT_WINDOW_ENV = "SEAT_AUTOCOMPACT_WINDOW"  # set by launch.py with the flag
```

The hook matches the exact instance from `guard.find_session_instance`; `launch.py` matches `target.instance`. `testing-implementer-2` stays out; the report shows it as context, not as a control.

## 2. Warnings at 225k and 250k

No second check: `context_warning()` reads the transcript tail once per hook call and picks the line from that one number. The transcript is not read twice.

| Seat | Tokens | Line |
|---|---|---|
| any non-pilot | >= 250k | today's line, unchanged |
| pilot | 225k to 250k | `context N >= 225k: bring the handover note up to date now (Reconciled line, open items); compaction or reset follows at 250k` |
| pilot, window live | 250k to 275k | `context N >= 250k: carry on with the current ticket or step so compaction can fire; start no new ticket; do not ask for /clear` |
| pilot, window live | >= 275k | today's reset line: no compaction happened |
| pilot, window not live | >= 250k | today's line |

"Window live" means the hook's environment has `SEAT_AUTOCOMPACT_WINDOW`, which only the `launch.py` diff of section 6 sets, next to the flag. So the text changes with the relaunch and not before. It says the seat was launched with the window, not that `/autocompact` has not changed it since.

A window compaction only fires while the seat keeps making requests, so the 250k line must not stop it; 275k is the fallback. Each line fires once per crossing with its own marker (`note_due/`, `context_over/`, `context_fallback/`), re-armed below its threshold; after a compaction the session id stays and both fire again. The `context_over` row is written as today.

Time the hook before and after on one large transcript (same payload, 5 runs, median) and put both numbers in the ticket.

## 3. PreCompact check

`seat_notes.precompact_state(note_path, page, root, last_activity)` returns `(current|stale|missing, reasons)`:
- missing: no note file.
- stale: any `note_flags` result; no `## NOW` heading with at least one item; or note mtime more than 10 minutes older than `last_activity`.
- `last_activity`: the later of the seat's own last commit (`git log -g --grep-reflog='^commit'` on the worktree's HEAD, so merges fetched from others do not count) and the last `SendMessage` it sent whose message has `type: request` or `type: handoff` (transcript tail, 2 MB). Messages received do not count. The 10-minute tolerance covers writing the note just before the commit or dispatch it records.

`seat_hook`: `PreCompact` prints plain text and exits 0, always. Text (under 2,000 chars): keep the handover note path, open items, branch heads, PR, ticket and job ids in the summary; when stale or missing, "the note was stale at compaction (reasons): update it before any other step". Pilot seats only. Each run appends one row (`ts, session_id, seat, trigger, state, reasons`) through `resolve_write_target("precompact", ...)`; a failed write is ignored. No exit 2.

## 4. Start after compaction

No code now. Verify on the first live pilot compaction that the reread lines appear; record it in the report. An open-items restate line waits for RESET-LOSS scope 1.

## 5. Guide

`agent_session_reset_boundaries.md`, "Over 250k context": one 250k threshold for every seat; an implementer resets at a ticket boundary when the next full cycle will not fit under 250k (#1093 7804351652). Add the 225k line and, for pilot seats, that compaction replaces the `/clear`.

## 6. Owner ask (via the lead), one ask, exact diffs

To state in the ask:
- The owner's text says an auto-compact window of about 250k; the proposal is 283k. The window is not the point where compaction fires. The one documented pair (400K window, compaction at about 367K) fits a fixed 33k margin (window 283k) and a proportional one (window about 270k) alike; which is right is unknown until a busy seat compacts. 283k is the upper of the two.
- The flag takes effect only after the two seats are relaunched through `launch.py`. A seat started by hand has no window.
- The `PreCompact` entry runs on every seat's auto-compaction and prints only for the two pilot seats.
- Compactions seen today are idle ones (about 54.5 minutes idle). The window matters only for a busy seat.
- The study's saving of about 13% a day assumed compaction replaces every `/clear`, so it may not carry over.
- The pilot's 250k text departs from rule #1093 7665933516 (reset at the next non-critical stop, no new step or task first): a pilot seat carries on with its current step so that compaction can fire. It starts no new ticket, and at 275k without a compaction today's reset line returns.

`tools/sessions/launch.py`, in `build_command` (plus the import of the constants and a launch test):

```diff
     cmd += ["--name", target.instance, "--agent", agent_name(target.role), "--agents", agent_definition(target.role, root)]
-    return cmd, {"SESSION_ROLE": target.instance}
+    env = {"SESSION_ROLE": target.instance}
+    if target.instance in COMPACTION_PILOT_SEATS:
+        cmd += ["--autocompact", str(PILOT_AUTOCOMPACT_WINDOW)]
+        env[PILOT_WINDOW_ENV] = str(PILOT_AUTOCOMPACT_WINDOW)
+    return cmd, env
```

A flag, not `CLAUDE_CODE_AUTO_COMPACT_WINDOW`: `--dry-run` shows it, child processes do not inherit a window, and `/autocompact` can still change it in the seat.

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
2. Full cost per reset, compaction against `/clear`. Each compaction is first split by the gap since the previous assistant row: idle (45 minutes or more) or window-triggered.
   - `/clear` baseline (study #634 7801916927): about 0.55M ITE = 0.32M from the 250k crossing to the `/clear` (median 11 requests) plus 0.23M start-up.
   - Compaction: ITE from the 250k crossing to the first normal turn after the compaction, including the post-compaction cache write and any rereads. If the transcript carries no usage for the compaction call itself, the report says so and estimates it, with the method stated.
   - ITE per request = `input_tokens` + 2 x `ephemeral_1h` + 1.25 x `ephemeral_5m` + 0.1 x `cache_read` + 5 x `output_tokens`; with no 1h/5m split, 1.25 x `cache_creation_input_tokens`. Context = input + cache creation + cache read. One row per `requestId` (else message id); `isSidechain` rows and rows with context 0 are skipped. The weights are assumed price ratios.
   - Crossing to `/clear` = the ITE from the first request at or over 250k to the session's last request, in the segment after its last compaction. The study's scripts are in `/mnt/data2/tmp-u24/ctx_study_2026-12-17/` (`overhead.py` has the crossing logic).
   - `testing-implementer-2` is reported beside the pilot seats as context, not as a control.
3. PreCompact rows by state and reason; blocked is 0 by design.
4. Lost open items: after each compaction the seat restates its open items and its planner diffs them.
Also: `preTokens` of each window-triggered pilot compaction against 250k (checks the 283k window).

## Scope guards

Non-pilot seats see no change: every new behaviour is gated on the exact instance. No second note checker. No blocking.

## Acceptance criteria map

At close: AC4 and AC6 (and section 7) moved to TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT; the section 6 diffs to TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK.

AC1 section 2; AC2 section 3; AC3 section 6; AC4 section 4 and 7; AC5 section 5; AC6 section 7; AC7 CI.

## Settled by the planner (12-22)

Exact instances only; once per crossing (AC1 reworded); 283k as the proposal with its uncertainty stated; idle compaction is the known cause of today's compactions.
