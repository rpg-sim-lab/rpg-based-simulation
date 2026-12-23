---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
phase: done
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED

## Title
R15: generated docs/brainstorm/mechanism_* views stop being committed, and the priority-view test stops rewriting the tracked file

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: dispatched (R15 is first in the owner's order). Measured: the 5 views were edited in 19 of the last 40 src PRs (all 5 in #1185), the merge-conflict class REGISTRY.yaml had before #1171.

## Scope
1. Readers first: list every reader of the 5 views (docs links, tools, tests, search index, Makefile targets) in investigation.md; a link whose target disappears gets the make command instead.
2. Parallel run (contract step 4): CI builds the 5 views and uploads them as an artifact while the committed copies stay, for one week (or until the next 3 mechanism PRs pass), then step 3.
3. `git rm --cached` the 5 files + .gitignore entries, as #1171 did for docs/REGISTRY.yaml.
4. Tests: the "committed file equals generator output" tests become "generator runs on the real yaml and its output passes the view's structural checks"; keep the registry/atlas tests on registries/mechanisms.yaml.
5. Fix tests/unit/tools/test_mechanism_priority_derivation.py::test_make_target_generates_priority_view: it runs the real `make mechanism-priority-view`, rewriting the tracked file before `--check` (always passes, dirties the checkout). Use `make -n` like the verification-view test, or generate into tmp_path.
6. delivery_process.md / any doc naming the views as committed: one line each; rules_in_force row text to lead-planner-u24 at merge.

## Out of Scope
registries/mechanisms.yaml content; the mechanism generators' output format; R13/R14/R16.

## Acceptance Criteria
1. The 5 views are untracked and ignored; `make mechanism-*` still builds each.
2. CI uploads the built views (or the PR states why not, with the reader list showing none needs it).
3. A broken mechanisms.yaml fails a generator test (positive control).
4. The priority-view test no longer writes the tracked/working file (assert git status clean in the test or use tmp_path) and fails when the generator output is wrong.
5. Reader list in investigation.md; no dead link left to a view.
6. Rollback stated: re-track and restore the equality tests.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
tools/mechanism_registry/, tests/unit/tools/test_mechanism_*.py, Makefile, .gitignore, .github/workflows/

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Committed generated views turn every mechanism PR into 5 extra edited files and merge conflicts.

## Approach
Untrack the views, build them on demand and in CI, test the generators instead of the committed copies.

## Revert Path
Re-track the 5 files from the parent commit and restore the equality tests.

## Implementation Notes
Stage A is TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI (its own PR, closes that ticket). The parallel-run window starts at that PR's merge and lasts one week or the next 3 mechanism PRs, whichever comes first. Stage B (this ticket's PR): `git rm --cached` + .gitignore, equality tests -> structural tests, test.yml:722 and route_scope.py:64, doc lines, rules_in_force row text to lead-planner-u24. Each step follows the 7-step contract; record each here.

Stage B (2026-12-23, seven steps of #1093 7884291197):
- Cost: the views were edited in 19 of the last 40 src PRs (ticket request).
- Replacement: `make mechanism-*` locally; CI artifact from mechanism-views.yml.
- Proof, normal and failure: structural tests and the unparseable-registry control.
- Parallel run: five mechanism PRs (#1192, #1206, #1203, #1225, #1232); each main run built all 5 views byte-identical to the committed copies (run ids in investigation.md).
- No loss: reader list in the stage A investigation; no link to a view is left dead outside the generated HTML, which now names the make command beside its sibling links.
- Retire: 5 files untracked and ignored; `make mechanism-registry-html-check` left out of CI; priority view `--check` left out of route_scope.py. The Makefile target stays for a local freshness check.
- Rollback: re-track the 5 files from 21d40906f and restore the equality tests and the two CI lines.
- `registries/mechanisms.yaml`'s header comment still names the views; not edited (content is out of scope and the file is rpg-planner's).

## Test Summary
Head 68887a063, host queue (venv-sync2), `-m "not slow and not extra_slow"`.
- q325: tests/docs + tests/static + tests/architecture 715 passed, 1 skipped, 1 xfailed; naming and ignore-rule set 208 passed, 36 skipped; tests/unit/tools 1714 passed, **1 failed**; ruff rc=1. git status clean after.
- q325 failure text: `tests/unit/tools/test_kit_preflight.py:289: in test_gate_v4_counts_only_python_processes_with_kit_words / assert _gate_busy() is False / E assert True is False`. Line 289 is the check after the test killed its own probe; the first idle check had passed. The branch does not touch the test or the gate it reads.
- q328 ran no test (gate: a light job held rpg-light.lock for longer than the 30 s wait).
- q332: tests/unit/tools/test_kit_preflight.py alone, light jobs locked out: 24 passed, the q325 test among them.
- Cause of the q325 red: consistent with my own light jobs in the same window (04:14-04:18Z), not proven. The test reads live host state (timing and host sensitive); named to testing-planner.
- ruff: the q325 kit linted the whole tests/unit/tools directory, which already has findings on main. Compared against merge base 21d40906f by (code, message, source line): 213, 51, 20, 42, 3 rows on the five changed test files and 4 and 7 on the two changed tools files; one row differs, the missing-docstring finding on a replaced test function in test_mechanism_views_build.py (one out, one in). All other rows are on base. Code-health ratchet on the 7 files: rc=0.

## Files Changed
- .github/workflows/mechanism-views.yml, .github/workflows/test.yml, .gitignore, Makefile
- docs/brainstorm/mechanism_{priority_view.md,registry.html,registry_view.md,system_rollup_view.md,verification_view.md} (untracked)
- docs/plans/mechanism_tier_model_initiative.md
- tests/unit/tools/test_mechanism_{registry,registry_html,registry_view,system_rollup_view,views_build}.py
- tools/mechanism_registry/generate_mechanism_registry_html.py, tools/test_architecture/route_scope.py

## Completion Summary
The five mechanism views are no longer committed: `make mechanism-*` builds them and mechanism-views.yml uploads them as a CI artifact. The tests now check that each generator runs on the real registry and its output has its structure, and that an unparseable registry fails. Rollback: re-track the five files from 21d40906f and restore the equality tests and the two CI lines. Open: testing-planner reviews the test.yml line; the rules_in_force row text goes to lead-planner-u24 at merge; registries/mechanisms.yaml's header comment still names the views.
