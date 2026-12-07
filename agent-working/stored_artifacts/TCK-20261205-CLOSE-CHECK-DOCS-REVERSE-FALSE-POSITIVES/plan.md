---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
artifact_type: plan
tags: [ai, governance]
---

# Plan: the close check's docs lines (condition 5)

Plan stage only; no code written. Base: origin/main 40f51a393. All code is in `tools/gate_checks/post_close_check.py` and `tests/tools/test_post_close_check.py`; nothing in `done_checker_static.py` changes (it is the in-repo done checker with its own reverse rule and is out of scope).

## 1. What the code does today (read, not run)
- `docs_reverse(root, closing, changed)` (l.259): touched = changed `docs/` paths minus `dcs._GENERATED_DOCS_EXCLUDED_FROM_REVERSE_CHECK` (just `docs/REGISTRY.yaml`); declared = the `docs/...` tokens (`_DOCS_PROSE_TOKEN_RE = docs/[^\s`]+`) in the closing tickets' `## Files Changed` and `## Related Docs`; flag = touched paths no declared token covers (`_path_touched` prefix rule only for a trailing-slash directory entry).
- `_docs_forward` (l.239): tier hotfix/epic NA; else reads `investigation.md` `## Docs Requiring Update`; flags a missing or unchanged doc. It never looks at a `## Disposition` closure (`_condition_2` does, l.217-231).
- `HEADER` (l.74) text: "Required checks are required by owner practice while M1 is deferred, not by this job."

## 2. Changes (per ticket scope item)
### Rule (a): generated docs (derived list, AC3) [planner D1]
New `generated_docs(root) -> set[str]` in post_close_check.py, read from the PR head tree, no hand list, from `tools/**` only (tests are not scanned):
1. `ast.parse` each `tools/**/*.py` (skip `__pycache__`). A module-level assignment whose target name matches `_?[A-Z_]*OUTPUT[A-Z_]*` and whose value is a `/`-chain of string constants and names starting with the `"docs"` constant yields that joined path. Today that is 7 outputs: docs/brainstorm/{mechanism_registry_view,mechanism_priority_view,mechanism_verification_view,mechanism_system_rollup_view}.md, mechanism_registry.html, territory_control_management_view.md, cross_domain_management_view.md.
2. `tools/perf/phase_inventory.py`: the regen-command rule: a `--format md > docs/<path>.md` span in the module's own text yields docs/performance/phase_inventory.md.
3. `docs/mechanics/content_usage_matrix.md` is NOT covered: it is written by a test through a local `output_path`, which no tools/ rule sees. It keeps flagging; it is a stated known gap with its own count in the replay. If any of the 7 false-positive PRs stays flagged only because of it, that is reported, not tuned for. Cited: TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN (rpg-planner, commit 683b3beaa on rpg-planner-tickets-11, not yet on main). Its fix moves the write into a separate regenerate tool; if that tool lands under tools/ with a module-level `*OUTPUT*` constant, the derived rule picks the matrix up with no change here. Nothing here depends on it, and rpg's files are not touched.
`docs_reverse` subtracts `generated_docs(root)` from `touched`. A hand-edited doc not named as an output still flags.
Known gap (R1, same class as the §28a residual): the list is read from the PR head, so a PR could add a generator constant naming its own doc and exempt it. Stated in the ticket's Known gaps and the PR body; not fixed here.

### Rule (b): named by any ticket file changed in the same PR [planner D2]
`docs_reverse` takes the PR's changed ticket files: every path under `agent-working/tickets/` in `changed`, any folder (done, todos, inprogress, backlogs). Each is read only if it exists at head; a ticket file deleted in the PR declares nothing. Only its `## Files Changed` and `## Related Docs` sections count, parsed exactly as for a closing ticket. Closing tickets stay as today.

