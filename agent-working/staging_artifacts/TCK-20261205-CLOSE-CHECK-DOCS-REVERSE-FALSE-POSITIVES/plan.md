---
status: active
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
### Rule (a): generated docs (derived list, AC3)
New `generated_docs(root) -> set[str]` in post_close_check.py, read from the PR head tree, no hand list:
1. Walk `tools/**/*.py` (skipping `__pycache__`); `ast.parse` each. A module-level assignment whose target name matches `_?[A-Z_]*OUTPUT[A-Z_]*` and whose value is a `/`-chain of string constants and names starting with the `"docs"` constant yields that joined path (covers the 6 `_DEFAULT_OUTPUT`/`_COMBINED_DEFAULT_OUTPUT` constants under tools/mechanism_registry and tools/semantic_control_plane today: mechanism_registry_view.md, mechanism_priority_view.md, mechanism_verification_view.md, mechanism_system_rollup_view.md, mechanism_registry.html, territory_control_management_view.md, cross_domain_management_view.md).
2. Modules that print to stdout and are redirected (tools/perf/phase_inventory.py): the regen line `--format md > docs/...md` in the module's own text yields `docs/performance/phase_inventory.md`; the json twin only if it is under docs/.
3. `docs/mechanics/content_usage_matrix.md`: the writer is a test (`tests/unit/content/test_content_usage_matrix.py` l.116 writes it), not a tools/ generator. Decision needed (see section 6): the same AST rule is extended to that one test file, or the doc carries a marker the rule reads. Proposed: read a `Generated from ... by <path>` or `generated dynamically` line? The matrix says "generated dynamically" (l.15) but phase_inventory says "Generated from commit ... by ...": no shared marker today, so a marker rule would need doc edits. Proposed default: the AST rule over `tools/**` plus tests that name the doc as an output path; if the planner prefers, the matrix is the one exemption by marker in a later ticket.
`docs_reverse` subtracts `generated_docs(root)` from `touched`. Accepts only a path that a generator names; a hand-edited doc not named as an output still flags.

### Rule (b): named by any ticket file changed in the same PR
`docs_reverse` gets the PR's changed ticket files (paths under `agent-working/tickets/` in `changed`, any folder: done, todos, inprogress); declared also includes their `Files Changed` and `Related Docs` tokens. Closing tickets stay as today. Only those two sections count (same as the closing tickets).

### Rule (c): folded form, strict
A `Files Changed` / `Related Docs` line may declare `docs/<dir>/` plus bare names (`docs/a/ x.md, y.md` in the corpus: dir prefix, then names). Parse per line: a line holding a `docs/<dir>/` token (a directory entry, trailing slash or a prefix that is an existing docs directory) followed by bare `name.ext` tokens declares `<dir>/<name.ext>`. Only inside the two sections; a bare name on any other line, or a bare name with no directory token on its own line, declares nothing (negative case for AC1). The exact line grammar is fixed from the corpus judgement in `replay_report.md` (judge_reverse_classes.out, 25 docs) before coding; the strict form is the one in the 4 #1057 tickets.

### Forward: Disposition closure (scope 4, AC4)
`_docs_forward` returns `NA (disposition)` when `_disposition(body)` is not None and its status is PASS, matching `_condition_2`; an invalid disposition keeps flagging ("disposition fields invalid").

### Rule 5: the HEADER (scope 5, AC5)
Replace `HEADER` with: "Report-only: nothing here fails the PR. It is not required by branch protection: the SDLC merge rule that would make checks branch-protection-required is deferred with the machine account (owner, #715 6889318166 item 1). This code and its path list come from the PR itself (§28a residual)." The sentence after "Report-only" is the v4 docs sentence as it stands at docs/guides/delivery_process.md l.171-173 (checked, executed read). A test pins: no "owner practice", no bare `M1`, contains "branch protection".

## 3. Files
tools/gate_checks/post_close_check.py; tests/tools/test_post_close_check.py; the ticket and its artifacts; docs/guides/delivery_process.md only if its close-check wording disagrees with the new header (checked at implement); W50 monitoring shards. No src/, no workflow, no owner-gated path.

## 4. Tests that must also run (git grep on tests/ for post_close_check)
test_post_close_check.py plus every other tests/ file naming the module, found by `git grep -l post_close_check -- tests` at implement time, plus `tests/static/test_ci_step_summary_reporting.py` if the workflow step text is touched (it is not).

## 5. Replay (AC2, after code, needs its own S9 and a host GO)
Same 50 commits, start sha 183db2e9c, new kit on an evidence branch (never in a main PR). Report before/after: expect 7 PRs and about 47 docs clear on condition 5 reverse, #1001 clears on forward, the 10 real-gap PRs still flag. Mismatch is reported, not tuned away.

## 6. Open items for the planner
1. content_usage_matrix.md: AST rule over test writers, or a marker (above).
2. Folded-line grammar: confirm from `judge_reverse_classes.out`, which lives under /mnt/data2/tmp-u24/gate_job_replay (kept); I read it before coding.
3. Does rule (b) include ticket files in `todos/` (ride-along filings)? Proposed yes: any ticket file changed in the PR.
4. Header wording: the v4 sentence is taken verbatim from docs/guides/delivery_process.md l.172-173 (done above); confirm only the surrounding words.

## 7. Revert path
Revert the PR; the check returns to the noisier line.
