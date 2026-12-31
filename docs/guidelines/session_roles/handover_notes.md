---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Seat handover notes: template and status words

One note per seat in the main checkout's `.claude/handover/` (git-ignored; where it lives and how it is loaded:
`docs/guides/agent_session_reset_boundaries.md`). The owner rules are on two pages
("The rules page" below): a note links them and copies no rule from them. Target about 2k tokens. SessionStart
shows at most 8000 characters; a write that leaves a note over that warns at once (`retro_nudge_hook.py`).

## Template

```markdown
# Handover — <seat>
Role: <role id> · Domain/worktree: <domain> / <worktree>
Updated: <date and time>
Reconciled against: main <sha>, rules_in_force <main commit that last changed one of your rules pages, or its date>, newest rpg-private#2 <comment id>

## NOW
- <item>: owner <seat>, <work status>. Branch: <name> · PR: #<n> or none. Blocker: <what, or none>. Next: <action>.

## NEXT
- <queued item>

## Seat rules
Owner rules: `agent-working/lead/rules_in_force.md` (game seats also `rules_in_force_game.md`). Only this seat's own rules follow.

## Lessons
- <what to do differently, one line each>

## History
<path of the archive file, or none>

After any auto-compaction or reset, reread this note and your rules pages before the next step.
```

`Reconciled against` says what the note was last checked against: update it when you update the note, after reading the
rules page. `python3 tools/sessions/seat_notes.py check` reports, per seat, a note without the line, one reconciled
against an older rules page, and one citing a superseded rule outside Lessons and History. It never blocks. SessionStart (`startup`, `clear`,
`compact`) repeats the flags to the seat with "reread both".

## The rules page

There are two. Every seat reads `agent-working/lead/rules_in_force.md`. Seats of the domains rpg, testing and lead, and
whoever changes game code, also read `rules_in_force_game.md` beside it. SessionStart and the text after a compaction name
and print the pages of the seat; a session whose seat cannot be told gets both.

Each page has one table, `| id | rule | date | status |`. `id` is `#<issue> <comment id>`, or `rpg-private#<issue> <comment id>` for the private owner log; `rule` is one line; `date` is `YYYY-MM-DD`;
`status` is `IN FORCE`. A replaced rule leaves the table: its id goes to the list under `## Replaced rules`, on the page of
the rule that holds now, as `- <old id>, <old id> -> <id that holds now>`, so a note that still cites it is flagged. Two rows
that became one are written the same way. `python3 tools/sessions/seat_notes.py rules` checks the format; add `--fetch` when rows are added, to check
that each comment exists on its issue.

After a compaction a hook prints the rules in force (id and text) into the session, so they need no reread to be known. It
joins two copies by id: the main checkout's file, where the lead edits, and `origin/main` as last fetched. A rule is printed
when a copy has it `IN FORCE` and neither has it superseded. Where the wording differs, the copy that changed the row
since their last common commit wins; if both changed it, both wordings are printed. The newest rules are in one output and those that do not fit are in a second (either can
come first), which names by id any that still do not fit. A copy that cannot be read, or a row with a format error, gets one line.

## Status words

Use these words and no others for the three things.

| Of | Words |
|---|---|
| A decision | `proposed`, `owner-approved`, `rejected`, `superseded` |
| Work | `not started`, `in progress`, `done-unverified`, `verified` |
| A message | `sent`, `received` |

`received` never means approved: only the owner's logged answer makes a decision `owner-approved`.