### Rule (c): folded form, strict grammar [planner D3]
Corpus shape (the one real docs example in the replay, #1057, TCK-20261201-PLAN-AND-PARKED-EPIC-STATUS-MATCHES-WHAT-SHIPPED, `## Files Changed` line 1, verbatim):
`- docs/plans/agent_infrastructure/: github_delivery_process/plan.md, AI_FIRST_SDLC_DECISION_SUMMARY.md, agent_working_direction.md, plans_tracking.md, and in ai_first_hardening_epics/: telemetry_retention_epic.md, agent_evaluation_foundation_experiment.md, standalone_items.md, governance_capability_policy_epic.md, guardrail_enforcement_epic.md`
Other lines in that ticket and in its siblings are plain one-path-per-line or non-docs folded lines (`.claude/agents/...: session-rpg-designer.md, ...`, not under docs/); those need no new rule. 25 flagged docs across the replay were judged this shape; I re-derive the per-PR count from judge_reverse_classes.out before coding and state it in Implementation Notes.
Grammar, applied only inside `## Files Changed` and `## Related Docs`:
- A line, after an optional list marker, is `docs/<dir>/:` (a `docs/` path ending in `/:`), then items separated by commas.
- An item is a name or relative path with a file extension (`[A-Za-z0-9_./-]+\.(md|yaml|yml|json|html)`), no spaces; it declares `docs/<dir>/<item>`.
- `and in <sub>/:` (after a comma) switches the prefix to `docs/<dir>/<sub>/` for the items after it.
- Anything else on the line (prose, an item with a space) declares nothing. A bare name on another line, or in another section, declares nothing.

### Forward: Disposition closure (scope 4, AC4)
`_docs_forward` returns `NA (disposition)` when `_disposition(body)` is not None and its status is PASS, matching `_condition_2`; an invalid disposition keeps flagging ("disposition fields invalid").

### Rule 5: the HEADER (scope 5, AC5) [planner D4]
Replace only the offending sentence; every other word stays byte-equal.
- Old (l.74-75): "Report-only: nothing here fails the PR. Required checks are required by owner practice while M1 is deferred, not by this job. This code and its path list come from the PR itself (§28a residual)."
- New: "Report-only: nothing here fails the PR. It is not required by branch protection: the SDLC merge rule that would make checks branch-protection-required is deferred with the machine account (owner, #715 6889318166 item 1). This code and its path list come from the PR itself (§28a residual)."
The inserted sentence is the v4 docs sentence (docs/guides/delivery_process.md l.171-173, executed read). Implementation Notes quote the old and new header. A test pins no "owner practice", no bare `M1`, and "branch protection" present.

## 3. Files
tools/gate_checks/post_close_check.py; tests/tools/test_post_close_check.py; the ticket and its artifacts; docs/guides/delivery_process.md only if its close-check wording disagrees with the new header (checked at implement); W50 monitoring shards. No src/, no workflow, no owner-gated path.

## 4. Tests that must also run (R3)
Before the S10: test_post_close_check.py; every hit of `git grep -l post_close_check -- tests`; the tests of done_checker_static that name the helpers this file imports (`git grep -l done_checker_static -- tests`); the session_* hits for the route ticket (`git grep -l "session_roles.yaml\|tools.sessions" -- tests`); ruff and mypy on the changed files (venv-sync2, read-only); plus `tests/static/test_ci_step_summary_reporting.py` if the workflow step text is touched (it is not).

## 5. Replay (AC2, after code, needs its own S9 and a host GO)
Same 50 commits, start sha 183db2e9c, new kit on an evidence branch (never in a main PR). Report before/after: expect 7 PRs and about 47 docs clear on condition 5 reverse, #1001 clears on forward, the 10 real-gap PRs still flag. Mismatch is reported, not tuned away.

## 6. Open items for the planner
Resolved by the planner's review (planner_plan_review_df0024a1e.md): D1 tools/** only, content_usage_matrix a known gap; D2 any ticket file at head; D3 strict grammar, quoted above; D4 only the offending sentence. R1 is the head-read known gap (rule (a)); R2: the 7th shape ("named elsewhere in the closing ticket") stays out of scope and its count is given after the replay; R3: see section 4.

## 7. Revert path
Revert the PR; the check returns to the noisier line.


### Rule (c) amended: grammar v2 (written 2026-12-07, after the lead's condition (1); #1045 7476557240)
Rule (c) v1 above was fixed from #1057 alone. The AC2 rerun at kit ec88c2649 left #1015, #1052, #1026, #995 and #1020 flagged on folded shapes it does not cover. The planner collected the corpus first (`/mnt/data2/tmp-u24/close_check_docs/folded_corpus.md`, sha256 60319ab1a050835697143ed0ea43ed5c40c7cb09ce18b40245ac924b1680da7f) and posted grammar v2 before any code. No replay output shaped it. v1 (`folded_docs`) is unchanged; v2 is the new `docs_context_docs`, unioned in `_declared_docs`, in `## Files Changed` and `## Related Docs` only. Rules, as posted:
1. v1 stays.
2. A `docs:` / `docs/:` token opens a docs context (line start or mid-line), running to the next `. <word>:` or the line end; a context item `<dir>/<name>.<ext>` declares `docs/<dir>/<name>.<ext>`.
3. Directory carry: a full `docs/<dir>/<name>.<ext>` token anywhere, or a context item with a directory, sets the directory; a following bare `<name>.<ext>` in the same group (`;` ends it) declares under it. A bare name with no directory declares nothing.
4. Balanced `( ... )` notes and `§...` marks are removed, then items split on `,`, `;` and ` and `. List markers and `**label:**` are ignored.
5. Stopping rule: names without an extension, shorthand (`ch04`, `mechanics/03 and 04`), counts (`four files in plans/architecture`) and `.json` alone declare nothing. Known gap: authors should write paths. #1022 stays flagged (rule (b), approved D2).
