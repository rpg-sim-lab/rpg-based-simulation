---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS
artifact_type: plan
tags: [process-improvement]
---

# CLAUDE.md passage map

Line numbers in the first column are CLAUDE.md today. "Kept" means the text that stays is in CLAUDE.md itself.

## Sizes (characters, frontmatter excluded, `wc -m`)

| Version | Chars | Saved |
|---|---|---|
| CLAUDE.md today (main, after #1150) | 34741 | - |
| Main proposal (`claude_md_proposed.md`) | 30887 | 3854 |
| Coordination group (not in the proposal; after M1) | - | about 7235 more |

At about 4 chars per token the main proposal saves about 963 tokens. These are estimates; AC4 needs the measured first-row usage.

## Main proposal

Row check 2026-12-17 (implementer, main 3699fa408): all 31 passage rows (18 main, 5 optional, 8 coordination) checked against the current CLAUDE.md, the proposal diff and the target files. Three main rows changed (chapter status, parity ledger and the PR ride-along rule are not removals); three line ranges corrected. Every removal in the diff has a row. The tests table: the six readers hold; the other test files naming CLAUDE.md only mention it in comments or use it as a path string.

| Removed passage (line, first words) | Target file:line | Same meaning? |
|---|---|---|
| Required Artifacts, 70-75 "At minimum: plan.md..." and "Ticket must include..." | Kept: CLAUDE.md:67 (the three files) and the Ticket Format template, CLAUDE.md:154-192 | dup -> CLAUDE.md §Workflow Rule, Before Work (three files) and §Ticket Format (required sections) |
| Tier Routing table, 126-130 (Pipeline column) | docs/guides/delivery_process.md:79-83 | verbatim; "Use when" text stays inline |
| Worktree, 139-142 "Full contract in..." (EnterWorktree limit, fallback, shard race) | docs/guides/delivery_process.md:262-273, 280-297 | same meaning; "never a date or phase number" stays inline (docs/guides/delivery_process.md:246-247) |
| Ticket Format, 200 register command and category list | docs/guides/ticket_tagging.md:24-41; docs/guidelines/tag_taxonomy.md:165-177 | same meaning |
| Ticket Format, 202 "differ in shape ... 4 taxonomy categories ... parsed differently" | docs/guidelines/tag_taxonomy.md:45 (layer vs tags); docs/guides/ticket_tagging.md:14-22 (categories) | partial: the module-docstring explanation has no guide copy (explanation only). The guide lists 5 categories, CLAUDE.md said 4 (stale) |
| Ticket Format, 204 function name, corpus test, "395 files" history | docs/guidelines/frontmatter_schema.md:97-115 | same meaning; rule stays inline |
| Mechanics chapter table, 283-291 | docs/mechanics/README.md:22-70; chapter 07 extras in docs/mechanics/07_social_political_dynamics.md:87,142,298 | same meaning |
| 281 "All chapters are Certified Level 1 ... bit-identical parity" | docs/mechanics/README.md:16 (parity), :88 (certification) | Not removed: the merged chapter-status line is kept word for word in the proposal (TCK-20261216-CLAUDE-MD-MECHANICS-CHAPTER-05-IS-PARTIALLY-VERIFIED) |
| Engine contracts table descriptions, 299-306 | docs/engine/README.md:13-14 (kernel, pipeline); docs/engine/authoritative_pipeline.md:22 (phase inventory); docs/engine/performance_contract.md:13,64-65 (hardware classes, tripwire, capacity) | same meaning; all six file names stay inline |
| Parity ledger, 318-320 "Machine-readable ... Each entry has: id, text, status..." | docs/parity_ledger/schema.json (required, properties, enums) | Not removed: the proposal keeps this passage (status values stay inline; a schema is not a guide) |
| Intentional Divergences subsection, 335-338 | Kept: merged into the Divergence bullet (all seven classes, Verification path); docs/guidelines/intentional_divergences.md:10 | dup -> CLAUDE.md §Authoritative Mechanics Rule, Divergence bullet (all seven classes, Verification path) |
| Proactive rows 360-362 (graphify explain/path/query) | Kept: merged row plus Graphify Integration, CLAUDE.md:406-407 | dup -> CLAUDE.md §Graphify Integration |
| Proactive row 364 (read GRAPH_REPORT before code) | Kept: merged into CLAUDE.md:406 | dup -> CLAUDE.md §Graphify Integration (the sentence now covers starting implementation) |
| Proactive row 365 (REGISTRY query) | Kept: merged into CLAUDE.md:411 | dup -> CLAUDE.md §Graphify Integration (the sentence now names related_code_areas and layer) |
| Proactive rows 366-367 (Step 1/2/3) | Kept: Context Scan, CLAUDE.md:30-39, and Hard Rules:24 | dup -> CLAUDE.md §Context Scan and §Hard Rules |
| CI triage, 386-389 list of what the tree covers | docs/guides/delivery_process.md:451-469 | same meaning |
| PR Lifecycle, 393-396 step chain | docs/guides/delivery_process.md:499-600 | same meaning; the squash-merge and no-attribution rules are now stated inline |
| PR rule, 398 examples "seat-ticket notes ... doc wording, monitoring week..." | docs/guides/delivery_process.md:481-491 | kept: owned by the ubuntu agent-working-planner (not shortened) |

Edited, nothing removed: 406 and 411 (absorb the merged rows).

## Tests and tools that read CLAUDE.md

None breaks under the main proposal or the coordination variant (the string and regex conditions were checked by script; no pytest run).

| Reader | Needs | Breaks if |
|---|---|---|
| tests/tools/test_ticket_field_values.py:306-320 | regex on the "required from <date>, epic exempt" sentence and the "## Route and ## Estimate are required on tickets dated <date>" sentence (line 194) | line 194 is reworded or moved |
| tests/tools/test_done_checker_static.py:1774-1778 | "regenerated unconditionally", "git add docs/REGISTRY.yaml" (After Work, line 103) | an After Work rewrite drops either |
| tests/tools/test_delivery_pr_render.py:392-394 | "docs/guides/delivery_process.md" | every pointer to it is removed |
| tests/docs/test_kernel_phase_names_consistent.py:18-45 | absence of fabricated phase names | a new text adds them |
| tests/tools/test_graphify_shim.py:174-177 | absence of "graphify_shim" | a new text adds it |
| tests/docs/test_prescan_mandate_instruction_draft.py:99-134 | a diff between two pinned historical commits | not affected |

`tools/sessions/classify.py:40` treats CLAUDE.md as a governing file (path only). Hooks, gate scripts and skills only name CLAUDE.md or its section titles (e.g. .claude/skills/architecture/SKILL.md:34 "Architecture Rule", debugging-strategies/SKILL.md:27 "Proactive Tool Use table"); every heading they name is kept. Only "Required Artifacts" and "Intentional Divergences" headings disappear.

## Optional: needs adding to a guide first (not in the main proposal)

Kept inline today because no guide holds them.

| Passage | Where to add | Note |
|---|---|---|
| Parity ledger file table ("covers" column) | docs/parity_ledger/README.md | add the table verbatim; then CLAUDE.md keeps the file names. The table lacks faction.yaml, which exists |
| Graphify worktree mechanism (line 410: graphify_link, real-directory rule, prune) | docs/guidelines/agent_working_environment.md, after :72 | add line 410 verbatim; keep "Worktrees read the main checkout's graph; they never write it" plus the refresh command inline |
| Layer registry procedure (line 198) | docs/guidelines/frontmatter_schema.md | add line 198 verbatim. Its :256-262 currently says to edit LAYER_VALUES, which contradicts the registry rule |
| Ticket template (lines 152-196) | a ticket-format guide (none exists) | not recommended: needed at the moment of writing, and line 194 is test-pinned |
| Other Active Doc Areas (339-346), Core State table (310-314) | docs/README.md | small saving, discovery aid; kept |

## Needs coordination (ubuntu agent-working-planner)

Not in the proposal (plan ruling R3); the ubuntu planner takes this after M1. Line numbers below are as of the check above.

Replaces lines 85-116 (After Work) and line 43 (review rule). Old 9465 chars, new 2230 chars, saving 7235. Requires adding 7016 chars to docs/guides/delivery_process.md. Line 258 (Definition of Done, limits line) stays unchanged.

| Removed passage | Target | Same meaning? |
|---|---|---|
| 43 "Use recorded verification evidence and drift reports..." | docs/guides/delivery_process.md:616-625, 649-660 | partial: shorter rule stays inline |
| 86-97 todos folder detail, working_log history | docs/guides/delivery_process.md:151-155 (todos copies) | partial: needs adding (below) |
| 100 data cleanup flags and reasons | none | needs adding |
| 103 merge driver setup and limits | docs/README.md:116-128 (driver, post-merge); docs/guides/delivery_process.md:461 (GitHub merge-ref) | partial: post-commit hook / install-hooks needs adding |
| 105 gate_ledger command | docs/guides/delivery_process.md:218-228 | verbatim; no guide edit needed |
| 106-113 hand-orchestrated close, review record, done-checker CLI, mechanism advisory | docs/guides/delivery_process.md:136-141 (CLI only) | partial: needs adding |
| 114 doc step | docs/guides/delivery_process.md:598-608 | same meaning; no guide edit needed |
| 115-116 reset boundary | docs/guides/agent_session_reset_boundaries.md:9-57, :34-40 | same meaning; the short rule stays inline |

Meaning risk: hand-close commands and flags would no longer be in front of the agent at close time, and seats that skip the guide would miss `--path-reason`/`--path-note` and the review record. The tool refuses some omissions, not all.

### Proposed replacement for lines 85-116

```markdown
- Finish ticket, move to `agent-working/tickets/done/`.
- From a `agent-working/tickets/todos/{folder}/` subfolder: delete the source file there; when **all** tickets in the folder are done, move the **entire folder** to `agent-working/tickets/done/{folder}/`.
- Append to the **bottom** of `agent-working/tickets/working_log.csv` via `tools/working_log_writer.py::append_working_log_row()`, never hand-rolled. **Hand-orchestrated closes do not call it**: the closure tool below already appends the row.
- **Standard/epic only:** Move staging artifacts to `agent-working/stored_artifacts/`.
- Update related docs.
- Clean up only the run data your own session wrote (`python3 tools/gate_checks/done_checker_static.py --clean-data-runs --path <run_id>`); never `rm -rf data/runs/*`.
- Verify no leftover staging/temp files remain.
- If any files under `docs/` were created or modified: run `make knowledge-index-update`.
- `docs/REGISTRY.yaml` is regenerated unconditionally at Finalize; always `git add docs/REGISTRY.yaml` as part of ticket close. After a rebase or cherry-pick run `make docs-registry`.
- **Always stage `agent-working/agent-monitoring/` in every commit.**
- **If you override or stop on a blocking gate verdict instead of fixing and re-running it, record it** (`docs/guides/delivery_process.md`, "Recording what you did about a gate verdict").
- **Closed by hand-orchestration (no `Workflow` run):** record run and event coverage with `tools/agent-monitoring/record_hand_orchestrated_closure.py`, run the mechanism-registry advisory (non-blocking), and do the doc step (`docs/guides/delivery_process.md`, "Closing a ticket by hand").
- Before proposing `/clear` or ending a session at a stopping point, check `docs/guides/agent_session_reset_boundaries.md`.
- Over 250k context: reset at the next non-critical stop and take no new step or task until reset. Send heavy reads to a subagent and keep only its summary (same guide, "Over 250k context").
```

### Proposed replacement for line 43

```markdown
Start feature, design and architecture reviews from canonical specifications and documentation; inspect code selectively, and do not treat documentation freshness as evidence of correctness (rules: `docs/guides/delivery_process.md`, "Docs as the review source").
```

### Exact text to add to docs/guides/delivery_process.md (new subsection after "Running done_checker_static.py by hand")

The bullets are CLAUDE.md's current lines 86-97, 100, 103 and 106-113, unchanged.

````markdown
### Closing a ticket by hand

- If the ticket originated in a `agent-working/tickets/todos/{folder}/` subfolder:
  - Delete the source file from the subfolder (`rm agent-working/tickets/todos/{folder}/{ticket_id}.md`).
  - When **all** tickets in the folder are done, move the **entire folder** to `agent-working/tickets/done/{folder}/` — this preserves `SEQUENCE.md` and any folder-level metadata (`mv agent-working/tickets/todos/{folder}/ agent-working/tickets/done/{folder}/`). Never leave a completed folder's skeleton in `agent-working/tickets/todos/`.
- Append to the **bottom** of `agent-working/tickets/working_log.csv` (never insert after the header) via
  `tools/working_log_writer.py::append_working_log_row()` — never hand-roll this write (two
  independent hand-rolled writers produced the identical CRLF defect; see
  `TCK-20260912-WORKING-LOG-APPEND-HELPER`). **If this is a hand-orchestrated closure**, do not
  call `append_working_log_row()` yourself for this step — the
  `record_hand_orchestrated_closure.py` call below already performs this exact append internally;
  calling both for the same ticket close writes the row twice (see
  `TCK-20260914-DONE-CHECKER-UNREACHABLE-FROM-HAND-ORCHESTRATED-CLOSURE`, and note the closure
  tool now refuses the second write with a non-zero exit rather than silently duplicating it).
- Clean up only the run data your own session wrote: `python3 tools/gate_checks/done_checker_static.py --clean-data-runs --path <run_id>` (repeat `--path` per run; paths are relative to `data/runs/` or `reports/release_proof/`; it refuses empty, wildcard and absolute paths). Never `rm -rf data/runs/*`: other sessions write there concurrently, and `clean_data_runs_early` now only reports, it deletes nothing.
- `docs/REGISTRY.yaml` is regenerated unconditionally as part of Finalize's post-migration self-check (all tiers, including hotfix) — no manual `make docs-registry` step is needed. Always stage the regenerated file (`git add docs/REGISTRY.yaml`) as part of ticket close, alongside `agent-working/agent-monitoring/`. Run `make setup-merge-drivers` once (repo-wide, not per-worktree — see `TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX`) so a `docs/REGISTRY.yaml` merge conflict between two concurrently-closed tickets regenerates automatically instead of needing the manual "take either side + rerun `make docs-registry`" resolution — that manual path still works and is still the fallback if the driver isn't installed. **This driver regenerates only after a local `git merge` run through your own worktree: the post-merge hook, or, for a merge that stopped on another conflict and is finished with `git commit`, the post-commit hook (installed by `make install-hooks`; rerun it once per clone to pick up hook changes). Rebase and cherry-pick keep one side and never regenerate; only the CI no-drift test (`tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`) catches that, so run `make docs-registry` after either. The driver also has no effect on GitHub's own server-side PR merge-ref computation** (`refs/pull/N/merge`), which never sees your local `.git/config` driver registration. A `docs/REGISTRY.yaml`-only PR going `CONFLICTING` is expected and normal in that case, not a sign the driver failed — fetch and merge `origin/main` locally (where the driver *does* apply) and push, same as any other conflict.
- **If this ticket was closed by hand-orchestration (reading the ticket, editing code, running tests, without invoking the `Workflow` tool) rather than the formal multi-agent `implement-ticket.js` pipeline: record its own run + event coverage yourself** — the pipeline's own auto-recording never ran, so nothing else will do this for you (confirmed real, ongoing gap: `TCK-20260903-HAND-ORCHESTRATED-TICKETS-MISSING-MONITORING-COVERAGE`). Use `tools/agent-monitoring/record_hand_orchestrated_closure.py` (one call, auto-fills the shared `run_id`/`execution_id`/`provider`/`ticket_id`/`seq` fields). **This call already appends the `agent-working/tickets/working_log.csv` row itself** (via `append_working_log_row()` internally) — do not also follow the `append_working_log_row()` bullet above for this same ticket close, or the row is written twice (the tool refuses and exits non-zero if it detects that a row for this exact `(ticket_id, title)` already exists, rather than silently duplicating it — see `TCK-20260914-DONE-CHECKER-UNREACHABLE-FROM-HAND-ORCHESTRATED-CLOSURE`):
  ```
  python3 tools/agent-monitoring/record_hand_orchestrated_closure.py --ticket-id <TCK-ID> --tier <hotfix|standard|epic> --path-reason <pipeline_unavailable|native_port_blocked|small_change|owner_directed|batch_hand_close|investigation_only|other> --events '[{"phase":"Scope","status":"ok","summary":"..."},{"phase":"Implement","status":"ok","summary":"..."},{"phase":"Test","status":"ok","summary":"..."},{"phase":"Parity","status":"skipped","skip_reason":"condition_false","summary":"..."},{"phase":"Verify","status":"ok","summary":"..."},{"phase":"Finalize","status":"ok","summary":"..."}]'
  ```
  After the planner's PR review comment exists, record it: `python3 tools/agent-monitoring/record_review.py --ticket-id <TCK-ID> --review-ref <PR#>#<comment id>` (standard tier; without it Review stays skipped).
  (or call `record_run.py`/`record_events.py` directly if you need finer control — that path does not append the working_log row, so the bullet above still applies). Monitoring write failure must never fail the workflow, same as the formal pipeline's own rule. To run done-checker's static conditions by hand (e.g. after a hand-orchestrated Finalize), `python3 tools/gate_checks/done_checker_static.py --ticket-id <TCK-ID>` now has a real CLI (`TCK-20260914-DONE-CHECKER-UNREACHABLE-FROM-HAND-ORCHESTRATED-CLOSURE`) — it prints a readable PASS/FAIL per condition and exits non-zero on any FAIL; the working-log row, docs-coverage, staging-artifacts and migration checks only report (WARN).
  `record_hand_orchestrated_closure.py --path-reason owner_directed` needs `--path-note "<why>"`: without a note the tool refuses the closure.
- **Also run the mechanism-registry changed-code advisory** (`TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE`): `python3 tools/mechanism_registry/mechanism_registry_changed_code_check.py --ticket-id <TCK-ID>` — flags a mechanism whose `implemented_by`-cited code changed in this ticket's own commits (or is still uncommitted in the working tree) without the mechanism's own registry entry changing too. **Non-blocking, report-only, no exit-code implication** — read what it prints, judge for yourself whether the named mechanism's entry needs a look, and close regardless of what it says. Safe to run before or after your own final closing commit (it checks the working tree too). Reachable only via this manual step for a hand-orchestrated close — `implement-ticket.js`'s own Finalize runs the same check automatically for the pipeline path.
````
