---
status: active
layer: guidelines
authority: P1
audience: agent
tags: [ai, process-improvement, agent-monitoring]
---

# Agent Session Reset Boundaries

Read at every reset-eligible point — every line here is paid for repeatedly. Kept short on
purpose.

**HARD** — everything that matters is durable (ticket/artifact files, a pushed branch, the PR,
memory) and nothing is in flight. Write the handover note, then say "safe to `/clear`."
Say it AND record it: `python3 tools/sessions/reset_boundary.py declare --kind HARD --row "<the boundary-map row>"` (same for
SOFT and NEVER; it appends to the branch's `reset_boundary.jsonl` shard and never fails). The next SessionStart after a `/clear` adds one advisory
line if the previous session declared no HARD, or if its handover note changed after the declaration; the retro counts declarations.

**SOFT** — durable artifacts already hold the working state, so compaction is harmless. Don't
propose a full `/clear`.

**NEVER** — state lives only in the conversation, or something is still running.

## Universal blockers (any one forces NEVER, overriding the map below)

- A finding or decision that exists only in chat — write it to a ticket, artifact, or memory first.
- A running background task or `Workflow`.
- An unanswered user question.
- A mid-git operation (conflict, rebase).
- An unpushed commit.
- A durable lesson not yet saved to memory.

## Over 250k context

A seat at 250k context or more (input + cache write + cache read of its last request) resets at its next non-critical
stop and takes no new step or task until it has reset. It does not wait for the batch to be done, and on a SOFT row it
writes the handover note and proposes `/clear`. The Universal blockers above still hold. Before reaching the limit, send
heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary.
For this rule, a local-only commit whose branch and sha are in the seat's handover note is not a blocker.
There is one 250k threshold for every seat, and an implementer also resets at a ticket boundary, below the threshold,
when the next full cycle will not fit under 250k (#1093 7804351652).

Compaction window, for the seats named here; every newly opened seat joins together with its role (rpg-private#2 8301552095), first `viewer-planner`, `viewer-designer`, `hud-designer` and `asset-planner`. The others: `testing-planner` and `testing-implementer` (owner exception, #1093 7944111649, kept
after the pilot by #1093 7982978801), and `rpg-implementer-ubuntu`, `rpg-implementer-ubuntu-2` and
`rpg-implementer-ubuntu-3` (#1093 7999264225), and `rpg-implementer`, `rpg-implementer-2`, `rpg-implementer-3`
and `testing-implementer-2` (#1093 8025884441), and `rpg-planner` (#1093 8027212283), and `rpg-planner-ubuntu` (#1093 8027965051), and `rpg-designer` (#1093 8028960831),
and `agent-working-planner-u24`, `agent-working-implementer-u24`, `agent-working-implementer-u24-2` and `lead-planner-u24`
(#1093 8052442722), and `codebase-planner`, `codebase-implementer`, `agent-working-planner`, `platform-planner` and
`lead-planner` (#1093 8053256420). At 225k they are told to bring the handover note up to date and, when launched with the window, not to ask for `/clear`. Compaction replaces their
`/clear`: at 250k they finish the current step and start no new ticket, after each compaction they reread the handover
note and the rules page, and at 275k without a compaction the reset rule above returns.

A one-day trial of compaction at about 180k (#1093 8126228534) has ended (#1093 8174020923): the more frequent
compactions cost more than the smaller context saved.

Any seat, with or without the window, that stays idle for about 54 minutes above about 200k may be compacted by Claude
Code itself, so bring the handover note up to date before a long wait. This is observed on this project's sessions, not a
documented setting, and it does not always happen.

## Boundary map

| Process | HARD | SOFT | NEVER |
|---|---|---|---|
| PR lifecycle | Merged + synced. PR open, CI green, awaiting merge — only if the handover records PR#/branch. | — | CI still polling; conflict resolution in progress. |
| Hand-orchestrated ticket | Finalize closed + pushed. | After Investigate/Plan, with `investigation.md`/`plan.md` written to `agent-working/stored_artifacts/`. | Mid Implement/Test. |
| Formal `Workflow` run (`implement-ticket`, `implement-epic`, `create-tickets`, `investigate-simulation-result`, `simq-audit`, etc.) — the orchestrating session | Workflow finished, results reviewed and recorded. Phase agents already run in fresh contexts of their own — this row is about the orchestrator only. | — | While running. **Unknown, recorded as unknown, not assumed**: whether a background completion notice survives a `/clear`. |
| Disposable background worker | Not applicable: it exits at the end of its step, keeps no handover note and the reset rules do not apply to it (`cross_session_messages.md`, "Headless workers"). | — | — |
| Epic | Between children: each child closed + pushed, `SEQUENCE.md` updated. | — | Mid-child. |
| Planning/design | Plan/tickets filed and handed off. | — | Mid decision thread. |
| Investigation/retro | Findings written to a ticket or retro notes and committed. | — | Chat-only. |
| Cross-session wait (awaiting a peer) | Only if the handover names what's awaited, from whom, and for which ticket. | — | Handover doesn't name all three. |
| CI triage | Conclusion recorded (ticket/report). | — | — |
| Simulation run (RPG side) | Result registered. | — | — |

Any shape not listed defaults to the Universal Blockers above; if none apply, treat it as SOFT,
never HARD — don't propose `/clear` for an uncovered case.

## Handover note format

One file per **role name**, not `cwd` — several sessions share the main checkout. The template and the status words are
in `docs/guidelines/session_roles/handover_notes.md`; write the note to it. Standing rules are not restated in a note:
`CLAUDE.md`, memory and the owner rules pages (`docs/guidelines/session_roles/handover_notes.md`, "The rules page") hold them.

## After a card-changing merge

A role card changes in a running seat only at relaunch or `/clear`. After a merge that changes a card source, an
amended decision, or `registries/session_decisions.yaml`, lead runs `python3 -m tools.sessions.card_citation_check`,
and relaunches or clears the seats it names. The PR body already lists the cards (`docs/guides/delivery_process.md`,
"Decisions named on role cards"); the seat ids are in the check's output.

## Reachability

`.claude/handover/*.md` (gitignored, one file per role, plus `<stem>-N.md` for each numbered instance (`rpg-implementer-2` reads `rpg-implementer-2.md`), so it exists only in the **main checkout**; a note over the hook's 8000-character cap is cut, and SessionStart says so with its size; the launcher,
the hooks and `tools/handover_transit.py` resolve it there via `tools/handover_home.py`, never against a worktree's cwd). The `SessionStart` hook
`tools/sessions/session_start_hook.py` (`startup`, `resume`, `clear`, `compact`) resolves the session's role
from the harness signals, binds the session to it and injects that role's card and **only that role's**
handover note. On `compact`, a note reconciled against an older rules page also gets one "reconcile your note" line; a seat
with the compaction window gets one line instead when its note is missing, has no NOW item, or is older than the rules page or than the seat's
last commit or dispatch.
After a compaction, automatic or manual, two more `SessionStart` entries (matcher `compact`, `tools/sessions/seat_hook.py`) print the owner
rules in force themselves; "The rules page" in `docs/guidelines/session_roles/handover_notes.md` says from which copies. A session that resolves no role (a plain `claude`, or disagreeing signals) gets the older
fallback instead: file paths and first-line titles only, on `clear`, never the note bodies, plus one line
saying how to launch with a role. Everything fails open.

## Launching a role (`cc`)

`python3 tools/sessions/launch.py <role>` resolves the role from `registries/session_roles.yaml`, makes sure
its worktree exists (a missing one is recreated from the role's recorded branch, never from scratch), then
`exec claude --name <role> --agent session-<role> --agents <that one card>` with `SESSION_ROLE=<role>`. The card is
`tools/sessions/cards/session-<role>.md` of that worktree, kept out of `.claude/agents/` so that no other session lists it. A role with `max_sessions: N`
may run `<role>-2` .. `<role>-N`. Runtime state lives in `<git-common-dir>/session-roles/` (see
`tools/sessions/state.py`); liveness is computed from `/proc`, never stored.

**Model.** The launcher passes `--model` with the alias of the role's function, from `function_models` in the role
registry: planner and designer seats (the leads included) `opus`, implementer seats `sonnet` (owner rule, #1093
8056112941; 5.6 or newer). It does so for a new session, a `--resume` and a headless worker, and it wins over a set
`ANTHROPIC_MODEL`. `--model <name>` overrides it for one launch and says so. A running seat keeps its model until its
next launch.

- a **live** role is refused; a **released** or unknown one starts fresh;
- an **orphaned** role (its process is gone, no clean end) is never started or resumed silently: the launcher
  prints the evidence (transcript age, dirty and unpushed state, any git operation left in progress, handover
  age and "Awaiting", candidate transcripts) and asks for `--action resume|replace|inspect`; non-interactive
  runs exit 3 instead of choosing. Resume is always by session id, and only of the dead holder's own session
  by default; replace keeps the old transcript. Candidate transcripts match the instance id and, for the first
  instance, the seat's `legacy_session_name`. A recorded branch already merged into `origin/main` is not used to recreate
  a missing worktree (create it from `origin/main`). A second instance (`<role>-2`) does not take the worktree writer lease.
- `--dry-run` prints the command (the card JSON shown as its file) and changes nothing; it also prints `handover note: <absolute path>`: the note is
  always read from the MAIN checkout's `.claude/handover/`, never from the role's worktree, so a note copied into a
  worktree is not seen;
- a worktree outside the repo or behind `origin/main` is refused (exit 4) before the exec line is printed, unless
  `--allow-stale`; an unverifiable ref (no fetch yet) only warns.

One-line shell alias (installing it is the owner's step): `alias cc='python3 tools/sessions/launch.py'`.

### Where a session must start (the launch rule)

Start a role session **through the launcher, from its worktree** (the launcher refuses a worktree whose
`.claude/settings.json` or `.claude/agents/` differ from `origin/main`, and never execs from outside the repo).
Only the launcher passes the card: a bare `claude --resume` of a seat warns that its agent is no longer available and
runs on the default system prompt. The SessionStart hook's card text is still injected, the system-prompt card is lost.
A session started any other way runs without the project hooks and agent types:

- from the parent directory (`/mnt/data/Working`, not a git repo): no settings, agents or workflows load. Symptom:
  `agent type 'ticket-scoper' not found` (W41 probe run; create-tickets run `wf_4a572e02-40e`, about 240k tokens lost);
- from a stale checkout (the main checkout 57 commits behind, carrying uncommitted changes): the session-roles guard,
  the manual-action sampler and the SessionStart hook can be missing (hours-old worktrees already lack the sampler).
  Symptom: `session_role: unresolved` on a run recorded after the stamp shipped (2026-10-05) and no `manual_actions*.jsonl`
  or `role_boundary*.jsonl` file anywhere (RETRO-2026-W41: 30 of 63 runs stamped, all `unresolved`; the other 33 predate the field).

Check any directory without launching: `python3 tools/sessions/settings_freshness.py <dir>` (exit 0 match, 1 mismatch,
2 cannot verify; it reads `origin/main` without fetching, so `git fetch origin` first). It compares content, not
commit distance, so a branch that itself edits `.claude/settings.json` reports a difference; `launch.py --allow-stale`
overrides that, but never a directory outside the repo. **A `/clear` resume note should include this check** (run it,
and relaunch through the launcher if it reports a mismatch).

The launcher is not the only check. On `startup`, `resume` and `clear` (not `compact`) the SessionStart hook itself adds one
`STALE SESSION CODE` line when `tools/sessions/**`, `tools/handover_home.py`, `session_start_handover_hook.py` or
`registries/session_{roles,authority}.yaml` changed on the local `origin/main` ref since this worktree diverged from it
(one `merge-base` and one `diff`, offline, never a fetch; `settings_freshness.stale_session_code`). A plain `claude --resume` and
a `/clear` therefore no longer start silently on old session code, which is how a lagging worktree injected another instance's
handover note (2026-10-15, TCK-20261015-SESSION-CODE-FRESHNESS-AT-SESSION-START). It compares against the merge base, so a
branch that edits session code itself is not called stale; the fix for a real warning is to sync that worktree to
`origin/main` (each seat syncs its own). If the check cannot run it says so in one line instead of failing the session.

## Moving sessions between machines

A transcript does not cross machines; the handover note is the only continuity that can.
`tools/handover_transit.py` carries notes, the untracked `.claude/handover/drafts/` tree and the
project memory through `agent-working/handover-transit/<host>/` (one rolling bundle per source
host; files stored with a `.txt` suffix so registry and validators ignore them).

**This is the only place the export is prescribed, and it is for a machine move, not for a ticket batch or a PR.** Run it
in its own commit or PR, never inside a ticket batch. The repository is public: the bundle publishes every role's
handover note, all open drafts and the project memory files. (PR #459 once carried 78 such files, +5,099/-1,438 lines,
unrelated to its tickets, because a PR checklist told it to export.)

**A transit bundle carries only OPEN handover state:** role notes, unmerged drafts and memory. Completed
work, merged drafts and probe evidence are never exported. `export` skips a draft whose ticket is in
`agent-working/tickets/done/` or tracked on `origin/main`, anything under an `evidence` directory, a folder
whose ticket drafts are all finished, and a file whose bytes are already on `origin/main` (`--include-all`
turns this off). A role also removes its own completed drafts from `.claude/handover/drafts/` when it closes
the work, so the next export has nothing stale to skip. Every manifest row records what it belongs to
(role, domain, ticket, branch, kind); drafts take the exporting session's role (`--role`, or `SESSION_ROLE`
from the launcher, never guessed: unresolved is listed as `unattributed`).

1. On the machine being left: `python3 tools/handover_transit.py export` (`--roles a,b`,
   `--no-drafts`, `--no-memory`, `--role <role>` narrow or attribute it), then commit and push it in its own
   commit or PR, apart from any ticket work. **An export replaces the host's whole
   bundle, so it has two guards.** Memory is read from the one candidate `~/.claude/projects/<slug>/memory` that
   holds files (the resolved checkout path, the path a session started through a symlink such as `~/Working`
   would use, and home-symlink aliases); two non-empty candidates refuse with both named, and `--memory-dir <dir>`
   settles it. An export that would drop any memory entry, or more than 25% of the bundle's entries, refuses and
   changes nothing unless `--allow-shrink` is passed (so `--no-memory` on a bundle that has memory needs it too).
   `export --dry-run` prints the new and existing counts per kind (notes, drafts, memory) and writes nothing.
   (`TCK-20261006-HANDOVER-TRANSIT-EXPORT-WIPES-BUNDLE-VIA-SYMLINK-MEMORY-PATH`: an export found no memory under
   the symlink-resolved slug and replaced a 148-entry bundle with 2.)
2. On the new machine: pull, then `python3 tools/handover_transit.py import <host> --role <your role>`
   (only that role's notes and drafts plus memory; unattributed and other roles' items are listed as
   skipped, never silently dropped; `--dry-run` first if unsure). Every sha256 is verified before any write; a differing local file is backed up
   as `<name>.local-backup-<ts>` and reported.
3. Start a fresh session per role and read its note. A `SessionStart` hook (`startup`, `resume`,
   `clear`) names any bundle this host has not imported.
4. When every machine that needs it has imported: `python3 tools/handover_transit.py discard <host>`
   (refuses without an `.imported-*` marker unless `--force`). `status` lists bundles.

Export on the machine you are leaving, then import on the new one; importing an older bundle over
a newer local note is the one way to lose work, which is why differing files are backed up.

Message conventions between sessions: `docs/guides/cross_session_messages.md`.

### Disk headroom

On 2026-10-08 the data disk filled mid-day (about 15 GB of `data/runs/` across ~50 worktrees plus ~25 GB of
merged-branch worktrees) and sessions only learned of it from a failed write. The launcher and the SessionStart hook
now say so when free space is below 10 GB (`SESSION_DISK_THRESHOLD_GB` overrides; warn only, never refuse). Before
a batch of N measurement runs, look: `python3 tools/sessions/disk_headroom.py` (free space, run data per worktree;
`--json` for a stable shape). After the numbers are stored, clean that batch's own run directories by run id with
`python3 tools/gate_checks/done_checker_static.py --clean-data-runs --path <run_id>`; never `rm -rf data/runs/*`.

On 2026-10-14 the disk reached 0 bytes free in the middle of a working day, after sessions that had started long
before. So the PostToolUse hook (`tools/agent-monitoring/post_tool_hook.py`, the same settings entry, no new one)
also calls `tools/sessions/disk_warning.py`: one `statvfs` per 10 minutes per session, one line when free space is
below the threshold, checked for repeat at most every 30 minutes and at once when it first drops below 2 GB, and printed
only when the free space in whole GB differs from what this session was last shown. It never fails a tool call. `python3 tools/sessions/disk_headroom.py` now ends with "Removable worktrees": the worktrees
`prune_branches --worktrees` classifies as removable (branch tip equals a merged PR head, clean, no seat, no process
inside) with their sizes, and detached clean worktrees as "detached, check". Report only: removing them is
`python3 -m tools.sessions.prune_branches --worktrees --execute --backup <path>`; who may run it: `docs/guides/delivery_process.md`
("Removing merged worktrees").
