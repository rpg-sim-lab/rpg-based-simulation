---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS
artifact_type: plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Plan: the kit's mypy part

Checked by the planner before writing: `--explicit-package-bases` gives `tools.sessions.headless_sandbox` and leaves src names unchanged; `python3 -m codebase.gates.mypy_gate --mypy-output FILE` drops baseline errors (any line number) and keeps new ones, for tools files too; `classify.analyze` accepts a kit with both commands.

## 1. `tools/sessions/host_queue/worker_check_kit.sh`, only the `MYPY_WANT` block
1. Add `--explicit-package-bases --no-error-summary` to the mypy command. Keep its output in `$job/mypy.log` and its code in `mypy_rc`.
2. When `mypy_rc` is 0 or 1: a second step with the same `rpg_host_gate`, `systemd-run` and `bwrap` lines as the other steps, running `python3 -B -m codebase.gates.mypy_gate --mypy-output "$job/mypy.log"` into `$job/mypy_new.log`. Its return code becomes `mypy_rc` (0 nothing new, 1 new errors, 2 could not run).
3. When mypy ended with any other code: keep that code, do not filter, and print the tail of `mypy.log`, so a broken check is never read as a pass.
4. Print the tail of the log that decided the code, and say in the `--- mypy` line that known errors of the baseline are left out when the filter ran.
5. Respect the kit's header rules: no command substitution, no helper functions, no arrays of options.
6. If the commit has no `codebase/gates/mypy_gate.py`, the filter fails with a code other than 0. That is wanted; add no fallback.
7. Added at build: the filter step also binds `$job/mypy.log` read-only, because a job folder under `/tmp` is hidden by the private `/tmp`.
8. Added by ruling 7: mypy code 1 with no `: error:` line in `mypy.log` (a missing module) becomes 2 and goes through step 3. Tested with a committed stand-in `mypy.py` in the scratch repository.

## 2. `tests/tools/test_worker_check_kit.py`
In the scratch repository of the `job` fixture or a second small fixture:
- a package `tools/pkg/` with `__init__.py`, no `tools/__init__.py`, and two modules that import by the full name `tools.pkg...`;
- a stand-in `codebase/gates/mypy_gate.py` (with the `__init__.py` files it needs) that drops lines listed in a small known-errors file and returns 0 or 1. The real gate has its own tests; do not copy it.
Tests, all `needs_bwrap`, skipped when mypy is not installed for `sys.executable`:
- a clean `tools/pkg` file gives `mypy=0` (fails with "found twice" on the old kit; see this red before the kit change);
- a file whose only error is known gives `mypy=0`; one new error gives `mypy=1` and the console shows only the new row;
- a file mypy cannot parse (syntax error, mypy rc 2) gives a verdict that is not 0 and the filter does not run.
`test_the_planner_path_reader_accepts_the_kit` must stay green unchanged.

## 3. `docs/guides/host_queue.md`, "The worker check kit"
One sentence: the mypy part leaves out errors that are in the committed baseline, and a code of 2 or more means nothing was checked.

## 4. Ticket
Fill Implementation Notes, Test Summary (with real numbers), Files Changed and Completion Summary. Leave the ticket in `inprogress/`; the planner closes it.

## Not in this step
No live queue job, no install beside the queue scripts, no push.
