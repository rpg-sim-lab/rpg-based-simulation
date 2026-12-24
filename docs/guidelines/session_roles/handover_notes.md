---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Seat handover notes: template and status words

One note per seat in the main checkout's `.claude/handover/` (git-ignored; where it lives and how it is loaded:
`docs/guides/agent_session_reset_boundaries.md`). The owner rules are on one page,
`agent-working/lead/rules_in_force.md`: a note links it and copies no rule from it. Target about 2k tokens. SessionStart
shows at most 8000 characters; a write that leaves a note over that warns at once (`retro_nudge_hook.py`).

## Template

```markdown
# Handover — <seat>
Role: <role id> · Domain/worktree: <domain> / <worktree>
Updated: <date and time>
Reconciled against: main <sha>, rules_in_force <main commit that last changed the page, or its date>, newest #1093 <comment id>

## NOW
- <item>: owner <seat>, <work status>. Branch: <name> · PR: #<n> or none. Blocker: <what, or none>. Next: <action>.

## NEXT
- <queued item>

## Seat rules
Owner rules: `agent-working/lead/rules_in_force.md`. Only this seat's own rules follow.

## Lessons
- <what to do differently, one line each>

## History
<path of the archive file, or none>

After any auto-compaction or reset, reread this note and rules_in_force.md before the next step.
```

`Reconciled against` says what the note was last checked against: update it when you update the note, after reading the
rules page. `python3 tools/sessions/seat_notes.py check` reports, per seat, a note without the line, one reconciled
against an older rules page, and one citing a superseded rule outside Lessons and History. It never blocks. SessionStart (`startup`, `clear`,
`compact`) repeats the flags to the seat with "reread both".

## The rules page

One table, `| id | rule | date | status |`. `id` is `#<issue> <comment id>`; `rule` is one line; `date` is `YYYY-MM-DD`;
`status` is `IN FORCE` or `SUPERSEDED BY #<issue> <comment id>`, and the replacing rule has its own row. A superseded
row stays. `python3 tools/sessions/seat_notes.py rules` checks the format; add `--fetch` when rows are added, to check
that each comment exists on its issue.

After a compaction a hook prints the rules in force (id and text) into the session, so they need no reread to be known. It
joins two copies by id: the main checkout's file, where the lead edits, and `origin/main` as last fetched. A rule is printed
when a copy has it `IN FORCE` and neither has it superseded. Where the wording differs, the copy that changed the row
since the two copies' merge base wins; if both changed it, both wordings are printed. The newest rules are in one output and those that do not fit are in a second (either can
come first), which names by id any that still do not fit. A copy that cannot be read, or a row with a format error, gets one line.

## Status words

Use these words and no others for the three things.

| Of | Words |
|---|---|
| A decision | `proposed`, `owner-approved`, `rejected`, `superseded` |
| Work | `not started`, `in progress`, `done-unverified`, `verified` |
| A message | `sent`, `received` |

`received` never means approved: only the owner's logged answer makes a decision `owner-approved`.
