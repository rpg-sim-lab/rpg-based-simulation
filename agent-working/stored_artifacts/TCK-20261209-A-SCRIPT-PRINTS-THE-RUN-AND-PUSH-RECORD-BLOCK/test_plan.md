---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan

File: `tests/tools/test_delivery_verify_record.py`. Fake `run_command` that records every argv and returns canned results; plus one real temporary git repo (init, commits, a second branch) for the merge-tree and porcelain cases. No network, no `gh`, no src import.

## Scope 4 cases
1. Match: HEAD equals `--head`; line says `HEAD == <sha>`, exit 0.
2. Mismatch: HEAD differs; line says `MISMATCH` with the actual sha; exit stays 0.
3. Dirty tree: a tracked change and an untracked file; counts correct; monitoring-shard paths counted apart and not in the main counts.
4. Merge-tree conflict (real repo, two branches editing one file, also `docs/REGISTRY.yaml`): the conflicted paths are listed; a clean merge prints "equals the head tree" when the base is already in the head.
5. `--absent`: a missing path prints ABSENT, an existing one PRESENT, exit 0.
6. Short sha (7 chars, 39 chars, 40 non-hex, uppercase hex): refused with exit 2, and the fake runner recorded no command.
7. No remote branch: `ls-remote` returns empty; line says `no remote branch`; the `gh` lines still run or degrade.

## Beyond Scope 4
8. Exact merge-tree command: the recorded argv equals `["git", "-C", wt, "-c", "merge.registry-regen.driver=", "merge-tree", "--write-tree", base, head]` (catches the dropped-flag mutant).
9. AC3: in the real repo, `git status --porcelain` and `git for-each-ref` output are equal before and after a full run, and the work tree files are byte-identical (hash walk of tracked files).
10. Read-only allowlist: every recorded git argv has a subcommand in {rev-parse, rev-list, status, merge-base, merge-tree, diff, ls-remote} and none is `fetch`, `checkout`, `switch`, `add`, `update-ref`, `gc`; gh calls are `pr list` only.
11. Every block line carries `(executed`, and a line that could not run says `NOT CHECKED` and the command.
12. Exit codes: a runner failing one command gives exit 1 with the reason on its line; all ok gives 0; a mismatch alone gives 0.
13. `.vN` siblings: both `name.v4.sh` and `name.py.v1` forms are found with sha256, sorted by N; a file without siblings prints "none kept".
14. sha256 of a `--script` equals `hashlib` over its bytes.
15. `gh` degrade: no `gh` on PATH prints `NOT CHECKED: gh not found` and the exit stays 0; a `gh` call that runs and fails prints `NOT CHECKED: <reason>` and exits 1; `gh pr list --base` result shows stacked PRs.
16. Base ancestry both ways (ancestor, not ancestor), and the resolved base sha is printed.
17. src diff counts: files and +/- from a canned `--numstat`; grouping by top-level directory.

## Mutants (killed only if the failing set grows over M0)
- M1 drop `-c merge.registry-regen.driver=` (test 8).
- M2 accept a short sha (test 6).
- M3 count monitoring shards in the dirty counts (test 3).
- M4 MISMATCH returns exit 1 (test 2).
- M5 add a `git fetch` call (tests 9, 10).
- M6 `--absent` result inverted (test 5).
- M7 drop one of the two sibling name patterns (test 13).
- M8 ls-remote error read as "no remote branch" (test 12).

## AC4 run list (before the S10; S9 and host GO first)
- the new test file;
- every `git grep -l verify_record -- tests` hit;
- `tests/tools/test_agent_working_paths_guard.py`, `tests/tools/test_generate_registry.py`;
- ruff on the two new files against the tests/tools baseline (counts), mypy_gate with `--summary-out`, health check, packages validate, import contracts;
- `generate_registry.py --check` after the last commit;
- AC1: the block on a real worktree at a known head next to the hand-run commands, both printed.

## Additions from the lead's review (code stage)
18. Merge-tree stderr: a REGISTRY conflict whose stderr is `error: cannot run : No such file or directory` shows the conflict path AND that stderr text (first line only); a clean merge shows the equal-tree text and no stderr note.
19. Reuse pin: a test imports `CommandResult, CommandRunner, default_run_command, _git, _gh_json` from `tools.delivery.pr_status` and checks the module uses the same `_git`, `_gh_json` and `default_run_command` objects.
20. Shards alone leave the porcelain line "clean" while their counts are still printed.
