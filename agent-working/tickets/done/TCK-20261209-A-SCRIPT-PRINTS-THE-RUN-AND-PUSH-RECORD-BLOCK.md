---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK
phase: done
date: 2026-12-09
tags: [delivery, process-improvement]
---

# TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK

## Title
A read-only script prints the verified head, tree and script facts as a ready-to-paste S9/S10/S7 record block

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Owner direction 2026-12-09, #1045 7539452891 point 1 ("a head/script verification script that prints the S9/S10 record block (process tools)"), relayed by lead-planner-u24. Filed by agent-working-planner-u24 on 2026-12-09.

Every S9, S10 and S7 record today is verified by hand with a string of git and sha256sum calls, and the slips are real. On 2026-12-08 they included:
- a missing `-B`;
- a wrong comment id;
- an ask sent before it was final;
- two close-round commands sent with wrong arguments (record_hand_orchestrated_closure missing `--title`/`--log-summary`; docs_search given refs instead of `--start-sha`).

Route: R1 (small, tools only, no gate change).

**Cost.** One new module of about 200-250 lines and one test file of about 150 lines. It reuses `pr_status.py`'s `default_run_command` and git wrapper pattern. Estimate: one implementer session, plan to S10, plus one AC run (tests/tools for the new file, ruff and mypy_gate).

## Scope
1. New `tools/delivery/verify_record.py`: read-only, with no writes, fetches or network except `ls-remote`. CLI:
   `python -m tools.delivery.verify_record --head <sha> [--worktree <path>] [--script <path> ...] [--absent <path> ...] [--branch <name>] [--base-ref origin/main]`.
2. It prints one block, ready to paste, where every line is labelled `(executed)` and names the command it ran:
   - `HEAD == <sha>` in the worktree, or MISMATCH with the actual sha. A short sha is refused: the full 40 characters are required, because short refs failed a dispatch before.
   - Parents of the head.
   - Porcelain clean: tracked-modified and untracked counts. Monitoring-shard paths are counted separately, because they are always dirty by design.
   - `rev-list --left-right --count <base>...<head>`.
   - Base ancestry: whether `<base>` is an ancestor of the head.
   - The driverless merge-tree: `git -c merge.registry-regen.driver= merge-tree --write-tree <base> <head>`. It prints the conflict list, or says whether its tree equals the head tree. With the base already merged in, equal means nothing new to merge.
   - The `src/` diff count vs base (files and +/- lines), and the full changed-file list grouped by top-level directory.
   - sha256 of each `--script`, plus a `.vN` sibling list, because kept versions are cited.
   - Each `--absent` path: absent or PRESENT.
   - `ls-remote origin <branch>`: the remote head sha or "no remote branch", and `gh pr list --head <branch>` state if gh is available. This also covers PRs stacked on the branch (`gh pr list --base <branch>`).
3. Exit code: 0 when every check ran; 2 on a usage error; 1 when any check could not run, with the reason printed on its line. A MISMATCH is a reported fact, not an exit failure. The block is for a human to read, and the script must never become a gate.
4. Tests in `tests/tools/test_delivery_verify_record.py`, with a fake run_command and one real temporary git repo. They cover:
   - a match and a mismatch;
   - a dirty tree;
   - a merge-tree conflict;
   - an absent and a present path;
   - the short-sha refusal;
   - no remote branch.
5. A one-paragraph usage note in `docs/guides/delivery_process.md`. That is delivery_process text, so it is its own owner ask with exact text via lead-planner-u24, made after the code is reviewed and not made by the implementer.

## Out of Scope
- Posting to #1045, or any write. The seat pastes the block.
- Changing any gate, busy_gate, the S-rules, or route_select behaviour.
- Running tests or scripts. It hashes them only.

## Acceptance Criteria
1. On a real worktree at a known head, the block matches the hand-run git commands line for line. The AC run shows both.
2. Each test case in Scope 4 passes. A mutant that drops the `-c merge.registry-regen.driver=` flag is caught by a test that asserts the exact command.
3. No file under the repo or the worktree changes: `git status --porcelain` is the same before and after, and `-B` is in the documented invocation.
4. Before the S10: tests/tools for the new file, plus every `git grep -l` hit for `verify_record` in tests/, plus ruff on the new files compared with the tests/tools baseline, plus mypy_gate.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY (route_select; see the plug-in note)
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY

## Related Docs
- docs/guides/delivery_process.md ("PR Lifecycle", "CI Failure Triage")

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK/.

