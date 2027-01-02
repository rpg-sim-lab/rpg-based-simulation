---
status: active
layer: observability
authority: P1
audience: developer
tags: [agent-monitoring, observability]
---

# Agent Monitoring

Observability layer for the Claude Code AI agent workflow. Tracks workflow runs and per-agent actions for weekly retrospectives.

**Scope:** Claude Code agents only (implement-ticket workflow, etc.). Not the RPG simulation engine's Grafana/Loki/Prometheus stack. Only the 4 ticket-delivery-pipeline workflows instrument this system — `create-tickets.js`, `implement-ticket.js`, `implement-epic.js`, `simq-audit.js`; the 7 simulation-lab workflows (`compact-simulation-result.js`, `generate-simulation-setup.js`, `investigate-simulation-result.js`, `prepare-simulation-execution.js`, `propose-simulation-enhancements.js`, `register-simulation-result.js`, `update-knowledge-store.js`) deliberately don't — they run the simulation-research lifecycle, not the agent-orchestration delivery pipeline this system measures.

## What It Captures

- Which workflow ran and what its outcome was (`runs.jsonl`)
- Which agents were called, in which phase, and what each did in one sentence (`events.jsonl`)
- Every individual tool call during a session: tool name, input summary, status, duration (`agent-working/agent-monitoring/data/YYYY-Www/tools.jsonl`, one per-week folder alongside `runs`/`events`)
- Per-agent tool call counts derived from `tools.jsonl`, stored as `tool_call_count` on each event
- A monotonic cost-proxy score per agent event, derived from `tools.jsonl` (Bash duration + Agent spawn count + edit-tool call count), stored as `cost_proxy_score` — an explicit proxy, not real token/dollar cost (see schema.md)
- Weekly retro reports derived from the above

## What It Does NOT Capture

- **Token counts** — the workflow `agent()` call returns the agent's output content only; the underlying API usage (`input_tokens`, `output_tokens`) is consumed by the Claude Code runtime and never forwarded to the workflow script. There is no workaround short of a platform change from Anthropic.
- Agent internal reasoning or chain-of-thought
- Simulation engine telemetry

**2026-07-19 — `cost_proxy_score` calibration finding.** The platform-blocked gap above was
reconfirmed independently against this machine's own local session transcripts (33 files, 26,911
assistant turns with a real `usage` block — `isSidechain` is `false` on every one of them, meaning
zero subagent-turn transcripts exist locally either). A regression fit at the correct grain (one
turn's tokens against that same turn's own tool calls) found no usable signal (R²≈0.0000); a fit at
session-aggregate grain found a strong but domain-mismatched signal (R²=0.93, `edit_count` the
dominant single predictor at r=0.91) — not adopted, since it measures the orchestrator's whole
session, not the per-subagent/per-phase footprint `compute_cost_proxy_score()` actually scores.
Net: `edit_count` is a weak, unconfirmed prior for `W_EDIT` being under-weighted relative to
`W_AGENT` in the shipped formula — not adopted as a weight change. Recalibration remains blocked on
better ground-truth data at the right grain, not on missing investigation. Full evidence trail:
`experiments/cost_proxy_calibration/RESULTS.md`.

**`tools/agent-monitoring/weight_sensitivity_check.py`** (promoted from the experiment above by
`TCK-20260719-WEIGHT-SENSITIVITY-PROMOTE`) is the **required check before ever proposing a
`cost_proxy.py` weight change** — it recomputes `cost_proxy_score` for every real `(run_id, seq)`
group under two weight sets and compares the resulting spend-by-phase/spend-by-agent rank order,
so a candidate reweighting's real impact is measured before it ships, not discovered after. See
`make agent-monitoring-weight-check` below.

## Measurement Watchlist

A row here records a one-time measurement commitment: a metric, its baseline value pinned to a real
ref/SHA, and the condition under which it becomes fair to check again. **Once a row's "Check when"
condition is met and a verdict is recorded, the row is deleted** — this table is never a permanent
record of an already-answered question (that is what left the removed Knowledge Gateway MCP section
below in place for a whole extra ticket to clean up). A durable, standing tool that gets rerun
indefinitely (the sections after this one) does not belong here at all.

| Ticket | What landed | Metric | Baseline (ref) | Check when | Verdict |
|---|---|---|---|---|---|
| `TCK-20260924-DELIVERY-COST-MEASUREMENT` | `gh`-calls-per-PR delivery-cost measurement tool (`tools/delivery/delivery_cost_measurement.py`) | `gh_calls_per_pr` | 16.04 @ `0e0ff8f2172634226b1e8a04338fec8b5972a2c6` (W30–W39, `origin/main`, pre-epic) | After several PRs have been delivered through this epic's own delivery tooling (`gh pr create` via `pr_render.py`, CI polling via `pr_status.py`) in ordinary day-to-day use — **not** from this implementation batch's own corpus, whose `gh`/git traffic reflects building the tooling, not using it, for the identical reason the "before" baseline itself recorded no "after" | _(pending — 2026-09-30 check: W40 @ `833b60306` = 6.0 gh calls/PR over only 3 PRs, vs 16.04 baseline; too few PRs and partly tooling-building to call a verdict, recheck after ~10 ordinary PRs; 2026-10-06 check: W40–W41 @ `9299891a9` = 11.3 gh calls/PR but only 3 `gh pr create` seen of 109 PRs merged, because the tool only sees committed tools shards; still not checkable, recheck after tools-shard coverage is fixed by TCK-20261006-HAND-CLOSURE-COST-ATTRIBUTION — see RETRO-2026-W41 Notes; 2026-10-20 check: W42–W43 @ `c35648e75` = 195 gh calls but 2 `gh pr create` (97.5/PR, a coverage artefact), still not checkable, recheck after TCK-20261016-TOOLS-HOOK-LOADED-AND-LATE-ROWS-FLUSH — see RETRO-2026-W43 Notes); 2026-11-10 check: W44–W46 @ `cefa99b07` = 0 gh calls, 0 `gh pr create` seen, against 91 subjects; still not checkable: since W42 no tools.jsonl row carries a run_id, so the tool sees none of them (RETRO-2026-W45 Notes, anomaly 1); 2026-11-10 correction @ `0ba4530fd`: the null-`run_id` cause above is wrong, `delivery_cost_measurement` never joins on `run_id`. `--ref` read 0 because `bash_command_mix.load_tools_rows_from_ref` read only a week's canonical `tools.jsonl`, and an unclosed week holds only `<branch>.tools.jsonl` files; fixed by TCK-20261110-DELIVERY-COST-REF-MODE-READS-NO-BRANCH-SHARDS. After the fix W44 gives 489 gh calls and 1 `gh pr create` from both the working tree and `--ref origin/main` (before it: 492 from the working tree, 0 from `--ref`). 492 drops to 489 through full-row de-duplication (43 duplicate rows, 3 of them gh), which also lowers the bash-command-mix report's W44 rows by 43, so it is not new data. Still not checkable: one `gh pr create` per week is a coverage artefact of hand closes; recheck with `--ref`_ |

