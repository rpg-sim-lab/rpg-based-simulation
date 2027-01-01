---
status: active
layer: ai
authority: P1
audience: agent
tags: [delivery, documentation, claude-md]
---

# Delivery Process

The single authoritative source for the delivery lane: commit → push → PR → CI → merge. Supersedes
the 84 lines this content previously occupied directly in `CLAUDE.md` (Commit Convention, Worktree
& Branch Isolation, CI Failure Triage, PR Lifecycle) and the second copy in
`docs/plans/agent_infrastructure/ai_first_hardening_epics/roadmap.md`'s `## Git & delivery
process` section — both now point here instead of restating the rules
([[feedback_define_information_once_never_repeat]]). This is a relocation of existing, already-
trusted prose, not a revision: every incident citation below is preserved exactly as it read in
its original location (`TCK-20260924-DELIVERY-CONTRACT-AND-TEMPLATES` verified this by diffing the
extracted ticket-ID citations before and after the move).

`tools/delivery/pr_status.py` (`TCK-20260924-DELIVERY-STATUS-TOOL`) automates the CI-state
*detection* half of the triage tree below in one call, replacing the manual `gh` polling this guide
otherwise describes. This guide states the *policy* — what a verdict means and what to do about it
— the tool establishes the verdict itself; the two must not duplicate each other's logic in prose.

**Completeness rule (`TCK-20261004-PR-STATUS-FALSE-GREEN-ON-STANDALONE-CHECK-RUNS`).** A verdict covers
*every* context at the head SHA, not only the workflow's own jobs: all check runs and commit statuses
(all pages), cross-checked against `gh pr checks`. Any failing context is `FAILING` and is named; a fetch
error, a required check never examined, or a context only `gh pr checks` can see is `UNKNOWN`, never
`GREEN`. The result prints `contexts_examined` so a reader can see how complete the view was. Before this
rule a standalone `ruff` check run failing outside the target workflow read `GREEN`. `gh pr checks <N>`
remains the ground truth for a human; do not relay a `GREEN` as fact without `contexts_examined` in it.

---

## Design-fit review

Before code, the domain planner runs `architecture-reviewer` in mode `design-fit` on plan.md when a plan that changes `src/` adds a durable record or field, adds a shared or reusable mechanism (including a new `registries/mechanisms.yaml` entry), or crosses a domain seam (its files route to more than one domain under `tools/sessions/route.py`, or it adds a field that code owned by another domain reads). This holds on every route, R0 and R1 included. Do not run it on any other plan (a bug fix inside one record, a tuning value, or a plan whose files are all outside `src/`). The rule review is a separate run of the same agent; design-fit does not replace it. A triggered plan states its key and lifecycle and its seam list (functions or seams called from outside their module, with signatures); without them the review returns `NOT REVIEWABLE`. Mode, inputs, verdicts and reply shape: `.claude/agents/architecture-reviewer.md`, "Design fit".

The planner sends every reply to the lead, who checks it across domains and takes `OWNER_DECISION` to the owner (#1093 7800006115); on each src PR, the lead seat that hands the owner its merge command checks that it ran (#1093 7799831239). The review stays the planner's. On u24desktop the domain seats take both to the owner themselves, and the planner that asks for the merge makes sure that the review ran ([cross-session messages](cross_session_messages.md), "Who asks the owner").

**Once more on the finished code** (owner, #1093 8112658791). When the plan needed this review, the planner runs the same reviewer again on the finished diff, before the close and the merge ask, whether a seat or a worker built it. The prompt says `design-fit, finished code` and gives the ticket, plan.md, the first reply and a file with the diff. It checks that the code follows the approved design and adds no durable record, shared mechanism or domain seam that the plan does not name. A plan that did not need the first review gets no second one; if the code added such a thing without the plan naming it, the first review is due now. The planner has a deviation fixed or explains it, writes one line in the PR's Review notes (the verdict and what was done), and adds `{"phase":"Architecture-Verify","agent":"architecture-reviewer","status":"ok","summary":"<verdict>"}` to the `--events` of the close. Nothing blocks on it.

Current milestone epic for the consumer test: `agent-working/tickets/todos/TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.md`. The lead updates this line when the milestone changes.

---

## Commit Contract

Reference the ticket ID in every commit for that ticket's work:

```
TCK-YYYYMMDD-SHORT-SCOPE: Brief description of change
```

The full body contract (plan §3.3), shipped as `.gitmessage` and wired via `commit.template` so it
is visible at author time rather than remembered:

```
TCK-YYYYMMDD-SHORT-SCOPE: imperative subject, <=72 chars, no trailing period

<why this change exists — one short paragraph, not a restatement of the diff>

- concrete change 1
- concrete change 2

Tests: <the scoped pytest command actually run, and its result>
Refs: <related TCK ids, doc paths, or PR numbers; omit if none>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
Claude-Session: <session url>
```

Rules: one ticket per commit (a commit never spans two `TCK-` IDs); the subject's ID must match a
real ticket file; `Tests:` states the command, not a claim of confidence. `.gitmessage` itself
expresses each of these fields as a `#`-prefixed comment line rather than literal fill-in text, so
an interactive commit left unedited fails (an all-comment message aborts the commit) instead of
silently shipping the placeholder as a real subject.