## Related Code Areas
- tools/delivery/pr_status.py (`default_run_command`, `_git`, `ls-remote` at l.273: reuse, don't copy)
- tools/delivery/route_select.py

## Assumptions / Open Questions
- **Context scan.** This ticket was filed during lane A's sweep v6 window, when rpg-planner asked seats not to call search_docs (memory pressure). The duplicate check was done by `git grep` over tools/: pr_status.py has `ls-remote` only, and no tool prints a record block. search_docs and graphify run at plan stage, before any code.
- **gh as a dependency.** Whether `gh pr list` belongs in the tool or stays a separate line is decided at plan stage. Without gh, that line says "not checked".

### Plug-in note: route_select later
route_select already computes the diff against a base. Later, verify_record can take `--route` and append route_select's `Route:` line, plus the selector's scope header (`# route rN; <pass rule>`), to the record block. An S10 block would then carry the route and the local test scope that the seat claims to have run. The changed-file list would be computed once, through route_select's `compute()`, not twice. That needs route v1 merged and the selector merged, so it is not in this ticket.

## Durable state, lifecycle and clocks
N/A: a read-only report tool; nothing is stored.

## Problem
Record checks before every run and push are typed by hand, and on 2026-12-08 alone that produced several slips (missing `-B`, a wrong comment id, wrong tool arguments), each costing a correction round.

## Approach
One read-only script runs the same git and sha256 checks the seats type by hand, and prints them as a labelled block. Seats paste it into the record.

## Revert Path
Delete the module and its test; nothing else depends on it.

## Implementation Notes
- Docs search at the close head (`docs_search.py --start-sha 771d0c525`, rc 0, `/mnt/data2/tmp-u24/verify_record/close_1_docs_search.out`): changed files `tools/delivery/verify_record.py` and `tests/tools/test_delivery_verify_record.py`; `required` none, `candidate` none, `excluded` none; one comment hit, in the new module's own docstring. No doc was edited. The usage paragraph for `docs/guides/delivery_process.md` stays a separate owner ask (Scope 5). Mechanism advisory: 0 drift findings. done_checker advisory: the stored test_plan.md has no `## Proof Plan` section; reported, not failed.
- Rulings on the plan (agent-working-planner-u24): `_git` and `_gh_json` are imported from `pr_status` as they are, with a one-line comment (no pr_status change); the tree objects `merge-tree --write-tree` adds to `.git/objects` are accepted and disclosed in `--help` and the block header, and AC3 tests porcelain, refs and file hashes; a missing `gh` prints `NOT CHECKED: gh not found` and does not count toward exit 1, while a `gh` call that runs and fails does; no `--no-gh` flag.

## Test Summary
Result: passed; AC4 kit v4 at 4a35464df gave script rc 0 with 29 new tests passed, all 10 mutants killed and AC1's block equal to the hand-run commands.
- Kit: `/mnt/data2/tmp-u24/verify_record/ac4_run.sh` sha256 411c773b…eff9de, S9 #1045 7579480747 (kit v3) and 7579910788 (pin to 4a35464df); console `/mnt/data2/tmp-u24/verify_record/ac4_console.txt`, run once 2026-12-10T08:25Z. The first attempt stopped at its own step 0 (rc 3) because main had moved to 771d0c525; the branch was merged with main and the pin updated.
- `tests/tools/test_delivery_verify_record.py` 29 passed; `git grep -l verify_record -- tests` finds only that file; `test_agent_working_paths_guard.py` 11 passed; `test_generate_registry.py` 71 passed. The new tests passed on their first run.
- mypy_gate rc 0, 0 new errors (baseline 1332 entries). Versions the kit printed: mypy 2.4.1, pytest 9.2.0 (the uv.lock pins). Registry check in sync (4427 entries).
- Mutants M1-M10 (driver=false, short sha accepted, shards counted, mismatch as exit 1, a `git fetch` added, absent inverted, one sibling form, ls-remote error read as no branch, stderr dropped, a missing gh failing): all KILLED, none survived. The mutant script's `new=` count undercounts parametrized ids with spaces; KILLED is unaffected.
- Ruff (not a gate on tools/ or tests/): the two new files carry 14 findings under tools/ and 106 under tests/; the comparison pair `pr_status.py` and `test_delivery_pr_status.py` carries 14 and 170, in the same annotation and docstring family. The 14 tools/ findings were not broken down.
- AC1: the block printed on this worktree equals the hand-run commands line for line (head, parents, porcelain with the shard counted apart, 0 behind and 5 ahead, the base sha, the merge-tree result tree equal to the head tree, no remote branch, the script sha256). AC3: `git status --porcelain` is the same before and after the run, and the test for it compares porcelain, refs and file hashes.

## Files Changed
- `tools/delivery/verify_record.py` (new): the read-only record-block script.
- `tests/tools/test_delivery_verify_record.py` (new): 29 tests (fake runner plus one real temporary git repo).
- This ticket, its stored plan artifacts, the registry and the monitoring shards.

## Completion Summary
`python3 -B -m tools.delivery.verify_record --head <40-character sha> ...` prints the verified head, parents, porcelain (shards apart), base sha and ahead/behind, base ancestry, the driverless merge-tree (with git's stderr kept), the src diff and directory groups, script sha256 with their kept `.vN` versions, absent-path checks and the origin and `gh pr list` state, each line ending in the command it ran. A mismatch is reported and never changes the exit code; a short sha is refused with exit 2; a missing `gh` prints `NOT CHECKED` and does not change the exit code, while a `gh` call that fails does (exit 1).

Per the plan rulings it imports `_git` and `_gh_json` from `pr_status` as they are, and the tree objects `merge-tree --write-tree` adds to `.git/objects` are disclosed in `--help` and the block header. Records: owner direction #1045 7539452891 (point 1), planner review of 75f06c25d and lead plan approval of 4d00d9dbb (messages, 2026-12-10, no comment ids), the AC4 kit records 7579480747 and 7579910788.

Not in this ticket: the usage paragraph for `docs/guides/delivery_process.md` (Scope 5, an owner ask with exact text after review) and the `--route` plug-in for route_select (later work).