## Baseline Metrics Snapshot (one-off)

`tools/agent-monitoring/retrieval_baseline_metrics.py` is a separate, one-off/periodic
read-only baseline-snapshot script (distinct from the recurring weekly retro above) that prints a
JSON report over the same `agent-working/agent-monitoring/data/YYYY-Www/{runs,events,tools}.jsonl` sources. Report sections:
`context_tokens`, `search_count`, `raw_investigation_count`, `duration`, `gate_outcome`,
`review_rework`, `legacy_schema_notes`. Every derived/proxy section states its own computation and
limits inline via a `derivation`/`disclosure`/`reason` field — never a silent number. See
`docs/parity_ledger/infrastructure.yaml`'s `INFRA-292` entry for exact source line-range
provenance of each section.

**2026-08-14 — `search_count`/`raw_investigation_count` now also feed the recurring cadence**
(`TCK-20260810-CONTEXT-TOOLING-EFFECTIVENESS-TRACKING`). `SEARCH_TOOL_NAMES`,
`build_search_count_section`, and `build_raw_investigation_count_section` were relocated into
`generate_retro.py` (this module now re-imports them) to resolve a circular-import constraint and
let `generate()` render a new `## Search & Investigation Effort` section plus per-week Search
Calls / Read Calls trend columns on `agent-working/agent-monitoring/retro/index.md` — see
`docs/guides/agent_monitoring.md`'s Report Sections table. This shares the underlying *numbers*
between the two tools; it does not merge the two *cadences* — `retrieval_baseline_metrics.py` still
never writes into `agent-working/agent-monitoring/retro/`, and remains the one-off JSON snapshot described above.

## Security Gate Firing Check

`tools/agent-monitoring/security_gate_firing_check.py` is a separate, read-only pass/fail check
(distinct from `compute_retro_metrics()`'s aggregate `tag_breakdown_skill` count above) that
classifies every `security`-tagged ticket into `missed` (a `DONE` run with no `Security-Review`
event ever recorded — the gate should have fired and didn't), `clean` (a `DONE` run with a
`Security-Review` event or `SECURITY_BLOCKED` status somewhere in its history), or `pending` (not
yet reached `DONE`, not evaluable). Exits `1` if `missed` is non-empty. Built by
`TCK-20260805-SECURITY-GATE-FIRING-MONITOR` after `TCK-20260731-GATE-BYPASS-HARDENING` proved that
a gate's code being structurally correct does not guarantee it fired on a real historical run.

## Skill Usage Metric

`tools/agent-monitoring/skill_usage_metric.py` is a separate, read-only per-skill invocation-count
tool (distinct from `compute_retro_metrics()`'s `tag_breakdown_skill` above, which counts
tag-driven gate hits, not raw invocations) that answers "how many times was each skill actually
invoked" by filtering `tools.jsonl` to `tool == 'Skill'` and extracting the skill name from
`input_summary` via regex (that field is a Python dict-repr string, not JSON — `json.loads()` on
it raises). Reports `per_skill`, `per_skill_per_run`, and an `unparseable` count for any record the
regex can't match. Built by `TCK-20260805-SKILL-USAGE-METRIC` after this session's own skill-usage
audit found this question previously required ad hoc regex against raw `tools.jsonl` every time.

**2026-08-15 — `build_skill_usage_section` now also feeds the recurring cadence**
(`TCK-20260810-SKILL-USAGE-RETRO-TRACKING`). `build_skill_usage_section` was relocated into
`generate_retro.py` (this module now re-imports it) to resolve the same circular-import constraint
as the `search_count`/`raw_investigation_count` precedent above. `generate()` now renders a
`## Skill Usage` section with two subsections of distinct scope: a period-scoped per-skill
invocation count (trended report-over-report via `agent-working/agent-monitoring/retro/index.md`'s new Skill
Invocations column) and an all-time, two-bucket zero-invocation flag
(`compute_zero_invocation_skill_flags` — `flagged_stale` for skills with a real `date_added` past
a 14-day grace period, `flagged_unknown_age` for skills with no recorded `date_added`, fail-open by
design so a skill like `backend-testing`'s real pre-`TCK-20260805-COMMUNITY-SKILL-SWAP-UNDISCLOSED`
state would have been correctly flaggable). The flag subsection is only computed/rendered when the
caller explicitly passes `all_tools` to `generate()` — never inferred from the period-scoped
`tools` argument, so ordinary `--week`/`--days` callers cannot accidentally trigger a real
`.claude/skills/` filesystem scan. Visibility only — no skill is auto-invoked or auto-deprecated
based on this flag.

## Advisory Lines Print Once Per Value

The PostToolUse advisories (disk headroom, week close, retro nudge, seat-note cap) go through
`tools/sessions/advisory_once.py` (`TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE`): a session sees each one once, and again
when its value changes (free whole GB; the close-week line's text (weeks and their shard counts); the count of runs; the note's length in 500-character
bands). Each print adds a `tools` shard row `tool: advisory:<name>`, `status: emitted`, with `advisory_value` (first 80
characters) and `suppressed_since_last`. Emitted plus suppressed counts come from those two; calls suppressed after a
session's last print are never written, and two parallel runs of one hook can lose a count. Blocking hooks do not go
through it.

## Startup Context Inventory

`python3 -B tools/agent-monitoring/startup_inventory.py --days 7` (report-only,
`TCK-20261220-CONTEXT-STARTUP-INVENTORY`) prints, per seat role, the median first-turn tokens, the startup bytes per
source marked `project`, `user` or `platform`, and the hook `additionalContext` injections per hook per day. Source
sizes are bytes, so an estimate (about 3-4 per token). Sub-agent transcripts and `/mnt/data2/rpg-wt-*` project
directories are not read.

## Skill List Report

`python3 tools/agent-monitoring/skill_list_report.py [--days 30]` (read-only,
`TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL`) answers a different question from the metric above: which entries
of a seat's skill list are used at all. It takes the newest initial `skill_listing` from this host's transcripts, gives
each entry its source and size in characters, counts uses per skill in three channels (`Skill` call, `/name` slash
command, and a `Workflow` call or other skill load) with the last date and the seats, and prints a disable proposal
grouped by source. A tag-routed project skill with no use is listed apart, not proposed. It changes no setting. Limits:
an agent that only reads a `SKILL.md` is not counted; transcripts older than the Claude Code retention are gone; a
skill used rarely (a weekly retro, a yearly audit) can show zero, so read `last use` across runs. Only names, dates,
seat titles and counts are printed, never transcript text.

## Done-Ticket Monitoring Coverage Audit

`tools/agent-monitoring/done_ticket_monitoring_coverage.py` is a separate, read-only audit
checking whether every ticket under `agent-working/tickets/done/` has at least one matching `run_id` record in
`runs.jsonl`. Reports `covered`/`missing`/`unparseable` ticket lists. Deliberately reads
`runs.jsonl` directly, never a derived index: this audit's whole purpose (catching a just-closed ticket with no
monitoring record) needs the newest rows. Built by
`TCK-20260805-DONE-TICKET-MONITORING-COVERAGE-AUDIT` after
`TCK-20260805-CODEX-EVENT-TRACE-GAP-INVESTIGATION` found 2 `DONE` tickets with zero monitoring
records. The full audit found 719 of 1,303 tickets missing coverage; the earliest real
`runs.jsonl` record is dated 2026-06-07 (the `TCK-20260607-MON-CAPTURE` ticket that built
agent-monitoring capture itself), so every ticket dated before that structurally cannot have a
record, and the 2026-08-05 investigation found the remainder converging toward a rollout-adoption
curve rather than a flat ongoing rate.