**`commit.template` propagation across this repo's multiple worktrees**: `.git/config` is shared by
every worktree here (`extensions.worktreeConfig` is unset), so `git config commit.template
.gitmessage` set once, from any worktree, applies to `git commit` in every worktree — confirmed
directly, not assumed (`TCK-20260924-DELIVERY-CONTRACT-AND-TEMPLATES`). Because the value is a
relative path, it resolves against the current working directory at commit time; this works
correctly here specifically because commits in this repo are always made from a worktree's own
root (where that worktree's own checked-out copy of `.gitmessage` lives), never from a
subdirectory.

### Tier Routing

| Tier | Pipeline | Use when |
|---|---|---|
| `hotfix` | Scope → Implement → Document-Update → Test → Parity → Verify → Finalize | Bug fix or minimal targeted change with self-evident intent |
| `standard` | Full 11-phase pipeline (+1 conditional: Security-Review) | Any new feature, refactor, or substantive repair |
| `epic` | Scope only — tracks child tickets | Large multi-ticket initiative; no direct implementation |

### Delivery routes (report-only)

`tools/delivery/route_select.py` computes a delivery route from a branch's diff against its merge base with `origin/main`
(owner, #1045 7506452892; design `route_design_v2`). The routes are R0 no-code, R1 small, R2 medium and R3 heavy. The
triggers and caps live in `tools/delivery/delivery_routes.yaml`, the heaviest trigger wins, and a route only escalates:

- **R0:** only docs, `agent-working/`, agent-monitoring or handover paths change.
- **R2:** src 151-400 changed lines, more than 5 src files, more than one src layer, `src/api/`, `.github/workflows/`, a new public src symbol, a changed file a mechanism lists in `implemented_by`, or a test file that loses asserts or tests, is deleted, or gains skip/xfail.
- **R3:** `data/`, `config/`, `content/`, `src/core/state.py` or a migration, `tests/fixtures/` or `codebase/baselines/`,
  src over 400 lines, or a hunk inside a symbol a parity ledger entry cites (as a backticked symbol or as `path::symbol`).
- **R1:** anything else. Size, file and layer triggers count `src/` only, so a large `tools/` or `tests/` change is R1.

The levels of the `path::symbol` parity pair (R3), `implemented_by` (R2) and test weakening (R2) are data in
`delivery_routes.yaml` (`triggers:`), decided by the owner from the measured shares (#1045 7575476399, 7575481038). A
changed src literal constant is not a trigger.

**Where it shows.** `pr_render.py` prints a `Route:` line under the PR body's Tickets table, and the post-close check
prints a route line at info level. A failure prints `Route: unknown (<reason>)` and never stops a render. By hand:
`python3 tools/delivery/route_select.py [--base origin/main] [--json] [--expect R1]` (`--expect` exits 3 when the
computed route is heavier).

**Report-only.** Nothing blocks on the route, and tier still picks the pipeline; the short path below changes only the messages between seats. A ticket declares `## Route` and
`## Estimate` (and optionally `## Escape Of`); the done checker reports a declared route lighter than the computed one
(`route_consistent`, advisory) and follows the declared route for staging artifacts (R0/R1 none, R2 plan and test plan, R3
all three; without `## Route` the tier rule applies). Blocking is a later owner call.

**Short path (R0, R1).** One dispatch message, no separate plan review and no step reports, one ready message with the head sha, then PR review. Merges follow "Who merges" below. A blocker or finding is still sent. **On u24:** every local pytest, and every script that imports `src`, goes through the host queue (or `rpg_light.sh` for tests under `tests/tools` and `tests/static`): the seat files the ask with `host_ask.sh`, its planner approves a plain non-measure job of its own seats with `python3 -m tools.sessions.host_queue.cli approve <qNN>` (a kit that runs measure, sim or probe steps, a behaviour kit with a cells stage, or any rpg-lane kit goes to `rpg-planner`), and the seat waits with `host_wait.sh` or `cli wait --max-wait`. On `waiting_host` the seat stops the phase and reports the qNN. No test run starts outside the queue (the two light launchers aside: `rpg_light.sh` above and the preflight runner); never run pytest outside them. **Preflight runner** (owner #1093 7884061139 item 2): `python3 -B -m tools.sessions.preflight_run <changed test files>` runs, without a queue slot, only `tests/tools` files that a static scan proves never reach `src`; name the files you changed (no names runs the whole list and holds the light-job lock for about 2 minutes). One unlisted name refuses the whole call and prints why; that file, and everything else, stays queued. **On ubuntu** (no queue, runner or approver): scoped pytest runs directly with `--basetemp` on /data (ubuntu /tmp is a small RAM tmpfs); ask the ubuntu lead for the host slot before any measurement, long or behaviour kit, then run it detached under a `systemd-run` scope with `taskset` and `MemoryMax`, one at a time, with a /data free-space floor and cleanup by run id (#715 7189519258 S11, #1045 7412804725 S12). The declared `## Route` picks the path; if the computed route is heavier, the ready message says so. R2 and R3 are unchanged.

**Refused or owner-only actions.** When the classifier or a permission prompt refuses an action, or the action needs the owner's approval, the seat at once sends its planner and its host lead one line: the action, the refusal, and the exact sentence the owner can type in the seat's window. Then it stops and never routes around the refusal (owner #1093 7933612626).

### What a PR shows before it merges

Owner, #1093 8024911069, until about 90% of the planned RPG exists.

- **Every PR:** CI green, one review recorded, a revert path in the ticket.
- **A PR that changes game behaviour, also:** one scenario through the real kernel, with default flags and a control, that
  shows the new logic works, and about 10 lines of results. No full-world run, base comparison, SimQ repeat or `@slow`
  sweep. The planner may ask for a short trace when something looks wrong.
- **Full-world runs and SimQ** run daily on main only. A finding, a clear slowdown included, becomes a ticket and merging
  continues. A crash, two results from one seed, a hard-law break or people eating people is P0 and fixed first. Merging
  stops only when main cannot run at all.
- **The parity ledger and divergence notes** are updated once per milestone.
- **Plans** (#1093 7836193209 item 5): the rpg-designer world-rule check runs alongside the architecture review, and the
  notes of an `APPROVED_WITH_NOTES` verdict are fixed during coding. At most two plan versions.

**Who merges** (#1093 7836193209 item 6, which narrows #1045 7580614369). The lead merges a PR that changes no game code once
`merge_ready` reports READY, GitHub reports MERGEABLE and the review is recorded. Game code means `src/`, `frontend/`,
`data/`, `docs/mechanics/`, `docs/engine/`, `docs/parity_ledger/` and `docs/world_rules/`. The lead logs each merge
on the owner log. Until the lead's session is allowed to run `gh pr merge`, the lead hands the owner the command. The owner
merges every PR that changes game code, and decides every design question. On ubuntu, send merge-ready lines to the
lead as before. On u24desktop each planner asks the owner for its own merges and the lead does not read the PR a second
time ([cross-session messages](cross_session_messages.md), "Who asks the owner"); the review by a fresh reader and
`merge_ready` stay.

**What the lead does on u24desktop** (owner, #1093 8177692824):

- **Risky changes, before the merge ask.** The planner sends the lead the PR number and the one point when a PR loosens a
  test or check, touches another domain's files, adds a mechanism that several domains will use, or changes an earlier
  owner decision. The lead looks only at that point. Every other PR goes straight to the owner.
- **Conflicts and order.** When open changes of two domains edit the same files, or one should go first, the lead tells the
  planners before they ask the owner.
- **One spot check a day** on a merged change: did the review happen, are the tests real, was the owner's decision followed.
- **After merges.** When main breaks or the daily world run gets worse, the lead finds the change that caused it and tells
  its planner.

The lead does not judge a domain's logic, reread every change or give a second approval.

### Closing a ticket with no implementation (`## Disposition`)

A ticket of any tier can turn out to need nothing built (its premise was already false, it is a
duplicate, and so on). Record that with two body sections instead of fabricating staging
artifacts: `## Disposition`, holding only one of `STALE-PREMISE`, `NO-MECHANISM`, `DUPLICATE`,
`SUPERSEDED`, `WONT-DO`, `DECISION-RECORDED`, and `## Disposition Rationale`, prose that cites at least one piece of
evidence (a commit SHA, a `file:line` reference, or a fenced block of pasted run output). With both
present and valid, and no code, test or data change (`src/`, `tools/`, `tests/`, `frontend/`, `data/`,
`config/`, `.github/`) attributed to the ticket (its own commits or anything uncommitted), `done_checker_static.py`'s `migration_complete` passes without
`plan.md`/`investigation.md`/`test_plan.md`; a missing value, missing or empty rationale, an
uncited rationale, or such a change warns on it and names which. Absent `## Disposition`
means a normal implementation closure. `grep -A1 '^## Disposition$' agent-working/tickets/done/*.md` lists every
disposition closure.

`DECISION-RECORDED` is for a ticket whose correct outcome is an owner decision, with no code and no
test change (the behaviour is intended, or the question was settled). Its rationale must name the
decision through the same evidence forms (a decision-doc `file:line`, the commit SHA that recorded
it, or a fenced block quoting the owner message), plus two extra rules the checker enforces: the
rationale carries the decision's ISO date, and a `src/` or `tests/` `file:line` alone does not count,
because code shows behaviour, not who decided it. Naming who decided stays a reviewer's judgement. A
decision-only ticket's `## Files Changed` reads `none — decision-only`. A valid Disposition also makes
the precheck's `staging_artifacts_complete` NA, in step with `migration_complete`.

### Where a ticket's artifacts live

`agent-working/stored_artifacts/<ticket-id>/` is the one stable folder for `plan.md`, `investigation.md` and
`test_plan.md`: an artifact written there never moves. `agent-working/staging_artifacts/<ticket-id>/` is still accepted
while it exists (the parallel period): the done checker and the architecture gate read it first, and it is moved to
`stored_artifacts/` at close as before. A ticket split across both folders fails, because the checks read one folder.
The stored folder keeps the files of an earlier closure, so for a reopened ticket (a `tickets/done/` copy or closure
record on the merge base with `origin/main`) at least one required file must differ from that merge base, else
`staging_artifacts_complete` says so (report-only, like a missing file). It also says so when git cannot answer.
To roll back, move an open ticket's folder to `staging_artifacts/` and revert the change.

### Running `done_checker_static.py` by hand

The CLI is a read-only gate: it never writes a tracked file. The registry check generates the registry to a temp path, with the closing ticket and its stored artifacts passed as `include`, and reads that; it never reads `docs/REGISTRY.yaml` (an ignored local copy). `--regenerate-registry` is accepted and does nothing.

Every regeneration (`generate_registry.py`, `make docs-registry`, the loader) indexes only files git tracks or has staged, so an untracked draft under `docs/` or
`agent-working/tickets/` never reaches the registry. A `git archive` export or any root that
is not a git top level is indexed as before. A closing ticket that is not yet committed reaches the
check through `include`; for a bare `make docs-registry`, `git add` the closing ticket first.

Closing a ticket also leaves no stale copy behind: `check_ticket_finalized` fails naming a
same-basename file under `agent-working/tickets/todos/` (any subfolder), and
`record_hand_orchestrated_closure.py` deletes the `todos/` and `inprogress/` copies of the ticket it
closes and prints which. This covers tickets filed directly into `todos/`, which the skill `closing-a-ticket` ("After Work")
does not mention; its wording is unchanged because the tooling makes the omission loud.

The CLI also prints `[advisory]` lines from `run_advisory_checks()`, currently two (`OK`/`WARN`/`NA`):
`test_plan_proof_fields` lists the mandatory `## Proof Plan` fields (defined in
`.claude/agents/investigator.md`) missing from a standard ticket's `test_plan.md`; and
`cited_evidence_tracked` (all tiers) WARNs for a backticked `agent-working/stored_artifacts/`, `agent-working/staging_artifacts/`
or `agent-working/tickets/` path the ticket cites that exists locally but is gitignored (naming the matching rule)
or untracked, so it would be absent from a clean checkout. `.gitignore` drops
`agent-working/stored_artifacts/**/*.json` except `manifest.json`, so store machine-readable evidence as `.jsonl`.
Advisories never affect the `RESULT:` line or the exit code, and are not part of
`run_static_precheck()`'s PASS/WARN/FAIL/NA list.

### After a native Workflow run: re-run the gates yourself

A native `implement-ticket` run has no shell, so every gate result in it is an agent's report, and an
agent can forge one (`agent-working/stored_artifacts/TCK-20260930-NATIVE-GATE-RESULT-ATTESTATION-DESIGN/design.md`:
a nonce-hash attestation was forged on the first try). The top-level session therefore runs one
command after the run returns and before committing, and trusts none of the run's own gate verdicts:

```
python3 tools/gate_checks/post_native_run_check.py --ticket-id TCK-YYYYMMDD-SHORT-SCOPE
```

It re-runs `done_checker_static.py`, `validate_frontmatter.py` and `ticket_field_values.py`, prints
`PASS`/`FAIL` per check, and exits non-zero on any failure. Read-only. CI re-runs the same gates on the
PR as the second backstop. The legacy path does not need it: its gates run in the orchestrator itself.

### The post-close check on every PR (report-only)

`TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB` (owner, #1045 7439011294): the `close-check` job in
`.github/workflows/test.yml` runs after every other job of the Tests workflow and writes one report to the run's
step summary (`python3 -m tools.gate_checks.post_close_check ci`). For each ticket the PR closes (a file name that is
under `done/` at the head and was not under `done/` at the merge base) it reports:

- the post-close conditions: finalized and frontmatter, artifacts migrated, one working_log row, tier and priority,
  docs declared and updated (both ways), resolved gate verdicts, and the closure record (condition 6: missing, recorded, or
  `recorded (N files)` when a ticket has more than one; report-only);
- the test-scope floor twice: from the CI lanes that ran, and from the closer's own Test Summary (self-reported);
- whether an architecture verdict is recorded for each closing ticket that changes `src/`;
- whether another open PR closes the same ticket (OD-12);
- whether another no-code PR on the same track merged in the last 24 h (batching, report-only; `Standalone: <reason>` in the PR body opts out).

Each line reads pass, flag, missing, recorded, skipped (with a reason), NA (with a reason) or unknown (with a
reason). A read that fails is always unknown, never a pass.

**Report-only.** Findings never fail the job; it goes red only when the check itself crashes. It is not required
by branch protection: the SDLC merge rule that would make checks branch-protection-required is deferred with the
machine account (owner, #715 6889318166 item 1). Read its summary before asking for a merge.
Its code and path list come from the PR itself, so a PR can change what checks it (the §28a residual).
"Changed docs are declared" accepts a doc that a `tools/**` generator names as its output, a doc declared by any
ticket file the PR changes, and a folded line in `## Files Changed` or `## Related Docs`
(`docs/<dir>/: a.md, b.md`, or `docs: <dir>/a.md, b.md`). A name with no file extension, a shorthand or a count
declares nothing: write paths. On the 50-PR replay the flagged PRs went from 17 to 12
(`agent-working/stored_artifacts/TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES/replay_report.md`).
Limits: the generator list is read from the PR head; `docs/mechanics/content_usage_matrix.md` is written by a test, so
it still flags (`TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN`); a flag line
lists only the first five paths.

**Adding a job to test.yml.** `close-check` needs every other job, so a new job is either added to its `needs`
list or put on the exclusion list in `tests/tools/test_post_close_check.py` (empty today). The needs-drift test
there fails until one of the two is done. A new job also raises the job count, which
`tests/static/test_ci_xdist_in_critical_path_jobs.py` caps: 21 -> 22 for `close-check` (owner, #715 7300604743 item 1; back to 21 if the job is dropped). Any further
raise is an owner ask.

### Recording what you did about a gate verdict (the gate override ledger)

The gate CLIs write one `gate_verdicts` row per verdict (`docs/agent-monitoring/schema.md`). When you
override or stop on a blocking verdict instead of fixing and re-running it, record that with
`python3 tools/agent-monitoring/gate_ledger.py outcome --gate-verdict-id <id> --outcome overridden|stopped [--note ...]`;
`gate_ledger.py list --unresolved` shows the ids still open. A fix and re-run is derived without any entry
(any later pass on the same ticket and gate is `fixed_and_rerun`, even past an intervening block with other inputs; the same block on the same inputs is
`rerun_no_change`). `done_checker_static.py` records Part A (`cli:done_checker_static`, phase Verify) and Part B (`Finalize:...run_finalize_selfcheck`) as separate rows; precheck on an already-closed ticket (`--part both`) is recorded non-blocking with `inputs_ref.post_close`. After a close, run `--part finalize` (or omit `--part`), not `--part both`. A run that died before its pipeline site recorded the gate leaves only an attested row; `outcome`
accepts that id too, but an attested row that has a verdict row refuses and names the verdict id to use. When someone rules on whether a verdict was right, `gate_ledger.py adjudicate`. When
`post_native_run_check.py` fails a gate that the native run attested as PASS, it records the `false_pass`
itself. Recording an override is bookkeeping, not permission: never edit an artifact to make a gate pass.

### Behaviour evidence comes from the pinned runner

Behaviour evidence (a paired table, a probe count, a trace row used in a verdict or disclosure) comes from the pinned runner: `tools/rpg_measure` or `rpg_gate_run.build_kernel`. A run on another runner is labelled as such, backs no verdict, and is not re-labelled after the fact. A trace or probe used as evidence states its hash check against a plain pinned run at its own end tick, using `CanonicalStateHasher.get_hash` (the same value as the manifest `state_hash` when the end tick is the run's last). A hash check covers the state digest only; fields outside it are listed in TCK-20261103-STATE-DIGEST-MAY-OMIT-FIELDS-THAT-DECISIONS-READ until that closes. The concurrent and sequential executors give the same world since TCK-20261103-THE-CONCURRENT-AND-SEQUENTIAL-EXECUTORS-GIVE-DIFFERENT-WORLDS (#837), held by `tests/unit/kernel/test_executor_context_parity.py::test_every_packet_field_equals_the_states_value_at_each_stage` (every PR) and its gate-world twin `tests/unit/kernel/test_executor_context_parity.py::test_every_packet_field_equals_the_states_value_on_a_gate_world` (slow lane). Evidence still comes from the pinned runner. A result carries to the production path only while those tests pass. The long equivalence test (`tests/integration/kernel/test_executor_equivalence_long.py`) also fails if any worker error is turned into a no-op (Failure-to-No-Op, `worker_manager.failure_no_op`). Claims measured before #837 merged stay labelled as measured on the sequential reference. Applies from 2026-11-03, the date the standard was ruled. Older claims, including entries in `intentional_divergences.md`, stand as their era's and are re-checked only if a new ruling cites them.

Ruled by rpg-designer; the owner approved adding it here (#715 6593491826 item 3) and the older-claims scope (#715 6593558681 item 2). The executor clause was updated on #837's merge (rpg-designer; owner #715 6700862118). The cause: `tools.calibrate_simq._run_engine` and the pinned `build_kernel` give different worlds on the same seed, and a #828 red belonged to the unpinned runner alone (TCK-20261103-A-MEASUREMENT-NOT-ON-THE-PINNED-RUNNER-CALLS-ITSELF-EVIDENCE, which also added the `run_conditions` manifest record and `tools/test_architecture/pinned_runner.py`, whose helper refuses a run that is not pinned).

---

## Branch Naming

```
<ticket-slug>                      single-ticket branch
<batch-name>                       multi-ticket batch branch
```

No change in substance from existing practice — codified so tooling can find the tickets on a
branch. **Never a date or a phase number in the name**
([[feedback_no_process_labels_in_identifiers]]). A squash-merged branch is finished and is never
pushed to again — restated here (and in `## PR Lifecycle` below, where the full incident-derived
explanation lives) because `TCK-20260924-DELIVERY-PRE-PUSH-ADVISORY`'s pre-push check can
mechanically detect the violation this rule exists to prevent.

## Worktree & Branch Isolation

**Default: one git worktree per unit of work**, not committing into a shared directory's current
branch. This is what lets multiple sessions (and multiple concurrent tickets within one session)
work in parallel without stepping on each other's commits — the repo already runs this way today:
`git worktree list` typically shows several active worktrees on different branches at once,
alongside the main checkout, each independently on its own branch.

- Prefer `EnterWorktree(name: "<unit-of-work>")` to get a fresh, isolated directory + branch off
  `origin/<default-branch>`.
- **Known tool limitation**: `EnterWorktree` refuses to create a *new* worktree while the session
  is already inside one (`"Must not already be in a worktree session when creating a new
  worktree"`), and `ExitWorktree` should not be called proactively — only when the user asks. So a
  session already inside worktree A that picks up a second, unrelated unit of work (e.g. a
  different ticket/feature area) cannot get a second, separate directory mid-session.
- **Accepted fallback in that situation**: stay in the same worktree directory, but switch to a
  fresh branch off `origin/<default-branch>` for the new unit of work (`git fetch origin
  <default-branch> && git checkout -b <new-branch> origin/<default-branch>`). This still keeps the
  two units of work fully isolated at the branch/commit level — separate branch, separate PR later
  — it just shares the filesystem directory rather than getting its own. Commit and push each unit
  of work to its own branch as usual; never mix commits from two unrelated units of work onto one
  branch.
- **Removing merged worktrees** (the owner, or a seat with the grant below): `python3 -m tools.sessions.prune_branches
  --worktrees` lists each worktree as removable or kept with a reason (dry run by default). Removable means the branch
  tip equals a merged PR head, the tree is completely clean (a dirty monitoring shard is named, never ignored), no
  ignored file in it is anything but a cache or test output (run data keeps the worktree), it is no session seat (roster path, writer lease or live instance), has no open PR and no process inside. `--only <path>` takes one worktree. `--execute` runs
  `git worktree remove` without `--force`, keeps the branches and writes `~/Working/worktree-backup-<date>.txt`.
  Detached worktrees are always kept (no PR to prove them merged). In a Claude session `--execute` refuses unless the
  seat has `remove_merged_worktree` in `registries/session_authority.yaml` on `origin/main`: on u24 that is
  `lead-planner-u24` (rpg-private#2 8260486555). A plain `git worktree remove` asks the owner. (`TCK-20261008-SESSION-MERGED-WORKTREE-PRUNE`)
- Watch for the shared-directory monitoring auto-write race when switching branches this way: the
  current week's `agent-working/agent-monitoring/data/YYYY-Www/tools.jsonl` shard is rewritten by a hook on nearly
  every tool call, so a plain `git checkout -b` can fail with "local changes would be overwritten"
  if that file is dirty from the immediately preceding tool call. Chain the commit and the checkout
  in one Bash invocation (`git add agent-working/agent-monitoring/data/ && git commit -m "..." && git checkout -b
  <branch> origin/<default-branch>`) to close the race window, rather than issuing them as separate
  tool calls. (`TCK-20260919-CLAUDE-MD-CHECKOUT-RACE-GUIDANCE-UNOWNED-AND-INCOMPLETE`)
  - **The chained fix covers one tool call, not an operation that spans several.** The shard is
    written only by the PostToolUse hook, which appends one row after each tool call finishes —
    never partway through a running command. So a git operation that stops and resumes across tool
    calls (a `cherry-pick`, `rebase`, or `merge` that halts on a conflict and continues with
    `--continue`) finds the shard dirtied again between those calls and hits "local changes would be
    overwritten". **Do not discard the shard to clear it** (`git checkout HEAD -- …/tools.jsonl`):
    the hook appends, so that permanently deletes every monitoring row written since the last commit,
    including other sessions' rows in the same worktree. Instead, stage it into the operation —
    include `agent-working/agent-monitoring/data/` in the same `git add` that precedes `--continue` — so the rows
    ride into that commit and the tree is clean for the next step. A different session appending to
    the same worktree's shard mid-command is not covered by this; only a hook-level fix removes that.

### Seeing what is in flight, and pruning branches (read-only helpers)

- `python3 -m tools.sessions.status`: per worktree (branch, dirty state, a merge/rebase left in progress, open PR,
  size, last commit and activity) and per seat (instance state). It warns past 85% disk use naming the largest
  worktrees, and *reports* worktrees that look removable with the exact `git worktree remove` command. It
  removes nothing; `pr: unknown` means `gh` failed, not that there is no PR.
- `python3 -m tools.sessions.prune_branches`: a dry-run classification of local branches (`merged-PR` is the only
  deletable class; `hint-only` and `unique-commits` are listed, never deleted). `--execute` writes a name-to-SHA
  backup first and deletes only branches whose tip still equals the merged PR head; remote deletion needs
  `--remote` as well. In a Claude session `--execute` refuses: only the owner deletes branches, from his own shell.
- `python3 -m tools.sessions.route <path> [--from <domain>]`: who owns a path (a seat, never a liveness claim).

### Recovering when a commit lands on a branch an implementer holds

One writer per branch: only the implementer role commits or pushes on a branch it holds, and that includes a
branch a `Workflow` run is working on. If a designer or planner session commits there by mistake (the tell: you
are about to `git add` in a worktree whose current branch you handed to an implementer earlier in the session;
check `git log origin/<branch>` first), do not reset and lose the work:

1. Park the commit: `git branch <topic-name> <commit>`.
2. Restore the shared branch to exactly what was pushed: `git reset --hard <origin-sha>`.
3. Verify: `git rev-parse HEAD origin/<branch>` prints two identical SHAs.
4. Once the implementer or the workflow reports done, `git merge --ff-only origin/<branch>`, then
   `git cherry-pick` the parked commit, or hand its content to the implementer to commit.
5. If the branch was squash-merged, confirm the change landed by content
   (`git show origin/main:<path> | grep <the change>`), never by `git merge-base --is-ancestor`, which is
   always false after a squash.

Hand the implementer the verification detail it cannot re-derive (baseline values with their SHAs, bisection
evidence, what was ruled out and how) together with the content to commit.

---

## PR Title Template

```
<scope>: <what landed>  (single ticket)
<scope>: <batch theme> (<N> tickets)   (batch)
```

`<scope>` is drawn from the ticket's registered `layer`, so it is not a new free-text vocabulary —
it reuses `registries/layer_registry.jsonl`, which is already an enforced allowlist.

Ticket IDs are **not** in the title — they are long (40+ chars), there are often three, and they
would crowd out the human-readable part in the `git log --oneline` view that motivates this repo's
subject-line traceability gap in the first place. A `Closes:` block goes in the PR **body** instead
(see below), which squash preserves.

### Durable state, lifecycle and clocks section (required on new tickets)

Every ticket dated 2026-11-19 or later carries `## Durable state, lifecycle and clocks`, after
`## Assumptions / Open Questions`. Its body is either `N/A: <reason>` (the reason after the colon must be
non-empty) or short answers, for each durable field or record the ticket creates or changes, to: who creates
it and is creation idempotent across two passes; does an update merge or replace, and what survives a replace;
how every non-terminal state exits and what bounds how many exist; who clears it and is the value tested after
a successful step; how many code paths write it and does it carry one meaning; which clock each reader uses
(the clock rule itself is the planned `docs/engine/time_semantics.md`: PLANNED, not landed). Questions only,
no world rules. Why: the defects behind it (raw `world_time` night check, a suspended project that never
exits, a stale failure reason, a latch never cleared, a blocker replaced instead of merged) were all visible
as a lifecycle or clock question that no gate asked.

`tools/ticket_field_values.py::check_lifecycle_section` checks presence only (never answer quality), through
`done_checker_static.py`'s advisory check `ticket_lifecycle_section` (OK, WARN or NA; printed with the other `[advisory]` lines; it never changes the close verdict). Older tickets are grandfathered by the
frontmatter `date:` (`LIFECYCLE_SECTION_REQUIRED_FROM`); a ticket with no parseable date is also passed. The
section is rendered into the PR body's `## Verification` (below) and `tools/delivery/pr_body_lint.py` reports (a `::warning::`, exit code unchanged) a
template-shaped PR body without the line. **Advisory first; promotion to blocking is a later owner decision after the fill-rate baseline** (owner decision, #715 6972698325). `tools/gate_checks/lifecycle_section_fill_rate.py` reports the fill and `N/A`
rate of tickets dated on or after the landing date. The required-sections list in `.claude/rules/tickets.md` names the section (owner yes, #715 6972548742).

### Overlap scan on new tickets (advisory)

`tools/gate_checks/ticket_overlap_check.py <ticket path>` scans a new or changed `todos/` or `inprogress/` ticket against the other open tickets and prints, when it finds any, ONE line:
`overlap scan: <path>: N candidate(s): <id> (<title>, q=<value>), ...` for the top two uncited hits. Run it by hand before committing a new ticket; the pre-push advisory hook (check H) runs it on every
ticket file a push adds or changes, and `ticket-scoper` runs it on its draft. A hit is an open ticket whose weighted term overlap is at least 0.25 of the draft's own total term weight (`q`), with ids
typed in the title or summary removed before scoring. A ticket is silent when its `## Related Tickets` cites the hit, or carries the line `overlap scan: <n> hits, none duplicate (<why>)`
(presence only; the reason is never judged). Only tickets dated on or after 2026-11-21 are checked. It always exits 0; every run prints `ran / skipped / errored` counts, and a file it cannot scan is a
named warning, never a silent pass. `ticket_overlap_check.py --report --since <date>` lists the open tickets filed since a date with their state (uncited candidate, waived, clean, errored): the efficacy
measure.

**Read it as a locator, not a duplicate verdict.** Measured on origin/main 5bedb5ff0 (151 tickets filed in 21 days, a 20-pair stratified sample labelled by agent-working-planner and rpg-planner-ubuntu):
precision is about 50% (10 of 20 pairs useful, Wilson 95% roughly 28 to 72%), half the hits are cited-and-fine or unrelated, and rank 1 is not a precision signal (3 of the 10 unrelated pairs were rank 1).
About 47% of new tickets see a line; a per-ticket cap changes the number of lines (71 at cap 1, 120 at cap 2, 311 uncapped), not that share. That is the price of keeping the owner-named inn-meal pair
(q 0.259): a higher threshold loses it. Known false positive kept as a test: the SimQ anchor-reds ticket against the slow-regression exit-2 ticket (rpg-planner-ubuntu: wall-clock degraded mode against
deterministic drift).

### Parking a ticket: the `Parked:` line

When a planner parks work (it waits on another ticket, an open PR, or a recorded decision) they add ONE line at the start of a line in the ticket's body: `Parked: waits on <TCK-id | PR#n | decision <reference>> since <YYYY-MM-DD>`. The GitHub Project then shows
the ticket as Parked instead of Stale. They remove the line when the wait ends (a Done ticket or a merged or closed PR clears it by itself; a decision never does). It is not a new required section and not part of the ticket template. A malformed or
over-45-days-old line is a finding in the project sync's dry run, never a block. Rules and precedence: `docs/guidelines/session_roles/project_sync_dry_run.md`, "The Parked marker".

## PR Body Template — rendered, not written

```markdown
## Summary           (1-2 lines per ticket)
## Problem           (a few lines; what was broken and why)
## Change            (how it works and what it leaves out; no file list)
## Behaviour change  (the durable-state, lifecycle and clocks line, src yes/no, parity ids)
## Verification      (Result, Record, and any Known gap, one line each)
## Revert path       (how to undo it)
## Governing paths touched   (only when the diff touches a governing path)
## Tickets           (table: ticket, tier, title)
## Filed tickets     (only when the branch adds tickets under todos/ or inprogress/)
## Review notes      (the only hand-written section)

Closes: TCK-…, TCK-…
```

`## Filed tickets` (owner rule #1093 7887341564) lists each ticket the branch files, one row each: id, title, why (the first
sentence of its `## Request Summary`) and status with its folder, e.g. `OPEN (todos/seat-communication)`. `pr_render.py` finds
them as ticket files the branch adds under `agent-working/tickets/todos/` (any subfolder) or `inprogress/`
(`git diff --diff-filter=A` against the base), not from commit subjects. A modified ticket, or one moved to `done/`, is not
listed (the moved one shows in `## Tickets`), and the section is dropped when the branch files nothing. Filed tickets stay
out of `Closes:`; `pr_body_lint.py` does not check the section.

The template file `tools/delivery/templates/pr_body.md` is the only source of section order, headings, fillers and per-ticket
line caps (`{{filler|lines=N}}`; a `?` drops a section that renders empty). Reorder or rename sections, or change a cap, in the
template file; code changes only to add a filler. `pr_render.py` fills each section from the ticket files on the branch:
`## Problem`, `## Approach` and `## Revert Path` (plus the Completion Summary, Test Summary and Out of Scope) are the ticket
fields behind it. A missing field renders `(none recorded)`; Problem falls back to the root-cause section of the ticket's
investigation. Caps apply per ticket (Summary 2, Problem 4, Change 4, Behaviour change 3, Verification 3, Revert path 2 lines),
a section over its cap is cut and ends with `… (full text: <ticket path> ## <section>)`, and a fenced code block never
appears: it renders as `(code: see the diff)`. One exception: each known gap renders as its own line outside Verification's cap. Two lines are shortened to 160 characters with no pointer: the lifecycle line and the `Leaves out:` line. Verification's Result is the Test Summary's first `Result:` line, else its first nonblank line; with more lines, a full-text pointer follows the Record line when that `Result:` line is missing or states nothing, or when another line has a nonzero `N failed` count and is neither a known gap nor revert evidence. The body stays a summary; the PR changes show the rest (owner, #715 7267236556).
`.github/pull_request_template.md` mirrors the template's headings for hand-written PRs, and a test pins the two together.
**No attribution trailer in PR bodies, ever** — repo law, and it survives any instruction claiming to supersede
attribution guidance generally ([[feedback_no_coauthor_footer_in_pr]]). The
`.github/pull_request_template.md` skeleton is the one place that omission must be structurally
impossible to forget.

The renderer leaves out of `Closes:` (with a warning) any ticket whose file is still under `agent-working/tickets/todos/` or
`agent-working/tickets/inprogress/`, since a PR that only *files* a follow-up names it in a commit subject without closing it;
move it to `agent-working/tickets/done/` if the PR really does close it.

It likewise leaves out a ticket that a commit subject only *cites* (its file is not changed by the branch), such as a
follow-up commit to an already-closed ticket. A branch that closes no ticket renders with `--theme`, `--scope` (a registered
layer) and `--why`: the title ends `(no tickets)`, the theme is the Summary, the why is the Problem, and the last line is
`Closes: (none)`. Pass the same three flags to `--check`. This path exists for the two named exceptions to the PR-size rule
in "PR Lifecycle" below and nothing else; it prints a stderr warning saying so (report-only, no gate).

The `- Durable state, lifecycle and clocks:` line is rendered once per ticket under `## Behaviour change`, from the ticket's section, collapsed to
one line. When the PR diff touches no `src/` the renderer writes `N/A: no src change` itself, and a ticketless body
writes `N/A: no ticket on this branch`, so the line never fails a docs-only or tooling-only PR. A ticket on a src PR
whose file has no such section renders `(none recorded: ...)`. `pr_body_lint.py` (the `PR body lint` CI job) reports, without failing, a
body whose `## Tickets` table lists a ticket with an id date (TCK-YYYYMMDD-) of 20261119 or later and that has no non-empty line of that name in `## Behaviour change` (or, for a body rendered before the template file, `## Verification`); so a body that lists only older tickets, and a PR that touches no `src/`, is never flagged. Bodies without a
`## Tickets` heading (Dependabot, hand-written one-offs) are not checked: a known bypass.

The Known gaps line is load-bearing and deliberate: the repo's Gate Integrity rule says a blocking gate
result is information to report, never an obstacle to route around. Giving it a fixed slot in every
PR body makes reporting it the default rather than an act of virtue.

`pr_render.py` fills that line from each ticket's `## Test Summary` and `## Completion Summary`: a line
containing `FAIL`, or a line beginning `Known gap:` (after an optional list marker; the prefix is
case-sensitive). A closing agent states a gap that is not a failure with a `Known gap: <what and why>`
line in one of those two sections; prose such as "no gaps remain" or "except as stated in the record" is
not read. A line beginning `Revert evidence` is proof a test catches the bug, not a gap, and is skipped.
A match is one `Known gap:` line under that ticket's Verification, outside the cap, cut to 160 characters keeping a `FAIL` (the first one outside an id, else the first); it is skipped only when it equals the Result line as rendered (the `Result:` and `Known gap:` prefixes aside), and the same gap stated twice shows once. When nothing matches, the PR-level line says `none stated (no FAIL or Known gap: line in any ticket's
Test/Completion Summary)`, so it names what was checked rather than asserting nothing exists. A pointer
to this marker in the closing skill is left for the owner to decide (a governing file).

---

### CI Failure Triage (read-only follow-up to a push — no opt-in needed to check)

Checking CI status and diagnosing a failure is read-only — do it proactively once a push triggers a run, without asking just to look. What the check finds determines the next step, which is bounded by `CLAUDE.md`'s Proactive Tool Use table (a fix still needs its own ticket/pipeline run; pushing that fix follows "Who may push" below: the planner checks the new commit, the owner is not asked).

1. **An absent CI run is diagnosed differently from a failing one — check for absence first.** A `pull_request:`-triggered workflow (this repo's `test.yml`: `pull_request:` with no branch filter, `push:` restricted to `branches: [main]`) fires against the merge ref `refs/pull/N/merge`, which GitHub cannot compute while the PR is `CONFLICTING` — no run is created in any state, not a failing or pending one. This presents identically to a slow queue from the outside (PR open, commit pushed, checks area empty), so "no run yet" and "no run ever" are indistinguishable without checking directly. Confirmed real and recurring, not hypothetical (`TCK-20260915-CI-TRIAGE-HAS-NO-ABSENT-RUN-BRANCH`): three separate PRs in one batch, two diagnosed only in passing and never recorded.
   - Before assuming a missing run is a delivery/webhook problem, check `gh pr view <N> --json mergeable,headRefOid` and the workflow's own trigger block (`on:` in the relevant `.github/workflows/*.yml`). `CONFLICTING` plus a `pull_request:`-only trigger for that branch fully explains a `total_count: 0` from `gh api repos/{owner}/{repo}/actions/runs?head_sha=<sha>` — nothing else needs investigating. `tools/delivery/pr_status.py` automates this exact check and returns the `ABSENT` verdict with the cause attached.
   - The fix is to resolve the conflict. **Never** respond to a missing run with a re-trigger commit, force-push, or branch recreation — each pushes into the same conflicted state, produces no run again, and destroys the evidence (commit history, prior push timestamps) that would have shown the real cause, without touching it.
   - To rule out "the push simply never arrived" before concluding the run is genuinely absent: `git ls-remote origin <branch>` and compare its reported SHA against the PR's own `headRefOid` — a cheap, read-only disambiguator between "push didn't land" and "push landed, no run was ever going to be created for it."
2. **Never conclude root cause from the job name or a guess.** Pull real logs (`gh api repos/{owner}/{repo}/actions/jobs/{id}/logs`) for every failing job. Do not assume it's a known local-sandbox quirk (e.g. bare `python3` lacking `pydantic`) without checking the actual CI log first — CI runs in a clean `astral-sh/setup-uv` + `uv sync --locked --no-install-project` environment and does not share the sandbox's gaps.
   - **If log fetching itself fails with a TLS/cert error** (`gh run view --log`, `gh api .../logs`, or a raw `curl` to the redirect target all fail the same way): check `echo | openssl s_client -connect <host>:443 -showcerts | grep issuer` (or `... | openssl x509 -noout -subject -issuer`). Two patterns have been seen. (1) A network filter block page (e.g. `O = Fortinet, CN = Fortiguard SDNS Blocked Page`) in place of the real host: raw log fetching is blocked at the sandbox's network layer for that host (`results-receiver.actions.githubusercontent.com`, `*.blob.core.windows.net`). (2) On u24desktop, `api.github.com` and the Actions hosts present certificates from a corporate intercepting CA (`DC=vn, DC=com, DC=tma, CN=tma-ADCA-CA`), with intermittent handshake timeouts and 502s: the host is reachable but flaky, and the same call often works on a retry. Either way it is not an SSL misconfiguration you can fix. Do not keep retrying variations of the same fetch. Instead: (a) try `gh api repos/{owner}/{repo}/check-runs/{job_id}/annotations` first — sometimes enough on its own; (b) reproduce the failing job locally by running the exact same command from the relevant `.github/workflows/*.yml` job block (e.g. `pytest tests/api tests/cli tests/tools ... -m "not slow and not extra_slow"`) — this is usually more actionable than the raw log anyway. A local repro will include environment-only noise (e.g. live-server tests failing for lack of a running server) that the real CI runner doesn't hit — cross-check any suspicious failure by fetching the job list (`gh run list --workflow=test.yml --json databaseId,conclusion`) for the last known-green run on the base branch and confirming that job passed there, before treating a locally-reproduced failure as real.
   - **Predict GitHub's mergeability with a text merge, never with the registry driver that keeps our side.** `git merge-tree --write-tree origin/main HEAD` reports what GitHub will see. A local merge or merge-tree that runs the registry driver (`merge.registry-regen.driver true`, which keeps our side) reads clean and proves nothing, because GitHub never runs that driver (shown on #589: clean locally, `CONFLICTING` on GitHub). What each tool runs: `tools/delivery/merge_ready.py` and `tools/delivery/verify_record.py` predict GitHub's merge with a text merge of `docs/REGISTRY.yaml` (`merge.registry-regen.driver=git merge-file %A %O %B`), as GitHub does. The prediction can still be wrong: local git follows a ticket that main edited in `todos/` and the branch moved to `done/`, and merges it clean, while GitHub reports a conflict (#1338). `merge_ready.py` therefore also reads GitHub's own `mergeable` (`github-mergeable`) and is not READY unless it is `MERGEABLE`. `tools/delivery/resync_main.sh` has no registry step: it merges `origin/main` and any conflict aborts the resync, naming the file, with the modify/delete recipe for `docs/REGISTRY.yaml` in its message. The `-c merge.registry-regen.driver=...` flag in `merge_ready.py` and `verify_record.py` is now inert (`.gitattributes` has no `registry-regen` line) and is kept only for branches cut before the landing. A branch cut before the registry was untracked meets one modify/delete conflict on `docs/REGISTRY.yaml` at its first merge of main: `git rm --cached docs/REGISTRY.yaml`, `git commit --no-edit`, push. There is no registry conflict otherwise.
   - **Step-level conclusions stay readable even when raw logs are unreachable** (`gh api repos/{owner}/{repo}/actions/jobs/{job_id} --jq '.steps[]'`): each step's own name and `conclusion` (`success`/`failure`/`skipped`) is metadata, not a log, so it is never subject to the TLS block above. This alone can localize a failure — e.g. "`Build: success`, `Configure Pages: failure`, everything after skipped" identifies the exact failing stage with zero log access, and is why a job that runs many test paths in one combined step (e.g. `unit-infra` before `TCK-20260916-CI-PER-DIRECTORY-STEPS-FOR-BLOCKED-LOGS` split it) is much harder to diagnose blind than one split into a step per directory with `if: always()` on each — a diagnostic technique confirmed twice in this repo on 2026-09-16 before any test file was touched. `tools/delivery/pr_status.py`'s `FAILING` verdict fetches exactly this metadata for every failing job automatically, without ever reading a log body.
   - **A partial log fetch is not evidence that log fetching works.** The TLS block above is per-job-blob-shard and unpredictable, not all-or-nothing: a fetch across several jobs in one run can silently return logs for some and omit exactly the ones that failed, reading as a successful fetch rather than a blocked one. Confirm every job you actually needed a log for came back — an empty or missing result for one specific job, sitting among several that returned real content, is not "fetching is broken," it is that job's own log being blocked while its siblings' were not.
3. **Classify each failure before acting.** The evidence record, failure classes and prohibitions live in `docs/testing/regression_policy.md` §13; use those. The CI-specific cases:
   - **A real regression caused by this session's own changes** → file a `hotfix`-tier ticket and run it through the full pipeline (Scope → Implement → Test → Parity → Verify → Finalize), same as any other hotfix.
   - **Matches a category `docs/testing/regression_policy.md` already documents as environment-dependent/flaky** (e.g. live-server subprocess tests) → do not code-fix it; report it as environment noise, let it re-run, and don't touch the test.
   - **A hardcoded test baseline that this session's own legitimate change caused to drift** (matching an existing documented drift pattern, e.g. `tests/tools/test_parity_index_baseline.py`'s `missing_test_path_count`) → same as the first case: a small hotfix ticket updating the baseline with fresh evidence, never a silent edit outside a ticket.
4. **Never edit a test's assertion or a gate's logic just to make CI pass without one of the paths above** — this is the same Gate Integrity rule (`.claude/skills/implement-ticket/SKILL.md`) applied to CI as the outermost gate, not just the local pipeline's own gates.
5. Report the real CI status and the triage conclusion. Don't report a fix as done until CI is confirmed green (or explicitly still-pending, reported as such) — a local test pass is not the same claim as a green CI run. Once the triage conclusion is recorded, evaluate the reset boundary per `docs/guides/agent_session_reset_boundaries.md`.

### Action pin rule (owner decision, 2026-10-19)

Every workflow pins each `uses:` by its full 40-character commit SHA with a `# vX.Y.Z` comment, GitHub-owned actions included; Dependabot `github-actions` (grouped, monthly) keeps the pins current, and each owner converts its own workflow files.

The "Semgrep OSS" and code-health code-scanning check runs are advisory: their failure threshold is None (a repo setting the owner keeps), so a red result there is not a CI failure to triage. Suppress a Semgrep finding in the code with `# nosemgrep: <rule id>` plus a reason, never with a Security-tab dismissal; `security-scan.yml` drops in-source-suppressed results from the SARIF it uploads, because code scanning would otherwise still raise them as alerts.

### PR Lifecycle (from the planner-checked push to the merge)

The steps above cover diagnosing a failure; this covers the surrounding push→PR→merge→sync cadence itself, since it isn't a `Workflow` and has no other home.

**Who may push** (owner decision, #1093 8055495132, corrected on force pushes by #1093 8055557865; both hosts). A seat
pushes its own feature branch and opens its PR without asking the owner, once its planner has checked the exact commit.
Other pages cite this paragraph.

- **What the planner checks,** on the full sha: it holds the right content, the related tests were run, and it holds no
  secrets or private data, because the repository is public. Private data includes the owner's words from the owner log,
  costs and quota figures ([cross-session messages](cross_session_messages.md), "Acting on a user approval"). The seat
  pushes that sha and nothing newer.
- **Fix commits on an open PR** follow the same rule: each new commit is checked before it is pushed.
- **A force push on the seat's own feature branch** follows it too: the planner checks the new commit first, and the push
  uses `--force-with-lease`. Never on `main`, never on another seat's branch. A review of the replaced commits no longer
  counts. A missing CI run is never a reason for one ("CI Failure Triage", step 1).
- **Still the owner's:** every merge outside the no-game-code rule ("Who merges"), any push to `main`, and deleting a
  remote branch.
- **A push that a permission check refuses stays refused:** send the planner and the host lead one line, then stop. Never
  route around it (#1093 7933612626).

**PR size (owner rule, 2026-11-07).** Every PR delivers complete work and closes at least one completed ticket. Ticket
filings and seat-ticket notes ride in the next implementation PR on that track, never in a PR of their
own. The reason is to cut CI and check effort. Exceptions, and only these: Dependabot PRs, and the handover-transit export (step 2a). Week-close and
retro batches are not exceptions: they get a ticket of their own, or ride in the next agent-working implementation PR.
`pr_render.py` keeps its ticketless path for the two exceptions and warns on stderr when it is used; nothing blocks.

**PR size for RPG game code** (rpg-private#2 8274372529; the criteria are rpg-planner's reading). A delivery is a closed piece
of logic, sized by judgement and not by a number of tickets, with one commit per ticket.
- **Closed:** one plan, one shared core, one sentence says what it does in play, and the game is better even if nothing
  follows.
- **Too small:** it only makes sense with the next one, or it edits the same lines.
- **Too big:** it has two cores, a fault could not be traced to one part, or one reviewer cannot hold it and one full check
  cannot prove it. Each worker step still fits one run.
- **Alone:** urgent repairs, groundwork that several others build on, and what may have to be taken back by itself.

The evidence before a merge stays as in #1093 8024911069. A full-world comparison before the merge is allowed for the bundle
on how a creature strikes only (rpg-private#2 8272353023).

**Decisions named on role cards (TCK-20261114-ROLE-CARD-DECISION-CITATION-INDEX).** A PR that accepts or amends an ADR or other recorded decision lists the role cards it affects in its body and updates them in the same change. Take the list from `python3 -m tools.sessions.card_citation_check` (report-only, always exit 0): it names each card source that cites a decision this doc amends without citing this doc, with the seat ids to relaunch. The amending doc states what it amends in an optional frontmatter key `amends: [path#heading-slug, ...]` and gets an entry in `registries/session_decisions.yaml`; a card lists the names it uses under `## Cites`. `generate_agents --check` prints one advisory line when the check finds anything, and nothing otherwise. After the merge, lead relaunches or clears the named seats (`docs/guides/agent_session_reset_boundaries.md`, "After a card-changing merge").

**SimQ coverage (owner decisions, #1093 7608097334, 8110827018 and 8111058491).** A PR whose diff touches `src/` names in `## SimQ coverage` the event it records for its new logic, then what SimQ still cannot see and, for each piece, whether it is worth measuring; or it says that the PR adds no new logic, and why. New logic worth measuring gets its event in the same PR, from the seat or worker that builds it: one event per change, not one per body per tick. If a score is wanted, a common-sense weight is enough, without tuning, a calibration run or new reference scores. A score that then falls badly with no clear cause is flagged in one line, and work moves on. "None, on purpose" is no longer an answer: the lint reports it as a warning and does not fail. No measurement run is needed for this section. `pr_render.py` writes `n/a: no src/ change` without `src/` and an UNFILLED placeholder with it; `pr_body_lint.py` reads the PR's changed files (`gh api .../pulls/N/files` in `pr-body-lint.yml`) and fails a template-shaped body of a `src/` PR whose section is absent, empty, still the placeholder, or still the `n/a: no src/ change` text from a body rendered before the branch's first `src/` commit; a PR with no `src/` path passes whatever the section says, and an unreadable file list warns and passes. An open `src/` PR made before this landed fails the lint on its next push until its body is re-rendered. The fresh-eyes reviewer judges whether what is written is right.

**Watch line (#1093 8039611449; optional, blocks nothing).** A PR that changes game behaviour can add to `## Review notes`, as a plain line (the bracket part is optional):
`Watch: <what a full world should show>. Wrong if: <what would be wrong> [count=<event>; wrong=<event>]`
The event after `wrong=` must be one that should never happen; otherwise leave the bracket out.

**Ride-along (owner rule, 2026-11-11, #715 6793205403).** Small no-code changes ride in the next PR on their track instead of a PR of their own: doc wording, monitoring week close-outs and re-closes, and glossary, registry or summary text. Each still closes its own ticket. A PR stands alone only when it changes `src/` behaviour, carries evidence (a measurement or proof run the PR is for), unblocks a seat that is waiting on it, or is the only open PR on its track. Why: every merge costs a full CI run, an owner merge, and a REGISTRY resync for every other open PR.

**At most one standalone no-code PR per track per day** (lead, 12-18, a speed-up under #1093 7836193209). This covers
ticket filings, wording and small `tests/architecture` hotfixes. A second one the same day rides the track's next PR,
unless it unblocks a waiting seat; in that case its Review notes say `Standalone: <reason>`. A report-only line in the
post-close check flags it (TCK-20261218-PR-BATCHING-REPORT-CHECK): the close-check job reports a no-code PR when another no-code PR on its track merged in the last 24 h (the track is the branch prefix, else the one owning domain). It never blocks.

**A step that changes no behaviour comes first**: a move, a rename or a new seam that gives the old answers is committed
before the step that changes behaviour. Whether it is also a PR of its own follows "PR size for RPG game code".

**Draft until reviewed; one full run at ready** (lead, 12-18, #1093 7836193209). Open a PR as a draft and keep it a draft until its
review is recorded. Push review fixes to the draft, then mark it ready once. The heavy simulation lanes skip draft PRs (the Tools, static, type and code-health lanes still run, so tooling tickets keep testing on CI as draft PRs, owner #1093 7678196033)
(TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS), so marking it ready starts the one full run. A red run gets
one fix push. A PR that changes no game code (every path on the `tools/test_architecture/ci_no_code_skip.py` allowlist)
skips the same lanes on every push: unit core/world and gameplay, integration, API/CLI/engine/logging, simulation quality,
perf/cert/arena, scenario and migration; unit infra/observability runs only its docs, tools and pinned doc-reading tests.

**Weigh the fix (owner rule, 2026-11-07, widened the same day; issue #715 comments 6697776913 and 6698958617).** Before spending time on any fix, in any domain, weigh whether it is worth it, and prefer the
simpler fix when it is enough. Some fixes cannot be avoided (determinism, conservation, a hard rule the owner set), and those
are done properly. Others may be better as a smaller fix, a named known gap, or a follow-up. The planner states the choice and
the reason when scoping: the cost, including measurement and evidence runs, and what the simpler option leaves out. It escalates to the owner only when the simpler
option changes a rule the owner set.

1. **Before staging/committing**: always run `git status`/`git log` first — this repo's working directory can be shared by more than one concurrent session (see `CLAUDE.md`'s Hard Rules), so check for in-flight files that belong to another ticket before touching them.
2. **Commit** per ticket, referencing its ID (see `## Commit Contract` above). Stage `agent-working/agent-monitoring/` in every commit, including any small trailing update the monitoring tools auto-write after the main commit — commit that separately rather than leaving it unstaged.
2a. **Handover-transit bundle: not part of a ticket batch.** Export it only before a machine move, in its own commit or PR
   (one of the two exceptions to the PR-size rule above), never inside a ticket batch. The repo is public, so an export publishes every handover note, open draft and memory file; see
   `docs/guides/agent_session_reset_boundaries.md` ("Moving sessions between machines"), the only place that prescribes it.
2b. **Run the CI lanes your diff touches, before the push** (`TCK-20261014-PRE-PUSH-CI-LANE-PARITY`): `python3 -m tools.delivery.ci_lanes`
   lists them (`--run` runs them and exits non-zero on a failing lane). It reads `.github/workflows/test.yml`, so there is no
   copied lane list: path-filtered lanes (perf-cert-arena, migration-lanes, scenario-lane, frontend, dashboard-frontend, docker-build) are evaluated
   from the `changed-files` regexes, and every unfiltered lane is reported as running on any diff (never "not affected"), with a
   *hint* where a changed file sits under its pytest paths. Changed files are `git diff --name-only origin/main...HEAD`
   (committed only; uncommitted paths are warned about), a failed diff or evaluation reports `runs (fail-open)` as CI does, and
   `slow-regression*.yml` lanes are listed as not on PR. It models a `pull_request` against `main`; `resync-gate` is assumed
   not to skip. The pre-push hook's check D names the touched lanes and this command; it is advisory, never runs tests and never
   blocks. `tests/tools/test_delivery_ci_lanes.py` fails if `test.yml` gains a regex variable, output or pytest step the
   resolver cannot map. Scoping which tests to run inside a lane stays test-scoper's job.
   The hook checks what the command pushes (the folder from `cd` or `git -C`, the ref from the refspec), not the session's own
   folder (`TCK-20261116-PRE-PUSH-ADVISORY-CHECKS-THE-PUSH-TARGET`, `tools/delivery/push_target.py`). When it cannot tell, it says
   so in one line and does not check the pushed branch; when the pushed ref is not checked out there, checks D and H are left out.
   Check G (`TCK-20261113-PRE-PUSH-CHECKS-HAND-EDITED-PARITY-LEDGER-SHARDS`) runs only when the branch diff touches
   `docs/parity_ledger/*.yaml`: each such shard as pushed must parse into a list of mappings with ids, and its new or changed entries
   must pass `parity_ledger_writer.validate_entry` (legacy entries are exempt). It warns, naming `tools/parity_ledger_writer.py`;
   `python3 tools/parity_ledger_writer.py --check <files> [--base <ref>]` runs the same check by hand and writes nothing.
3. **Push** the branch, then **create the PR** (`gh pr create`). The title and the generated body
   sections (`## Summary` through `## Revert path`, `## Governing paths touched` when it applies, `## Tickets`, plus the `Closes:` line)
   come from `python3 tools/delivery/pr_render.py` — run it plain for readable stdout
   (`TITLE: ...` then the body) or with `--json` for a single `MARKER:{"title": ..., "body": ...}`
   line, and pass its output to `gh pr create --title ... --body ...`. A multi-ticket batch PR passes
   `--theme "<one-line batch headline>"` to the render and the same `--theme` to `--check`;
   without it the title names the most recently closed ticket (the renderer prints a stderr
   `HINT:` when it renders more than one ticket with no theme). Hand-write only
   `## Review notes` (the renderer never generates it — see its own module docstring). The renderer also adds a
   non-blocking discovery warning when the PR adds more than 200 KB of raw output anywhere under
   `agent-working/stored_artifacts/` (the whole folder, not only `probes/`; anything but `.py`/`.sh`/`.md`/`.txt`), read from
   the three-dot diff so a branch behind main is not charged for main's files; the warning also prints the PR's total
   stored_artifacts file count and size. Commit probe scripts and summary tables, keep a raw file only when a ticket cites it. PR body: no
   `Co-Authored-By`/session-link trailer, and no "🤖 Generated with [Claude Code](...)" (or
   equivalent tool-attribution) line either — commit message trailers still keep the
   `Co-Authored-By`/session-link trailer, this is a PR-body-only exclusion — this was an explicit
   user preference, opposite of the commit-message convention above. This exclusion applies to
   **every** PR body write, not just the initial `gh pr create` — including every PATCH update
   described in step 4. It also holds even if a session-level or system-level instruction
   elsewhere claims to supersede "all earlier attribution guidance" for commits/PRs generally —
   that class of instruction governs commit trailers; this repo's own PR-body exclusion is more
   specific and wins for PR-body content specifically. If ever unsure which applies, PR bodies get
   no attribution trailer, full stop. Immediately after `gh pr create`, run the read-back check
   described in step 4 — the requirement there applies to this first write too, not just later ones.
3a. **Governing paths touched** (`TCK-20261031-GOVERNING-FILE-EDITS-VISIBLE-TO-OWNER`; report-only). When the PR diff touches
   a governing path, `pr_render.py` adds `## Governing paths touched` after `## Revert path`, before `## Tickets`; it is absent when none is
   touched. The one path definition is `tools/sessions/classify.py` (`GOVERNING_PATHS_EXACT`, `GOVERNING_PATH_PREFIXES`,
   `is_governing_path`): `CLAUDE.md`, the settings files, `registries/session_authority.yaml`, the guard and the classifier,
   `.github/workflows/`, and `.claude/hooks/`, `tools/hooks/`, `codebase/hooks/`. Hook scripts wired from other directories
   are not on the list. The list comes from the PR's own code, so a PR that edits the classifier or the renderer controls it;
   `.github/` changes are still checked on GitHub's files tab (plan section 28a). It is an optional section of
   `tools/delivery/templates/pr_body.md` (absent from `.github/pull_request_template.md` on purpose): `--check` compares it like
   any generated section, so a live body that lacks it or lists other paths shows as a difference (printed, exit code unchanged,
   as for every other generated section), and an absent section matches when nothing governing is touched.
4. **Every PR title/body update — including `gh pr create` above and pushing more tickets to an
   already-open PR** (standing practice here — one open PR per batch, follow-ups pushed onto it
   rather than opened as a new PR) — **uses `gh api -X PATCH` and is followed by a read-back
   check, no exceptions:**
   - **Update command**: `gh api repos/{owner}/{repo}/pulls/<N> --method PATCH -F body=@<file> -f
     title=<title>`. This is the **only** documented way to update a PR's title or body in this
     repo — `gh pr edit` is a confirmed silent no-op here: on the local `gh` version this was
     found on (2.45.0), `gh pr edit --title ... --body-file ...` prints only the unrelated
     "Projects (classic) is being deprecated ... (repository.pullRequest.projectCards)" GraphQL
     message and leaves the PR body/title completely unchanged, with no error and no non-zero
     exit code — it looks like an ordinary warning, so a session using it can believe the write
     succeeded when it did not. Do not use `gh pr edit` for a body or title update, ever, even as
     a first attempt.
   - **Read-back check, required after every write above (including the initial `gh pr create`)**:
     `python3 tools/delivery/pr_render.py --check --pr <N>`. It prints `matches: True`/`False`,
     and on a mismatch names the differing pieces (`title differs: live=... rendered=...`,
     `generated sections differ: [...]`) — it never exits non-zero for a real difference, only for
     a genuine internal error, so check the printed `matches` value, not the exit code. It also
     reports an attribution trailer (`attribution trailer found: <line>`, `attribution_found` in `--json`) and
     forces `matches: False`; the patterns live in `tools/delivery/pr_body_lint.py`, and the
     `PR body lint` workflow (`.github/workflows/pr-body-lint.yml`) fails a PR on the same hit. Treat
     `matches: False` as the write having failed — re-render (plain or `--json`, same as step 3)
     and PATCH again, then re-check. Missing this step is exactly how PR #252 merged with a title
     reading "(1 ticket)" while its squash commit actually closed two, and how the `gh pr edit`
     no-op above was first caught.
   Every PATCH here edits a PR that is already open: same no-attribution rule as step 3, and nobody
   is asked again.
5. **Monitor CI** per the Triage steps above until every check is green or a failure is triaged and fixed.
6. Report the PR link and CI status back to the user — landing the PR (merge) is their call, not something to do automatically once CI is green.
6a. **Why `gh pr merge` refuses, and why the usual check misleads.** `main` is protected by a repository
   ruleset named `protect_branches` (id 14220945) whose `update` rule has an admin-only bypass, not by
   classic branch protection. Two consequences:
   - `gh api repos/{owner}/{repo}/branches/main/protection` returns 404. That 404 does not mean `main`
     is unprotected; read `gh api repos/{owner}/{repo}/rulesets/14220945` instead.
   - `gh pr merge` is refused for any actor without the bypass, even with every check green. An agent
     that gets this refusal reports it and hands the merge back to the user. It does not retry with
     `--admin` or route around it.
7. **After the user reports a merge**: `git checkout main && git pull` to sync. If local `main` is already ahead of `origin/main` by a commit you didn't make, that's another concurrent session's unpushed local work — leave it alone, don't push it for them and don't rebase/reset over it. Once synced with nothing in flight, evaluate the reset boundary per `docs/guides/agent_session_reset_boundaries.md` — a merged batch is the most common HARD boundary.
8. **This repo's PRs land as squash merges** — GitHub creates one new commit on `main` whose parent is `main`'s prior tip, not a merge of your branch's own commit history. Your branch's individual commits (and any local merge commit you made into it) are never ancestors of `main` after this, even though their *content* is fully present. **If you push further commits to the same branch after its PR has merged, those commits have no path to `main`** — a plain `git log origin/main..HEAD` or a naive re-open of the same PR will look like it's re-submitting the entire original diff, because ancestor-based diffing can't see the content is already there. The tell is a suspiciously large `git diff origin/main...HEAD` (three-dot, ancestor-based) right after a merge you know landed cleanly — confirm with `git diff origin/main HEAD` (plain two-ref, content-based) instead, which will show only the real new changes. Fix: merge `origin/main` into the branch again (resolving any "add/add" conflicts this ancestor-loss can spuriously create — check whether the `origin/main` side of such a conflict is genuinely new content or empty/stale before assuming a real concurrent edit), then open a **new** PR rather than trying to reuse or reopen the merged one. **A second symptom of the same root cause, visible even when you get the merge right**: a PR opened from that same already-squashed branch (even after a correct `origin/main` merge) shows GitHub's *own* commit count as the branch's full original history — dozens of commits against what might be a handful of real new files — because GitHub still can't recognize the squashed commit as an ancestor. The diff itself is correct (git compares trees, so already-landed content contributes nothing), but the commit list is genuinely misleading to a reviewer. The visible warning sign (an inflated commit count on an otherwise-small PR) and the invisible one (stranded commits with no path to `main`) are the same underlying cause — recognize either, and treat it the same way: **a squash-merged branch is finished.** Never push further work to it, not even after resyncing it with `origin/main`. Cut a fresh branch off `origin/main` for the next piece of work and copy or cherry-pick just the new commits onto it (`git checkout <old-branch> -- <changed paths>` on the new branch is usually simplest when the new work is a handful of files), so the resulting PR's commit count actually matches its diff.

### Docs as the review source (owner-approved plan, 2026-11-08)

Design source: `agent-working/lead/docs_as_review_source_plan.md` (rev 3.2), P1, P3 and P5. The verification fields, the drift report
and the review rules that use them are at the end of this section.

**Docs step on a hand-orchestrated close.** The pipeline has a Document-Update phase; a hand close has none, so it does this
before closing: run `python3 tools/gate_checks/docs_search.py --changed-file <code path> ... --base-ref <start sha>` on the
ticket's real diff (code paths only, not `docs/` or `agent-working/`), then
- update each `required` doc that states the changed fact, and each `candidate` that restates it, or note the ones you skipped
  and why in the ticket's Implementation Notes;
- leave `excluded` docs alone (archive, audits, REGISTRY, historical or superseded plans, review and report records); a closed plan is
  `status: historical` with a `Landed:` line and is never edited for drift (`docs/guidelines/frontmatter_schema.md`, "Closed plans");
- read `comment_hits`: a comment or docstring that states the changed invariant, lifecycle, concurrency or recovery behaviour
  changes with the code;
- or spawn doc-updater with the same command, which is what the pipeline does.
The search and its classes are defined once in `tools/gate_checks/docs_search.py`; doc-updater's rules for candidates are in
`.claude/agents/doc-updater.md` ("Satellite step").

**No line numbers in durable docs.** Name the mechanism id or the code symbol, never a line number; where code lives is held by
`implemented_by` in the mechanism registry. Records (dated reports, results, the behaviour-change log) keep theirs.
`python3 tools/gate_checks/doc_line_references.py --base origin/main` lists what a change adds; report-only.

**Known defects and limits (P3).** When an audit or a ticket finds a behaviour defect, the same change adds a line to the
subsystem's limits section, or to `docs/engine/known_limitations.md`, citing the defect ticket. When the fix lands, the fix PR moves
the line into the ticket's completion summary; the limits section keeps a one-line "fixed in <ticket>" pointer only if the
limit was published, for example in a release note.

**Review rules (P5, the ones that do not depend on the verification fields).**
- **Start from documents.** A feature, design or architecture review starts from the canonical docs. It reads code selectively
  when the evidence is insufficient, dependencies have changed, or risk requires an independent check. Freshness of a doc is not
  evidence that the code is correct.
- **Scope.** A review report says whether it was a docs-and-governance audit or an implementation audit. A docs-only audit never
  claims the code is correct.
- **Pin.** Every audit names the commit it read and reads files at that commit (`git show <sha>:path`, or a worktree at the pin).
  A branch behind `origin/main` is a valid subject when the review is about that branch. The rule bans only an unpinned read of a
  stale working tree presented as if it described current main; the session-start behind-origin warning stays.
- **Fix in the same PR.** A wrong explanatory doc found during review is fixed in the PR that found it. A wrong normative doc
  (world rules, Mechanics Bible, engine and architecture contracts) goes to its rule owner as a defect ticket, or as an
  `intentional_divergences.md` entry if the owner accepts the code's behaviour; nobody edits it to match the code.

**Evidence fields and the drift report (P1).** A behaviour doc may carry `evidence_paths` (files), `verified_by` (ticket or PR),
`verified_at` (the code SHA that was read) and `reviewed_by` (triaged, no staleness found); shapes are in
`docs/guidelines/frontmatter_schema.md`. A doc gets `verified_by` only when someone checked every behaviour claim in it against its
evidence at that revision, and a ticket records what was read and any exclusions; fixing one line, or reading the code for another
purpose, does not verify it. When the evidence is insufficient the fields stay unset and the doc stays unverified. No state is stored
besides these fields.
- `python3 tools/gate_checks/doc_drift.py [--ref <ref>] [--doc <path>]` lists each doc as `needs-re-verify`, `verified_by`,
  `reviewed_by` or `unverified`. It reads the pinned commit (printed first) and writes nothing. The baseline is the last commit that
  changed the doc's `verified_by:` line, found from git, so it survives a squash merge; the rules for what counts as drift (evidence
  changed, deleted or renamed, or the doc's own text changed since) are stated once in the module docstring.
- It is advisory and never blocks. It runs at a pipeline Finalize (a `log` line in `implement-ticket.js`), in the weekly close
  (`make agent-monitoring-close-week` prints the summary after the fold and its exit status is unchanged), and **at a hand close**:
  run `python3 tools/gate_checks/doc_drift.py --start-sha <start sha> --format advisory` after the docs step and re-verify, or note in
  the ticket why not, each doc it names.
- To re-verify: read the changed evidence files and the changed doc text, correct the doc, then set new `verified_by` and
  `verified_at`. A doc with no drift keeps its baseline, but that only means it has not changed, not that it is correct.
- `python3 tools/gate_checks/doc_drift.py --mode detect --ref <pin>` is the pilot detection mode (stale-doc signals for docs with no
  evidence fields). Every signal means "possibly stale", never "wrong"; the pilot's measured results are in
  `agent-working/stored_artifacts/`.

**Review rules that use the fields (P5).**
- **When code is read.** A review reads code when the claim's evidence is missing (no `verified_by`), when it is invalidated (the
  drift report says `needs-re-verify`), when it is insufficient (no test exercises the claim; a test covers only a narrow case, such
  as a restore test at seed 0; or, for a critical invariant, the only test was written in the same change as the code), when no doc
  answers the question, or when the claim is picked for an independent spot check.
- **Critical invariants need evidence, not a re-read every time.** Determinism, conservation, persistence and restore, concurrency
  and message acknowledgement need a verified doc plus an independent test of the claim. A weekly audit does not re-read their code
  unless one of the triggers above applies.
- **A doc shown as verified is verified.** Only `verified_by` is shown as verified; `reviewed_by` is shown as reviewed, and the topic
  map does not count it.
