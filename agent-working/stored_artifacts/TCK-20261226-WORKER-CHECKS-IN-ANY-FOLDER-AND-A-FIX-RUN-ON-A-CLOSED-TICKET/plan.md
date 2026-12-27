---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET
artifact_type: plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Plan: worker checks, fix runs on closed tickets, rule text, guide

Starts after TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER is committed on this branch.

## 1. Kit `tools/sessions/host_queue/worker_check_kit.sh`
Read the repository's own copies of the queue scripts under `tools/sessions/host_queue/` (`v6/`) first, not the installed ones; keep their gate and VERDICT form.
- Called: `host_ask.sh <installed kit> <sha> RUFF_WANT=<paths> MYPY_WANT=<paths> TESTS_WANT=<paths> MEASURE_WANT=<script>`; each optional, paths joined with `:`, at least one given. The queue allows only `A-Za-z0-9._/:-` in values, so no test ids.
- Refuse (rc 21, nothing run): a path that is absolute, has `..`, does not exist at the sha; TESTS_WANT outside `tests/`, or `tests` itself (never the whole suite); MEASURE_WANT not a committed `.py`.
- Tree: `git clone -q --shared --no-checkout` of the queue repository into the job folder, then check out the sha (an archive copy fails tests that call git). Remove the tree at the end, keep the logs.
- Each part runs in a `systemd-run --user --scope` with MemoryMax=2G and no swap, inside bubblewrap: all read-only except the job folder. All parts run; the last line is `VERDICT: ruff=<rc|-> mypy=<rc|-> tests=<rc|-> measure=<rc|->` and rc is 0 only when every given part is 0.
- The interpreter comes from `PY` with the u24 value as default. A fresh mypy cache in the job folder.
- Changed in the build: the sandbox's writable folder is `<job folder>/work` (the job folder holds the running kit). `classify.py` reads `bwrap` as a wrapper (known options then `--`), or the planner path refuses the kit; inside it the interpreter is `python3` with `PY`'s folder first on `PATH`, since a variable command word is refused.

## 1b. Ubuntu test script `tools/sessions/worker_tests.sh`
Ubuntu has no host queue and no light script. `worker_tests.sh <worktree> <pytest paths>` runs `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 "$PY" -m pytest <paths> -n 2 -q --basetemp=$WORKER_TEST_TMP/<unique id>` in the worktree, then removes that one folder and returns pytest's rc. `PY` and `WORKER_TEST_TMP` come from the environment. Refuse, running nothing: an unset variable, any option, a path outside `<worktree>/tests/`, `tests` itself, more than one run at a time (a lock file in `$WORKER_TEST_TMP`). Do not pass `-p no:logging`.

## 2. Worker rules (`WORKER_RULES`)
- Replace the refused-command bullet: "After any refused command, stop: report `blocked` with the command and what it was for. Do not repeat it in another form and do not finish the same work with another tool."
- Replace the ruff bullet with the one allowed form, called by full path: `/mnt/data/venv-sync2/bin/ruff check <paths>`. It must not read as an exception to the rule above.
- Add the kit call for tests in other folders, mypy and measurements. The planner approves the job: the worker waits or reports `waiting_host`.
- Remove the bullet "Do not quote refused commands" only if the report call takes them now; else keep it.
- The lines about test, queue and ruff commands differ per host: take them from `hosts.<tag>.check_rules` in `limits.yaml` (already written there; `<worktree>` is filled in as today) and keep the common rules in the code. A test checks that every command those lines name is allowed by that host's permission files.
- Search the old sentence in docs/ and tests/ and change it there too (guide, `test_session_headless_runs.py`).

## 3. Fix run on a closed ticket
`build_pack` looks in `inprogress/`; when it is not there and the phase is `fix`, in `done/` (also one folder down). `start` then requires an OPEN PR whose head branch is the worktree's branch (`gh pr list --head <branch> --state open --json number`); gh failing or none = refused with the reason. The check runs in the planner's process, never in the worker. The pack says: the ticket is closed, correct its Implementation Notes and Test Summary, do not move it, do not run close_ticket.py; the planner does.

## 3b. A missing shared path refuses the start
`sandbox_argv` skips a `writable` host path that does not exist, so a worker would only find out at its first test. Refuse before the claim, naming the path. One exception: a path ending in `.lock` whose folder exists is created empty. `read_only` patterns without a match stay allowed.

## 4. Guide
New section "Before your first worker" in docs/guides/cross_session_messages.md, at most 45 lines: needs (grant on main, clean worktree with main merged and trusted, in-progress ticket, plan.md, rulings file), the start, wait and review commands, the two test routes, what to do on `blocked`, `question`, `waiting_host`, who pushes, limits, stopping the trial (below), and lessons: search the readers of a field before writing the plan; choose tests by searching for changed names; a rulings file must not contradict the worker rules. Update "Limits" and the known-limits lines there: writes are confined now.

Stopping the trial (owner, #1093 8084210641; one day): the owner, lead-planner-u24 or the ubuntu lead may stop it at any time. Critical: lost or overwritten work, a write outside the worker's folder, a worker going around a refused command, a push or merge by a worker, a worker's change breaking main, a worker blocking the host for the seats. The planner then runs `headless_cli runs` and `headless_cli stop <run_id>`, tells its host lead at once, leaves the worktree as it is, and starts no other worker until the owner says so.

## Scope guards
No edit under `registries/`, `.claude/`, `CLAUDE.md`. Do not install the kit under /mnt/data2: the planner does.
