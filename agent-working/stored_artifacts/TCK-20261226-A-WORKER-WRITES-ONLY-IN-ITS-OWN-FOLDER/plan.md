---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER
artifact_type: plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Plan: a worker writes only in its own folder

Tried by the planner on u24, 2026-12-26: with the list below a commit works, shared config and hooks are read-only, `hr.marked_processes` sees confined processes and `hr.end_processes` ends them, and rpg_light.sh runs.

## 1. New module `tools/sessions/headless_sandbox.py`
- `class HostPaths` (frozen dataclass): `writable: tuple[str, ...]`, `read_only: tuple[str, ...]` (both may hold `~` and globs).
- `sandbox_argv(worktree, run_folder, git_common, host, home) -> list[str]`: pure, builds `bwrap` options in this order (a later mount wins):
  1. `--ro-bind / /`, `--dev-bind /dev /dev`, `--proc /proc`, `--die-with-parent`
  2. `--bind`: the worktree; `<git_common>/objects`, `refs`, `logs`, `session-roles`, `agent-monitoring` (if present) and `worktrees/<name>` (take the real folder from `git rev-parse --absolute-git-dir` in the worktree, not from its name); the host's `writable` paths that exist
  3. `--bind <run_folder>/tmp /tmp`. If the worktree or the run folder is itself under /tmp (tests), bind those after it.
  4. `--bind <run_folder>/claude.json ~/.claude.json`: a copy made by `write_run_files`, mode 600. The real file is replaced by rename by other sessions, which a file mount cannot follow. Skip when the real one is missing.
  5. `--ro-bind`: the host's `read_only` paths that exist, and the worktree's `.git` file
  6. `--`
- Do not use `--unshare-*`: `stop` finds processes through /proc.
- Resolve every path (`Path.resolve()`) before it becomes a mount: on ubuntu the repository's home path is a symlink into /data. One test with a symlinked worktree.
- `check_sandbox() -> None`: run `bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc true`; raise `hr.RunRefused` with its stderr when it is missing or fails.

## 2. Wiring
- `headless_supervisor.claim_and_prepare`: call `check_sandbox()` before `hr.claim`.
- `supervise`: argv = sandbox_argv(...) + worker_argv(...). `timeout` stays inside, so its rc 124 still arrives.
- `write_run_files`: make `tmp/` and the claude.json copy. When the run closes, delete the copy.
- `headless_prune` must also remove `tmp/`; check it handles a folder tree and add a test if it does not.
- `worker_env`: set `TMPDIR=/tmp` and `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=gc.auto`, `GIT_CONFIG_VALUE_0=0` (automatic git cleanup writes to the shared folder).

## 3. `limits.yaml` (the PLANNER writes this file; read it, do not edit it)
`hosts.<tag>`: `max_open_runs`, `worker_env`, `writable`, `read_only`. `max_open_runs_per_planner: 1`. The tag is `host_names[hostname]` from `registries/session_project.yaml`, else the hostname; reuse `host_tag(root)` in `tools/delivery/host_test_caps.py`. An unknown host is refused with its tag in the message. `load_limits` keeps its signature; `Limits` gets `sandbox: HostPaths` and `max_open_runs_per_planner`.
Update every reader (search `load_limits`, `worker_env`, `max_open_runs_per_host` in tools/ and tests/, also `validate.py`).

## 4. Start checks
- In `claim_and_prepare`: refuse unless `request.planner` is in `role.accepts_dispatch_from`; map a numbered seat (`-2`) to its base role first.
- In `hr.claim`: refuse when the planner has as many open runs as `max_open_runs_per_planner`.
- `host_lead_for`: from the host tag: `u24desktop` -> `lead-planner-u24`, else `lead-planner`. rpg-implementer and testing-implementer run on u24 without a suffix, so the role name gives the wrong lead today.

## Scope guards
No edit under `.claude/`, `registries/`, `CLAUDE.md` or `guard.py`. No flag or variable that turns the sandbox off. Search the readers of every field you rename.

## Found by the first run (2026-12-26, no change made)
- Tests on CI or in a tmp repository have an unlisted host: patch the host tag in the test fixtures. The code itself refuses an unlisted host.
- `test_session_headless_runs.py` and the fourth-open-run test in `_end.py` claim several runs with one planner: pass the per-planner limit as an argument of `hr.claim` and give those tests a high value, plus one new test with the value 1.
- The host lead asserted there depends on the host tag: patch it.
