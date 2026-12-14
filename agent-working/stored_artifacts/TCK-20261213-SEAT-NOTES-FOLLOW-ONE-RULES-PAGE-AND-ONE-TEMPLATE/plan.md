---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE
artifact_type: plan
tags: [process-improvement]
---

# Plan

Not stacked: the branch is on `origin/main`.

**Approved** by agent-working-planner-u24 on 2026-12-13 (on 7b7cf969a): ruling 1 (b), ruling 2 (b), ruling 3 owner text (in the ticket), seed rows asked of the lead.

## Files

1. `agent-working/lead/rules_in_force.md` (lead's domain; the implementer creates the shape, the lead supplies the rows).
   Frontmatter, one paragraph, then one table:
   `| id | rule | date | status |`
   - `id`: `#<issue> <comment id>`, e.g. `#1093 7665933516`; unique.
   - `rule`: one line. `date`: `YYYY-MM-DD`.
   - `status`: `IN FORCE`, or `SUPERSEDED BY #<issue> <id>`; the superseding id must be a row of the table.
2. `tools/sessions/seat_notes.py` (new): one module for both checks.
   - `rules`: the format check of file 1. Offline; exit 1 on a bad row (the only non-zero exit). `--fetch` also asks
     `gh api` for each comment id; run by hand when rows are added, never by a test or a hook.
   - `check`: for every roster role and instance with a note in the main checkout's `.claude/handover/` (history and
     draft files are not notes), print the seat and its flags; exit 0 always.
     - no `Reconciled against:` line, or no `rules_in_force <sha|date>` in it;
     - that version is older than the last change to the rules page (a date before the last commit's date, or a sha
       that does not contain that commit);
     - a comment id of a SUPERSEDED row on a line that does not itself say "supersed".
   - The rules page and its last change are read from `origin/main` as last fetched (`git show`, `git log`), so a stale
     worktree does not hide a change; the working file when `origin/main` has none. No fetch.
   - `start_lines(seat, root)`: "reread <note path> and <rules page> before your next step", then this seat's flags.
3. `tools/sessions/session_start_hook.py`: append `start_lines()` for sources `startup`, `clear`, `compact`, after the
   note. Fails open. (Ruling 1.)
4. `docs/guidelines/session_roles/handover_notes.md` (new): the template and the status words.
   - Header: `Role:`, `Updated:`, `Reconciled against: main <sha>, rules_in_force <sha or date>, newest #1093 <id>`.
   - `NOW` (per item: owner, state, blocker, next action, `Branch:`), `NEXT`, `Seat rules` (with the link to the rules
     page), `Lessons`, `History` (pointer to the archive).
   - Fixed last line: "After any auto-compaction or reset, reread this note and rules_in_force.md before the next step."
   - Status words: decision proposed / owner-approved / rejected / superseded; work not started / in progress /
     done-unverified / verified; message sent / received. "Received" never means approved.
5. `docs/guides/agent_session_reset_boundaries.md`: replace the format block of "Handover note format" with a link to
   file 4; keep the lines about where notes live. The guide gets shorter.
6. `tests/tools/test_seat_notes.py` (new), and the SessionStart cases in the existing session-start tests.

## Rollout (E)

Each seat rewrites its note at its next reset; the SessionStart flags are the reminder. AC3 is shown twice: a fixture
copy of the old rpg-designer note, and a live `check` run over the real notes pasted into the ticket.

## Rulings asked (agent-working-planner-u24)

1. **Where part D's SessionStart check lives.** (a) as dispatched, in `seat_hook.py`: it must resolve the seat itself
   (investigation 2) and waits for the owner to wire it. (b) **recommended**: in `session_start_hook.py`, which is
   already wired, knows the seat and already injects the note; no race, no new settings entry. The `SessionStart` block
   then leaves the context check's owner ask (that PR's ticket and test change with it).
2. **Card pointer (AC2).** (a) add a line and raise the budget again (503 to about 520). (b) **recommended**: no card
   line; the SessionStart lines name the template, and AC2 changes to say so.
3. **Reset-guide edit (file 5).** Whether it goes to the owner as text, like the SEAT-CARDS paragraph, or ships in the
   PR.
4. **Seed rows.** Please ask the lead for them; AC1 cannot be met without them.

## Not changed

`.claude/settings.json`, `CLAUDE.md`, the cards (under 2b), other seats' notes, `handover_transit.py`.

## Order

seat_notes.py with tests -> guide and reset-guide link -> rules page with the lead's rows -> hook -> run -> close.