**Update (`TCK-20260903-HAND-ORCHESTRATED-TICKETS-MISSING-MONITORING-COVERAGE`, 2026-09-04):** a
follow-up re-run found the gap has **not** fully converged — 798 of 1,815 tickets are missing
coverage, and 30 of those are dated within the last ~3 days, well after the 2026-06-07 rollout
period. Root cause: any ticket closed by hand-orchestration (a session reading the ticket, editing
code, running tests, and moving the file to `agent-working/tickets/done/` without invoking the `Workflow` tool)
produces zero monitoring records, since only the formal `implement-ticket.js` pipeline auto-records
coverage. This is a real, ongoing pattern, not a shrinking historical tail. See "Recording
coverage for a hand-orchestrated closure" below for the fix. The 798 historical entries are **not**
backfilled — fabricating `runs.jsonl` records for work that happened without real monitoring
instrumentation would create data the real events never generated, which this project's Durable
State Rule forbids.

## Agent Tool-Usage Baseline

`tools/agent-monitoring/agent_tool_usage_baseline.py` is a separate, read-only per-agent
tool-usage audit answering "which tools does *this specific* registered agent actually invoke, how
often, and with what real (truncated) inputs" — the evidence base a future per-agent `tools:`
frontmatter least-privilege scoping ticket depends on. Reports one row per currently-registered
`.claude/agents/*.md` agent (live-globbed, never hardcoded) plus one `unattributed` row for every
null or non-matching `agent` value in `tools.jsonl` (documented pseudo-agent literals like
`finalizer`/`claude` and undocumented drift literals like `orchestrator` alike — distinguishing
legitimate-pseudo-agent from genuine drift within that bucket is out of this ticket's scope), each
with a per-(agent, tool-name) call count and a real, verbatim, explicitly `truncated: true`-labeled
example drawn from `input_summary`. Reuses `load_data_glob` rather than reimplementing a shard-glob
loader, and includes a sanity-check reconciliation (`total_rows_seen` vs. the summed table) in its
own output. Built by `TCK-20260904-AGENT-TOOL-USAGE-BASELINE`, which also found 6 of 16 registered
agents currently have zero real historical tool-call rows anywhere in the corpus
(`concern-investigator`, `mechanics-auditor`, `simulation-analyst`, `spec-document-reviewer`,
`world-debugger`, `world-render-reviewer`) — flagged as a gap for whoever next scopes that
frontmatter work, not resolved by this ticket.

`tools:` frontmatter scoping has since shipped in two waves on top of this baseline: Wave 1
(`TCK-20260904-AGENT-TOOLS-FRONTMATTER-WAVE`, 2026-09-05, 11 read-oriented agent roles) and Wave 2
(`TCK-20260911-AGENT-TOOLS-FRONTMATTER-WAVE-2`, `architecture-reviewer`/`security-reviewer`/
`planner`). Wave 2 also found this baseline's own `tools.jsonl` source has a real attribution
limit for *this specific use* (evaluating whether a scoped-down agent lost a tool it needed): its
`agent` field is the pipeline phase active during a tool call, not necessarily the real subagent
that made it (see `docs/agent-monitoring/schema.md`'s "How tool calls are attributed to agent
events" section) — confirmed to overstate real usage by two orders of magnitude in one measured
case (`architecture-reviewer` showed 545 `Edit` calls in `tools.jsonl` vs. 5 real edits in its own
subagent transcripts). Wave 2 added a caller-level sibling tool for this reason,
`tools/agent-monitoring/subagent_tool_audit.py`, which reads Claude Code's own subagent transcripts
(`~/.claude/projects/<repo-slug>*/<session>/subagents/agent-<id>.{meta.json,jsonl}`) directly
instead of `tools.jsonl`, and is the required signal for evaluating each wave's post-landing
"clean observation window" (`docs/guidelines/subsystem_ownership_lifecycle.md`'s Tools frontmatter
rollout row). This baseline script itself is unchanged and still valid for its original purpose —
sizing a wave's candidate scope from real per-agent tool-call patterns before landing it — the
caveat applies specifically to using it as a post-landing denial/regression signal.

## Bash Command Mix Baseline

`tools/agent-monitoring/bash_command_mix.py` is a separate, read-only measurement over
`agent-working/agent-monitoring/data/*/tools.jsonl` answering two questions neither `real_token_usage.py` nor
`agent_tool_usage_baseline.py` already cover: (1) the raw call-count mix of Bash command heads
(`cd` vs `grep` vs `git` vs `python3`, etc — not context-token attribution, and not fragmented by
`cd`'s own destination directory the way `real_token_usage.py::attribute_by_bash_family` splits
it), and (2) how many Bash calls are grep-flavored (`grep`/`rg` head) against how many real
`mcp__knowledge-search__search_docs` calls happened in the same window — closing a gap
`generate_retro.py::build_raw_investigation_count_section` documents explicitly (it substitutes a
Read-count proxy because "no distinct `Grep` tool name is ever recorded"; this script classifies
Bash's own `input_summary` command head instead). Sourced from `agent-working/agent-monitoring/data/`, which is
committed to git — unlike `real_token_usage.py`'s developer-machine-only transcript corpus, this
tool's baseline is reproducible by any session or CI. Re-runnable over an arbitrary inclusive ISO
week range (`--since-week`/`--through-week`), so a before/after comparison for an advisory nudge
(e.g. the `cd`-prefix habit or the search-before-grep rule) is one command per side, diffed via
`--json` output. Built by `TCK-20260923-BASH-COMMAND-MIX-BASELINE` as the measurement baseline for
Batch B's two advisory-hook tickets.

## Token Report per Ticket, Seat and Stage

`python3 tools/agent-monitoring/token_report.py [--days N] [--until ISO] [--prs 1083 1084]` reads this host's
Claude Code transcripts and prints where tokens went: per seat, per trigger, per stage and per merged PR, with
tokens per merged line. It counts each assistant message once per `message.id` and places it in the window by
its own timestamp (a file's modification time is not the window). It prints no message text and writes nothing
except the file `--json` names.

- Stage and PR attribution are heuristics; the module docstring states the rules.
- `--days` bounds the header and the seat, trigger and stage tables. A PR row counts every message attributed
  to that PR in any transcript present, so PR rows are not a subset of the window total.
- Turns are matched against one set: every merged PR `gh pr list` returned (at most 500) that merged up to
  `--until`. `--prs` only picks the rows printed, so a PR's row is the same alone or with others; a PR merged
  after `--until` is not listed. The report states the set's size and oldest merge day, and warns when a printed
  PR was opened before that day. Ticket ids of the set come from the squash commits on the local `origin/main`
  (fetch first), or from `--pr-data`.
- A PR that a turn names counts only up to its merge. Its share of later messages is the column `after merge`,
  in no other figure. Rows of reports made before this rule are higher for older PRs and are not comparable.
- Only this host's transcripts are counted. A PR row marked `partial` was opened before the oldest one.
- PR metadata comes from `gh pr list`; `--pr-data FILE` supplies the same JSON offline.
- `real_token_usage.py` (day, model, session, branch, tool) is the other view of the same files.
- The per-seat cost table counts main-session turns: turns a peer message started and their share, tokens per
  turn, the context at the end of each turn (median, p90, max; turns at or above 250,000) and subagent tokens.
  Context is the turn's last assistant message: input, cache read and cache write tokens. Only roster seats are
  named; other sessions are one `(other sessions)` row.
- `--compare-at ISO` shows that table as before / after a cut: `--days` up to the cut, then the cut to
  `--until`. `--json FILE` writes its numbers as one line, so a later run can be compared with a saved one.
- Tokens by class and a cost line. The cost is **modelled** in USD: each message's tokens per class times the
  price per million of its model, from `prices_usd_per_mtok` in `tools/agent-monitoring/daily_report_rules.json`,
  the one price table, also the daily report's (each row has the source and the date read). A model without a row
  gets no default: its tokens are counted, its cost is not, and the report names it. A cache write without the 5m/1h split is in no cost figure. There is no billing source.
- Which sessions count (also for `context_size.py`, `context_pilot_report.py`, `skill_list_report.py` and
  `startup_inventory.py`): the start folder has the repository's name, or the working folder is one of
  `git worktree list`, or the transcript names a roster seat, or the headless run records hold the session id.
  A start folder with `scratchpad` or `probe` in its name never counts; a subagent's file follows its parent.
  The "Start folders" table lists the transcripts read and left out per folder.
- **Earlier baselines** were counted by start folder name only and at one relative price for every model
  (cache read at 0.1 of input): they are too low for builders and too high for long sessions. They are not
  recomputed, and their cost figures are not in USD.
- Headless workers are named from their run records (`<git-common-dir>/session-roles/_runs`, `--runs-dir` to
  override): a "Headless runs" table gives role, slot, ticket and phase, and a turn the planner started counts as
  `planner_dispatch`, shown beside the peer share. A headless session with no record counts as before.
- "Cut metrics": changed lines on `origin/main`, PRs merged per day, tokens and cost per src PR and per changed
  line, peer share and start context (a session's first message, so base prompt plus start pack). With
  `--compare-at` it shows before, after and change, and one sentence says whether the RPG seats' cost per src PR
  and per changed src+data line moved by more than the noise band (`noise_band` in the weights file). "After"
  runs from the cut to `--until`, so the two windows can differ in length; compare the per-day, per-PR and
  per-line rows, not the totals.

## Daily agent report

`tools/agent-monitoring/daily_agent_report.py` makes one report a day (00:00 to 24:00, UTC+7) about the agent process
and the tickets: warnings, how tickets moved, the numbers beside the average of the 7 days before, and what was built.

- **Counted, without tokens:** merged PRs and their checks (`gh`), tickets on `origin/main`, closing checks (gate
  ledger), this host's transcripts (cost at list prices, peer messages, compactions), worker runs and disks. Only
  numbers, seat names and model names leave a transcript. A part that cannot be read says "not available".
- **Written:** one `claude` run without tools gets the numbers, warnings and closed ticket titles and writes the
  summary and short lines. If it fails, or its text has a link or a number it was not given, the report goes out
  without that text.
- **Rules:** limits, prices, seat groups and domains are in `tools/agent-monitoring/daily_report_rules.json`. A host
  under `switched_off` there (with the day) gets a plain line and no warning; take it out when the host is back.
- **Worker runs:** a run that ended while its test waited in the host queue is done by design. It is a number of its
  own and does not count as stopped early, nor toward the limit of runs per ticket. The warning about many runs says how the
  runs of that ticket ended and names no cause.
- **Host files,** in `<git common dir>/session-roles/daily-agent-report/`: one day file per day (a cache that can be
  made again), `last-run.json` (outcome of the last `--post`) and `target.json`, written by hand:
  `{"repo": "<owner>/<private repository>", "issue": <number>}`, optionally with `quota_history`.
- **Account quota:** one line under the numbers, from the JSONL file that `quota_history` names (rows `ts`, `h5`,
  `h5_reset`, `week`, `week_reset`: percent used and reset times). It shows the week's share, the share expected at
  the reset from the last 7 days' use, and the day's points of the 5-hour limit. Without the file: "not available".

```
python3 tools/agent-monitoring/daily_agent_report.py --day 2026-12-01              # print one day
python3 tools/agent-monitoring/daily_agent_report.py --day 2026-12-01 --no-text    # print without the Claude run
python3 tools/agent-monitoring/daily_agent_report.py --day 2026-12-01 --numbers    # its day file
python3 tools/agent-monitoring/daily_agent_report.py --day 2026-12-01 --post       # post it, once per day
```

`--post` sends nothing (exit 2) unless the target repository is private and is not this one, and nothing for a day
whose marker is already in a comment of the issue.

**Timer.** The owner installs it on the host's main checkout; no seat does. It runs at 07:00 local time and makes up a
missed run.

```
REPO=/path/to/the/main/checkout
mkdir -p ~/.config/systemd/user
for u in service timer; do sed "s|@REPO@|$REPO|g" "$REPO/tools/sessions/systemd/daily-agent-report.$u" > ~/.config/systemd/user/daily-agent-report.$u; done
systemctl --user daemon-reload
systemctl --user enable --now daily-agent-report.timer
# stop: systemctl --user disable --now daily-agent-report.timer
```

## Seat context size

`python3 tools/sessions/context_size.py` lists each seat written in the last 24 hours with its current context (input +
cache write + cache read of its last request; output not counted), largest first. `--over` lists only the seats at or over
250k (`CONTEXT_THRESHOLD`), `--name`, `--limit`, `--hours` and `--json` narrow or reshape it. It reads this host's
transcripts live.

`tools/sessions/seat_hook.py` is the in-session half: on `UserPromptSubmit` and `PostToolUse` it tells a seat at or over
the limit to reset at its next non-critical stop, once per crossing, and writes a `context_over` row to its branch's shard
([schema.md](schema.md)). It is silent for subagents, for headless workers (their row is still written) and on any error. It runs only once the owner has added it to
`.claude/settings.json`; the block is in `TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING`.

Every seat is launched with the compaction window (rpg-private#2 8302005420; built in
`TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS`). Seats also get a note line at
225k and two note checks per compaction, each with a `precompact` row: on `PreCompact`, which steers the summary, and at the
`SessionStart` after it, which prints one line when the note is stale or missing. The rules are in
`docs/guides/agent_session_reset_boundaries.md`, "Over 250k context". The tool also has a smaller window
with lines at 140k, 180k and 205k; no seat uses it since the trial of 2026-12-28 ended (#1093 8174020923).

After a compaction (`SessionStart`, matcher `compact`) it prints the owner rules in force, for any session, with or without a
role: [handover notes](../guidelines/session_roles/handover_notes.md), "The rules page". Two entries, because Claude Code
limits each hook output to 10,000 characters: the second runs `seat_hook.py --rules-part 2`.

The same hook also prints the number of unread status lines on `UserPromptSubmit`, once per change, and on `Stop`
tells a long-lived non-lead seat that ended with a question to the user to raise an `owner_flag` line instead
([cross-session messages](../guides/cross_session_messages.md), "Status lines"). The `Stop` entry in
`.claude/settings.json` is not added yet, and the advisory must first learn that on u24desktop designers and planners ask
the owner themselves (same guide, "Who asks the owner").

## Recording coverage for a hand-orchestrated closure

If you close a ticket without going through the `Workflow` tool's `implement-ticket.js` pipeline,
nothing else records its monitoring coverage — you must do it yourself, or the ticket joins the
`missing` list above. Use `tools/agent-monitoring/record_hand_orchestrated_closure.py`, a thin
wrapper over `record_run.py`/`record_events.py` (reuses both modules' own validation and
duration/cost-proxy logic unchanged) that auto-fills the boilerplate fields shared across every
phase of one closure:

```bash
python3 tools/agent-monitoring/record_hand_orchestrated_closure.py \
  --ticket-id TCK-20260904-EXAMPLE --tier hotfix \
  --path-reason small_change \
  --title "Short ticket title" \
  --log-summary "One sentence of what was implemented." \
  --events '[
    {"phase": "Scope", "status": "ok", "summary": "..."},
    {"phase": "Implement", "status": "ok", "summary": "..."},
    {"phase": "Test", "status": "ok", "summary": "..."},
    {"phase": "Parity", "status": "skipped", "skip_reason": "condition_false", "summary": "..."},
    {"phase": "Verify", "status": "ok", "summary": "..."},
    {"phase": "Finalize", "status": "ok", "summary": "..."}
  ]'
```

`--path-reason` says why the pipeline was not used (`pipeline_unavailable`, `native_port_blocked`, `small_change`,
`owner_directed`, `batch_hand_close`, `investigation_only` or `other`; `owner_directed` also needs `--path-note`). A skipped
phase carries its `skip_reason`. `python3 tools/gate_checks/close_ticket.py` takes the same arguments, records the closure
and runs the close checks.

Each event only needs `phase`/`status`/`summary` — `run_id`, `execution_id`, `provider`,
`ticket_id`, and 1-indexed `seq` are filled in automatically. `--start-ts`/`--end-ts` default to
"now" (identical value for both) if real elapsed wall-clock time wasn't tracked. See the
"After Work" checklist of the skill `closing-a-ticket` for when this is required.

This call also appends one row to `agent-working/tickets/working_log.csv` for you (`--title`/`--log-summary`,
plus `--artifacts-path` which defaults to `agent-working/stored_artifacts/<ticket-id>` for standard/epic tier or
`none (hotfix — no staging artifacts)` for hotfix) — **do not append that row by hand** when using
this wrapper, or the ticket ends up with a duplicate `working_log.csv` entry.

The row is staged in a per-batch `<batch>.working_log.jsonl` shard and reaches the CSV only at week close, so the CSV
alone is behind. To read the log, run `python3 tools/working_log_writer.py --export`: it prints CSV rows plus pending
shard rows (voids applied) to stdout and writes nothing. `read_working_log_rows()` in the same module is the Python
form, used by `knowledge_search.py`, `ticket_stats_report.py`, `epic_staleness_check.py` and
`validate_working_log.py`'s done-ticket coverage check.

The recorder refuses two templated-events patterns before it writes anything (`ERROR:` and a non-zero exit, like the
duplicate working-log row; `TCK-20261009-HAND-CLOSURE-TEMPLATED-EVENTS-GUARD`, from PR #457 reusing one events payload for six
tickets): a `Parity` event with status `ok` when the ticket changed no `docs/parity_ledger/` file (record it as
`"status":"skipped","skip_reason":"condition_false"`, or commit the ledger change first); and events whose non-empty
summaries equal, phase for phase, an already-recorded run of a different ticket in the same per-batch events shard (the error
names that ticket). `--allow-shared-summaries` overrides the second and sets `summaries_shared: true` on the run row. If git
cannot say what the ticket changed (no `origin/main`), the Parity claim is not checked and a warning says so.

The hand path has no separate Review, Architecture-Verify or Document-Update step (they fold into Implement/Verify), so a
closer gives no event for them and `phases_omitted` would show them as real gaps
(`TCK-20261020-HAND-CLOSURE-RECORDS-FOLDED-PHASES-AS-SKIPPED`, from RETRO-2026-W42). The recorder therefore adds them
when the tier plan marks the phase `full` and the closer narrated none, and prints one `NOTE:` line naming them. Review
and Architecture-Verify are `skipped` with `skip_reason: no_hand_tool`. Document-Update is `ok` (derived by the recorder,
naming up to three files) when the ticket's own changed files include a `docs/` file other than `docs/REGISTRY.yaml` and
`docs/parity_ledger/**`; otherwise, or when git cannot say what changed, it is `skipped` with `no_hand_tool`. A narrated
event always wins, and no other phase is added. So a planner that ran the second design check names Architecture-Verify in
`--events` (`docs/guides/delivery_process.md`, "Design-fit review").

The default Review `skipped` hides a review that did happen: every standard ticket reaches main through a PR its domain
planner reviews by comment. `--review-ref <PR#>#<comment id>` (`TCK-20261031-HAND-CLOSE-REVIEW-PHASE-RECORDS-THE-PR-REVIEW`,
owner option (a), #715 6545962757) records Review as `ok`, its summary naming the PR and the comment, so the retro's
Paths table counts it as ran and stops offering Review as a routing candidate for those runs. Give it only once the review
comment exists. A close without it keeps `skipped`/`no_hand_tool`, so a PR that really had no review still shows. The
flag is refused for a tier with no Review step (hotfix) and when a Review event was narrated.

**Normal order: close, PR, review, then `record_review.py`.** A hand close is recorded before its PR exists, so the review
comment usually does not exist yet. After it does, the planner (or the implementer on the planner's word) runs
`python3 tools/agent-monitoring/record_review.py --ticket-id <TCK-ID> --review-ref <PR#>#<comment id>`
(`TCK-20261101-RECORD-REVIEW-AFTER-THE-PR-REVIEW-EXISTS`). It checks read-only that the comment exists on that PR (a
WARNING, not a failure, when `gh` or the network is unavailable), then appends one Review `ok` event with a fresh `seq` and
`supersedes` naming the folded skip; nothing already written changes. It refuses, writing nothing, for a ticket with no hand
close, a tier with no Review step, a bad ref, a comment that is missing or on another PR, and a Review already `ok`.
`--review-ref` at close stays valid for the rare case where the review already exists.
The comment id is a PR conversation comment (`gh pr comment`, the issues/comments endpoint); an inline review-thread comment id is refused as not found.

**Where the appended row is committed.** It is created after the PR head is pinned, and pushing it to that PR changes the
head (a fresh owner ask and re-review). So by default the row rides the closer's NEXT batch PR, or a monitoring-only PR (like
#805). Adding it to the same PR is the exception. Architecture-Verify is not
affected: it stays `skipped` unless the closer narrates one. The run row's `agent_count` is `null` for a hand closure (unknown: the recorder cannot see agent calls), so neither these events nor the narrated ones are counted as agent calls. A hotfix gets only Document-Update (its Review and Architecture-Verify are
`skipped_event` in the plan).

`tool_call_count`/`cost_proxy_score` are only ever added to an event when real `tools.jsonl` rows
exist for its `(run_id, seq)` — a hand-orchestrating session never has a live per-phase sidecar
during the actual work, so an unattributed phase correctly has no such keys at all (never a false
`0`/`0.0`; see `docs/agent-monitoring/schema.md`'s "How tool calls are attributed" section).
Historical events written before `TCK-20260906-HAND-ORCHESTRATED-CLOSURE-STATS-AND-LOG-GAP` may
still show a false `0`/`0.0` for this reason — not backfilled, matching this doc's own established
precedent of not fabricating retroactive certainty about unattributed history.

**Deliberately not done as part of this fix** (recorded, not silently dropped): no new blocking or
advisory gate/hook enforces this — the Definition of Done (skill `closing-a-ticket`) already states monitoring
coverage is "guaranteed by workflow — not verified by done-checker," a deliberate boundary this fix
does not change, and `.claude/settings.json` hook changes affect every concurrent session
immediately, a larger blast radius than a single ticket should decide unilaterally. Flagged as a
follow-up recommendation for whoever next revisits this area.

## Tool rows that never reach `main`

A session leaves tool rows only if its worktree has the PostToolUse hook (`.claude/settings.json` names `tools/agent-monitoring/post_tool_hook.py` and the script exists; the hook command skips a missing script silently) and the rows are then committed. W41 measured 11 of 41 closing sessions with a tool row on `main` (27%); for the 19 sessions with a transcript, 8 had rows sitting in an unmerged worktree shard, 6 showed no hook event at all, and 5 showed hook events but left no row (`TCK-20261016-TOOLS-HOOK-LOADED-AND-LATE-ROWS-FLUSH`). SessionStart now prints a `monitoring:` line when the worktree lacks the hook, and another when tool rows in any week's shard are not in a commit. Both are report-only; there is no flush, because the rows are already written and a flush would be a second write path. Stage `agent-working/agent-monitoring/` in every commit.

A lane that `cd`s into another worktree inside a Bash command writes its rows there, because the hook resolves the shell's cwd, which resets to the launch tree between calls (`TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE`; about 25.6k rows from two rpg lanes reached no commit). SessionStart now also reports, per other worktree whose path appears in the seat's newest 8 transcripts, the rows of any monitoring file kind sitting there outside a commit (`tools/sessions/settings_freshness.py`, `unstaged_rows_other_trees`). Limits: the line is a warning to look, not a count of fault, because only `*.tools.jsonl` rows carry a `session_id`, so a tree shared by two seats can name rows that are not this seat's; it prints nothing past a 2 s or 40-tree budget; the fix for new rows is launching a lane with its work tree as the session directory. The rows already stranded were folded into this worktree's shards by hand, byte for byte for whole-file tools shards and deduplicated for week-level files; the original files stay until their owner deletes them against the recorded sha256.

## Retro "Gate Failure Breakdown" reads the gate ledger

`generate_retro.py` builds this section from the `gate_verdicts` ledger first (`gate_ledger.blocking_breakdown`,
`TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER`). Blocking FAIL verdicts are listed per gate, failing
sub-check and reason class; a block that was fixed and re-run still counts, with an "of which still unresolved" figure.
A row with `verdict: FAIL` and `blocking: false` (a report-only WARN, or a post-close precheck) is shown as a finding on
its own line and never as a block. The runs that ended in a non-DONE status follow as a separate table under their own
label. "No gate failures" prints only when the ledger has no FAIL row and no run ended in a gate failure. A window with
no ledger keeps the run-status table, labelled so. Limit: a verdict with several failing sub-checks counts once in each,
so the per-part counts can add up to more than the blocking total.

## Closing a ticket by hand in one command

Move the ticket to `agent-working/tickets/done/`, then run
`python3 tools/gate_checks/close_ticket.py --ticket-id <TCK-ID> [--review-ref <PR#>#<comment id>]` followed by any
`record_hand_orchestrated_closure.py` arguments (`--tier`, `--title`, `--log-summary`, `--events`, `--path-reason`).
It records the closure (skipped when already recorded), records the review, and runs done-checker, the mechanism-registry
changed-code check and the docs search. It also validates the frontmatter of the ticket and its artifacts folder, and
checks that the ticket's status and phase match its folder (done-checker skips this for a ticket in `done/`); a failure
there exits 1. It also exits 1 when a record or done-checker fails, or a tool crashes; report-only findings are `WARN`. Each tool still runs on its own. Limit: any earlier hand-close run for the ticket id counts as
already recorded, so record the second closure of a reopened ticket with `record_hand_orchestrated_closure.py` itself.

## Host store for hook-written rows

The kinds that hooks write continually (`tools`, `manual_actions`, `context_over`, `precompact`, `reset_boundary`,
`role_boundary`, `governing_edits`) are written to a host store under `<git-common-dir>/agent-monitoring/`. One clone has
one store, shared by its worktrees. The mode is `MODE` in `tools/agent-monitoring/monitoring_store.py`: `store` (now; see
"Store-only rows" below), `both` (git shard plus a mirror under `data/`, the parallel run before the flip), or `shards`
(git only). The command below compares the two sides of the `both` mode.

```
python3 tools/agent-monitoring/monitoring_store_compare.py --since <ISO time the dual write reached this host> [--week <YYYY-Www>]
```

It counts the rows of each kind on both sides, prints each differing file and the store size, and exits 1 on a
difference. A store row that no worktree has but that is committed on a local or remote-tracking ref counts as in git
and is listed apart with that ref (the command does not fetch). A git file with no store file (another host's rows)
is listed apart and fails only when its branch is checked out in a worktree of this clone; such a checkout with code
older than the dual write fails that way. Run it before a week is closed: after the fold, a row the store lost no
longer shows, and the command only warns.

### Store-only rows

In `store` mode a row of those kinds is written only to `<git-common-dir>/agent-monitoring/only/<week>/<kind>.jsonl`.
If that write fails it goes to the git shard instead, and a cloud session (`CLAUDE_CODE_REMOTE=true`, whose clone is
thrown away) always writes the git shard. So every row is in one place, whatever mix of old and new trees wrote it.

```
python3 tools/agent-monitoring/monitoring_store_export.py --week <YYYY-Www>   # or --all, the current week included
```

It copies the store rows into `data/<week>/<host-id>@store.<kind>.jsonl` (host id: `<git-common-dir>/agent-monitoring/host-id`);
commit those files. The week close runs it for the week it closes. The export files are never folded into the weekly
file or deleted: folding drops exact duplicates, and two hosts would rewrite one file on two branches. Two branches that
export one week conflict (`.gitattributes` turns union merge off for them): run the export again. A git file that is not
a prefix of the store file is refused and reported.

Readers take a tree's files plus the store rows its export files do not hold yet (`monitoring_shard_paths.read_paths()`),
so a row counts once with or without the export commit. These see a store row only after it is exported and committed:
readers of a git ref (`--ref` modes), `main_integrity_report.py`, the ops dashboard
(`src/api/agent_ops_dashboard/ingest.py`), `tools/agent_replay*`, and every reader on the other host.

Rollback: set `MODE` back to `both`, run the export with `--all`, commit.

**Who closes the week.** ubuntu: agent-working-planner (decided by the ubuntu lead, 2026-12-23). u24:
agent-working-planner-u24, committed by its implementer. A missed close loses nothing: the rows wait in that host's
store, SessionStart names the finished week, and a later close exports them.

## Closing a finished week

Per-batch shards (`<batch>.runs.jsonl` and siblings) are folded into the canonical `runs.jsonl`,
`events.jsonl` and `tools.jsonl` by an explicit, on-demand close, not by the retro:

```
make agent-monitoring-close-week WEEK=2026-W39
```

- The six other append-only kinds (`manual_actions`, `reset_boundary`, `role_boundary`, `governing_edits`,
  `context_over`, `precompact`) have per-batch shards too and are folded the same way into their bare weekly files
  ([schema.md](schema.md), "Append-only kinds are written per branch").
- Refuses the current ISO week and any week that has not ended (exit 2, nothing touched).
- Deterministic and non-reordering: a kind with no shard is not touched; otherwise existing canonical
  lines keep their order and new shard lines are exact-deduplicated (counted) and appended ordered by
  `ts` then `seq`. A second close changes nothing.
- That week's pending `*.working_log.jsonl` shards go through `working_log_writer.consolidate_pending_rows`,
  so `agent-working/tickets/working_log.csv` keeps its single writer.
- A shard that arrives after its week was closed (a branch merging late) is folded by the next close of
  that week.
- `retro_nudge_hook.py` adds a report-only line when a finished week still holds shards. It never blocks
  and the close is never scheduled: one session closes one week, and the implementer commits it.
- The same hook warns when a Write, Edit or shell command leaves a seat handover note over the 8000 characters
  SessionStart shows.

- **Retro tool rows are selected by their own `ts`** (`TCK-20261110-RETRO-READERS-SELECT-TOOL-ROWS-BY-TS`). Tool rows have carried
  `run_id=None` since W42 (adhoc-null attribution), so `generate_retro.py` picks a week's or `--days` window's tool rows with
  `tools_in_period()` (the row's `iso_week(ts)`), keeps an exact-duplicate row once, and reports rows with no usable `ts` in a note
  line. Per-run tool tables over null-`run_id` rows print "not attributable since W42" instead of one fake run. Retros regenerated
  for W42 or later therefore show different tool numbers; published retros are not rewritten. Period edges differ by reader: the
  retro uses the tool row's `ts` week, `delivery_cost_measurement.py` the shard directory's week, runs their `start_ts`, so a
  session crossing Sunday midnight UTC can split differently in each. `delivery_cost_measurement.py` never used `run_id` and needed no change.

- **Main-checkout tool rows** (`TCK-20261021-WEEK-CLOSE-SWEEPS-MAIN-CHECKOUT-TOOL-ROWS`; see "Tool rows that never reach `main`"
  above for the reminder lines). A session launched in the main checkout (lead, planners) is on branch `main`, so the hook writes
  `main.tools.jsonl`, a file no PR branch carries, and a reminder cannot get it committed. A close run from a worktree finds the main
  checkout with `git rev-parse --git-common-dir` and appends that week's rows that the canonical `tools.jsonl` lacks (full-row
  identity, so a row also in a branch shard or already folded counts once; a torn line is skipped). It is read-only on the main
  checkout: its `main.tools.jsonl` is never truncated, rewritten or staged. The close prints one line with the swept count. The same sweep
  covers the main checkout's `manual_actions`, `reset_boundary`, `governing_edits`, `role_boundary`, `context_over` and `precompact` rows for the closed week, from `main.<kind>.jsonl` and from the bare `<kind>.jsonl` an older checkout wrote
  (`TCK-20261110-WEEK-CLOSE-SWEEPS-MAIN-CHECKOUT-NON-TOOL-SHARDS`, `TCK-20261111-WEEK-CLOSE-SWEEPS-MAIN-CHECKOUT-ROLE-BOUNDARY`), one printed line per kind. Two
  limits: the other host's main checkout (u24desktop) is a different machine and is not swept, and a week that was already closed
  only gains these rows on a re-close, which is back-fill and is done deliberately, not by this sweep. A close run in the main
  checkout itself folds `main.tools.jsonl` like any other shard. The sweep adds rows, so it improves row coverage; it does not change
  how hand-closure durations are derived.

- **Duration re-derivation** (`TCK-20261021-HAND-CLOSURE-DURATION-FROM-LAST-ACTIVITY-AND-WEEK-CLOSE-REDERIVE`). After the fold and the
  sweep, a close replays `hand_closure_time.resolve()` for every hand run of that week with `duration_source: unknown`, using the
  session's unattributed tool rows of that week and the previous one. A run that now resolves `tool_activity` is rewritten in place and
  marked `duration_rederived: "week_close"`; an old `unknown` row for the same `(run_id, execution_id)` that a late shard brings back is
  dropped, so the run is never counted twice. It prints one line with the counts and is idempotent. Limits: cost (`cost_proxy_score`,
  `tool_call_count`) is not re-derived; only a finished week is closed, so only then is a duration re-derived; rows that sit only in
  the other host's checkout count only once they are merged.

- **Doc drift report** (`TCK-20261108-DOC-EVIDENCE-FIELDS-AND-DRIFT-REPORT`, owner question Q5). After the fold, a close (without
  `--data-dir`) prints a short summary of `tools/gate_checks/doc_drift.py` at HEAD of the checkout it runs in, with the full SHA:
  counts per state and the first docs that need re-verifying. It is report-only: a failure becomes one "skipped" line, the exit status
  is unchanged, and it writes nothing. The meaning of the states is in `docs/guides/delivery_process.md` ("Docs as the review source").

- After the fold, the close appends the week's closure integration rows (`closure_integration.jsonl`, L3: merge and CI facts read from `origin/main` and GitHub for closures whose PR has merged; `--no-integration` skips it, and it is off with `--data-dir`). A failure is one warning and leaves the fold and exit status unchanged. The closure record layers are described in `schema.md` ("Closure record layers").

Code: `tools/agent-monitoring/week_close.py`, `week_close_nudge.py`.

## Main-branch integrity report

`make agent-monitoring-main-integrity REF=origin/main` (add `ARGS=--strict` locally, or
`ARGS="--since-date 20260901"` to skip historical tickets) reads a git ref through `git ls-tree` /
`git show`, never the working tree, and prints a snapshot labelled with the ref and SHA. Report-only:
exit 0 unless `--strict`, repairs nothing, not a CI job. It reports what per-ticket checks cannot see:
closed tickets with no DONE working-log row or an identical duplicate row, per-batch shards left for a finished week,
`agent-working/stored_artifacts/` paths a closed ticket cites that are absent at the ref (the gitignored-`.json`
case), tickets still under `agent-working/tickets/inprogress/` at the ref (merged work whose Finalize never ran, or work in flight),
duplicate-run records and event-seq duplicates/gaps. A torn (unparseable) line in a runs or events shard is named
`<path>:<lineno>: invalid JSON, skipped` under the matching check instead of being dropped; a non-dict line is ignored. A closed week can still receive late
shards, so a count is as of that commit. Code: `tools/agent-monitoring/main_integrity_report.py`.

## Delivery rework rate

`python3 tools/delivery/delivery_cost_measurement.py --ref origin/main --since-week 2026-W39 --rework`
adds a read-only `rework` section for PRs squash-merged into the ref in the week range: first-pass CI
rate (the first pushed SHA passed with no re-run), failed-then-fixed PRs, pushes after the first green,
re-run attempts, and failure classes from `ci_triage_classifier` (job/step rules plus the PR's own
changed files, read from its merge commit). CI history is two `gh api` list calls (`actions/runs` and
closed `pulls`, matched by branch name because GitHub empties a run's `pull_requests` once the branch
is deleted) plus job detail for failed runs only, capped at 20. If `gh` cannot be reached the section
says so rather than reporting zeros. Baseline only: it never presents an "after" claim or judges the
delivery epic, and it is a snapshot of the ref and SHA named in its output.

## Navigation

| Doc | Contents |
|---|---|
| [schema.md](schema.md) | Full field reference for the `agent-working/agent-monitoring/data/YYYY-Www/{runs,events,tools}.jsonl` per-week layout |
| [../guides/agent_monitoring.md](../guides/agent_monitoring.md) | How to run the weekly retro loop |
| [agent-working/agent-monitoring/README.md](../../agent-working/agent-monitoring/README.md) | Quick-reference schema and data files |

## Quick Start

```bash
# Build the derived SQLite index (required by query.py/validate.py; generate_retro.py reads
# the shards directly — see schema.md's "Derived SQLite Index" section):
make agent-monitoring-index

# After some workflow runs have completed:
make agent-monitoring-retro         # generate this week's report
open agent-working/agent-monitoring/retro/RETRO-$(date +%Y-W%V).md

# Validate integrity
make agent-monitoring-validate

# Query events
make agent-monitoring-query ARGS="--agent investigator --days 7"

# Before proposing any cost_proxy.py weight change:
make agent-monitoring-weight-check ARGS='--candidate-weights "{\"bash\": 0.01, \"agent\": 100, \"edit\": 10}"'
```
