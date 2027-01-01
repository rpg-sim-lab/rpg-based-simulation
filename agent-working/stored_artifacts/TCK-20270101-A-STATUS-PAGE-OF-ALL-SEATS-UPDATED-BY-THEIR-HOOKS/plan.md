---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS
artifact_type: plan
tags: [ai, observability]
---

# Plan: the status page

## Shape

Two new modules in `tools/sessions/`.

- **`seat_board.py`**: pure rules and the local file. `note(payload)` turns a hook payload into the seat's new record. `open_asks(...)`
  applies the question rules. `render(...)` makes the page text and its JSON block. No network, no subprocess except the start of the writer.
- **`seat_board_post.py`**: the detached writer.

The seat's record (`_seat_board/<seat>.json` in the session state folder, written by rename): seat, session id, transcript path, status, since,
first sentence of the last closing text, its time, open asks (text, time, PR number or none).

## Steps

1. **Rules, tests first** (`tests/tools/test_seat_board.py`).
   - Ask: the last paragraph of a closing text ends with "?", or the text holds a `gh pr merge <n>` command. Only closing texts count
     (`last_assistant_message`), at most 400 characters. The same question asked again keeps its first time. A new merge ask for the same PR
     replaces the old one.
   - Closed by a later user record with `origin.kind == "human"` in the transcript, or by the PR's state. The transcript is read from its end, only
     as far back as the oldest open ask.
   - Status: `UserPromptSubmit` working; `Stop` needs you when an ask is open, else idle; `StopFailure` and `Interrupt` idle, with the reason;
     `Notification` with `permission_prompt` needs you; the next `PostToolUse` or `UserPromptSubmit` ends that; `SessionEnd` closed,
     except for the reasons `clear` and `resume`.
   - First sentence: markdown signs removed, at most 200 characters. A text that the secret scan names is replaced by "(text left out)".
2. **Hook.** `seat_hook.py` calls `seat_board.note` for these events, after its other checks, errors swallowed, nothing printed.
   `PostToolUse` runs on every tool call: it reads the one small file and returns at once unless the status is the permission prompt. Skipped:
   a payload with `agent_id`, a session that is not a roster seat, a headless worker (find the marker that `headless_runs.py` sets).
   When the record changed, start the writer detached (new session, no inherited pipes) and return.
   `stop_advisory.py`, its test, its branch in `seat_hook.py` and the texts that name it go. Its `role_of` is used by `seat_notes.py`: move it to
   `roster.py` or another fitting module first, and keep the roster test that covers the per-ticket rule if the rule still has a user.
3. **Writer.** One at a time per host (file lock, not waiting: a second writer leaves a mark and ends; the holder looks at the mark before it ends, so no change is
   lost). Wait 3 seconds, read all records, runs and the queue, look up the PRs of the open asks, render. If everything but the update time equals
   the last page, stop. Otherwise replace this host's part with one call. A failed call is written to a local file with its time; the next
   write tries again, no loop.
   One issue holds the page; each host has one comment in it and edits only that one, so two hosts never overwrite each other and an edit
   sends no notification. Target: `_seat_board/target.json` (repository, issue, comment id), checked with the daily report's private-target check. Without that file the writer ends silently.
   The check's answer may be kept for a day.
4. **Page.** Sections in this order: Needs you, Seats, Workers and test queue, Could not be read, Updated. Then one fenced `json` block with the
   same data and a `schema` number. Times with the host's offset. Plain words, no session ids, no file paths.
   Seats are grouped by domain and then role (Planner, Designer, Lead), both from the roster, not by ticket; implementer seats are left out,
   workers stand under Workers. Fields of the JSON, as the trial page reads them: `at`, `seats` (`domain`, `role`, `busy`, `since`, `last` and
   `ask` as [time, text] or null), `workers` (`domain`, `ticket`, `title`, `start`), `queue` (`domain`, `status`, `asked`, `started`), `prs`
   (`n`, `title`, `domain`; open ones, without those of bots). Every seat, worker and queue row also has `host` (the host tag of `registries/session_project.yaml`, shown as u24 or ubuntu). Added here:
   `schema`, `host` of the writer, per seat `state` (working, idle, needs_you, closed)
   and `reason`, and `unread` (what could not be read).
5. **Daily report:** one line when the last write failed or is older than the newest record by more than an hour. Nothing otherwise.
6. **Guide:** a short paragraph in `cross_session_messages.md`: what the page is, that no seat writes it by hand, and how a question is recognised
   (end the message with it).

## Scope guards

No timer. No message to a seat. No edit in `.claude/`. No model call. No text from tools or files on the page, only closing texts.

## Changes made while building

- `PostToolUse` looks for `_seat_board/<session id>.waiting`, which exists only during a permission prompt, instead of
  reading the record: the record is named by seat, and finding the seat is the costly part.
- `role_of` went to `resolve.py` (`roster.py` cannot import `instance_ids` without a cycle).
- An implementer seat is on the page only while it needs the owner, so that its prompt or question is not lost.
- The JSON also has `text` per seat, its whole last message up to 2,000 characters (asked by the designer), and `needs` (every open ask, oldest first) and `host` per seat.
- A PR's domain is that of the seat whose merge ask names it, else the branch name's domain prefix, else empty.
- The queue folder is `queue` in `target.json`, else `$HOST_QUEUE_ROOT`.
- The daily report line is added by `daily_agent_report.py` after the report is rendered.

## Planner's part, after the build

Measure a turn end with and without the hook, create the issue with the u24 comment and the setting file, add the hook lines after the owner's yes, check criterion 8.
