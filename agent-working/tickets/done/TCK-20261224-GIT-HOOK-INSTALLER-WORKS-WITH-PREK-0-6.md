---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

## Title
The opt-in git hook installer works with prek 0.6, which registers hooks in git config instead of writing a shim

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Dependabot #1201 moves prek from 0.5.12 to 0.6.1. Its CI job "Tools · a–e" fails 9 tests in tests/codebase/test_code_health_install_git_hooks.py (run 50863339996, job 156990699345). lead-planner asked codebase-planner for the cause on 2026-12-24. It kept prek at 0.5.12 in the code-health batch PR 1 and agreed this ticket.

Cause (codebase-planner, 2026-12-24): with Git 2.54 or newer, prek 0.6.0 (upstream #3126) registers a new repository hook in git config. It no longer writes `.git/hooks/pre-commit`. The CI log shows "Registered `pre-commit` for this repository" on git 2.56.1. `install_git_hooks.py` then reads the missing shim in `guard_shim` and raises FileNotFoundError. On this host (git 2.51) prek 0.6.1 still writes the shim, and 4 of the 23 tests still fail there. In a linked worktree, `prek install` now defaults to `--scope worktree` (#3127). The installer wants the hook shared by every worktree. The control-message test and the ratchet-blocks tests also change behaviour.

**Mechanism decision 2026-12-24 (codebase-planner; scope item 2), read from prek v0.6.1 source (crates/prek/src/cli/install/mod.rs, git_config.rs):**
- prek 0.6 has `prek install --hook-command COMMAND`. In the shim it writes `exec COMMAND hook-impl ...`, and in a config-registered hook it registers `hook.prek-managed-pre-commit.command = "exec COMMAND hook-impl ... --"`. So one launcher covers both forms. The installer stops editing prek's shim text (`guard_shim` and `GUARD_MARKER` insertion are retired).
- The launcher is a small sh script that the installer writes into the shared hooks directory (`git rev-parse --git-path hooks`, absolute; shared by every worktree; never a tracked repo path, because an old branch checked out in a worktree might not have it). Example name: `prek-guard`. It resolves prek the way `find_prek` does, beside the project interpreter and then on PATH. If prek is found it runs `exec "$PREK" "$@"`. Otherwise it prints the one visible skip line and exits 0. The installer passes `--hook-command "sh '<abs path>/prek-guard'"` (quoted).
- Install: `prek install --scope repo --hook-type pre-commit --allow-missing-config --hook-command ...`. `--scope repo` keeps one shared hook from a linked worktree too. On Git < 2.54 prek writes a shim, and on >= 2.54 it registers in git config; the installer detects either (shim marker, or `prek.managedhook` / `hook.prek-managed-pre-commit.*` in config).
- Migration: an existing 0.5 shim that carries our old `GUARD_MARKER` is re-installed in place with `--hook-command` (prek 0.6 updates an existing shim in place). A foreign pre-commit hook is still kept as `.legacy`, as today.
- Uninstall: `prek uninstall --scope repo --hook-type pre-commit`, then remove `prek-guard` only if the installer wrote it (a marker line in the file).
- If the test shows that git does not run a config hook command through the shell, or that `--hook-command` is not honoured in one of the forms, stop and report to codebase-planner. Do not fall back to editing prek's output.

## Scope
1. The installer supports prek 0.6 on Git before and after 2.54: install with `--scope repo` (every worktree shares the hook), and detect a config-registered hook as well as a shim.
2. Keep the safety property of TCK-20261003-PREK-GIT-HOOKS-OPT-IN: a commit never fails because prek or the project environment is missing. With a config-registered hook there is no shim to guard. Choose a mechanism and state it, for example registering our own guarded wrapper command, or keeping a shim by explicit flag if prek offers one.
3. Uninstall removes only what the installer added, in both modes.
4. Tests cover both modes. The git-config mode must run on the host's git, or be skipped with a stated reason where git is older than 2.54. CI (git 2.56) exercises it.
5. Raise the prek pin to 0.6.x in the same PR (lead-planner owns pyproject.toml/uv.lock and reviews the lines), and update `minimum_prek_version` in .pre-commit-config.yaml if needed.

## Out of Scope
- Making the hooks install automatically. They stay opt-in.
- Any change to what the code-health ratchet hook checks.
- Moving the hook config into pyproject.toml (new in prek 0.6).

## Acceptance Criteria
- tests/codebase/test_code_health_install_git_hooks.py passes at prek 0.6.x on this host and in CI.
- With prek removed from the environment, a commit in a repo with the hook installed succeeds and prints the skip line, in both modes.
- A second install changes nothing; uninstall leaves no prek registration or file that this installer added.

## Related Tickets
- TCK-20261003-PREK-GIT-HOOKS-OPT-IN (the installer and its guard)
- TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP (same PR 1 as the other #1201 tool pins)

## Related Docs
- docs/guidelines/python_code_standard.md (code-health hooks)
- codebase/README.md

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/hooks/install_git_hooks.py
- tests/codebase/test_code_health_install_git_hooks.py
- .pre-commit-config.yaml

## Assumptions / Open Questions
- The prek 0.6 release notes are the source for its behaviour (#3126, #3127, #3128). Read the upstream install code before you pick the guard mechanism.

## Durable state, lifecycle and clocks
No simulation state. The installed hook lives in the clone's .git (shared by its worktrees) or in its git config.

## Problem
prek 0.6 on Git 2.54+ registers hooks in git config, so `guard_shim` (codebase/hooks/install_git_hooks.py:87) reads a shim that was never written and the install fails.

## Approach
Install with `--scope repo --hook-command` pointing at a guard launcher in the shared hooks directory, so the missing-prek guard works for both the shim and the config-registered hook.

## Revert Path
Revert the PR and pin prek back to 0.5.12; the hooks are opt-in, so no clone breaks.

## Implementation Notes
- Mechanism as decided above. Read from prek v0.6.1 source and confirmed by probes on git 2.51 (a `git` wrapper that reports another version to prek selects either form): `--hook-command` is honoured in both forms (shim `exec sh <abs>/prek-guard hook-impl ... -- "$@"`; config `hook.prek-managed-pre-commit.command = exec sh <abs>/prek-guard hook-impl ... --`). prek's own default config command is shell syntax (`PREK=...; [ -x ... ] || PREK=prek; exec ...`), so git runs the configured command through a shell; no stop condition was met. A repeated install adds no duplicate `prek.managedHook`; a guarded 0.5 shim is rewritten in place even where git supports config hooks.
- `codebase/hooks/install_git_hooks.py`: writes `prek-guard` (marker line; the prek path found at install time, then PATH; else the old skip line, exit 0) into the shared hooks directory and refuses to overwrite a `prek-guard` without the marker. `installed_form()` detects the shim (prek marker) or the config registration (`prek.managedHook` = pre-commit) and whether it names the launcher. A current hook is left alone (prek is not run); otherwise `prek install --scope repo --hook-type pre-commit --allow-missing-config --hook-command "sh <launcher>"`, then re-detect: if the hook does not name the launcher, `prek uninstall` and the launcher are removed and install fails. `guard_shim`, `GUARD` and `GUARD_MARKER` are retired; prek's output is never edited. Uninstall runs `prek uninstall --scope repo` for either form and removes the launcher only if it carries the marker.
- `minimum_prek_version` in .pre-commit-config.yaml stays 0.5.4: the config uses nothing newer. Only the installer needs the 0.6 flags, and the pin provides them.
- A newer git was not built on this host: a source build costs several CPU-minutes and guild join's measurements have the host today (codebase-planner's limits).
- Pin: prek 0.5.12 -> 0.6.1 in pyproject.toml; `uv lock --upgrade-package prek` with uv 0.14.0 (scratch venv). Only the prek entry and its specifier changed (prek is a single binary wheel, no requirements); revision 5 kept; `uv lock --check --offline` passes with uv 0.11.2 and 0.14.0.
- Docs: docs/guidelines/agent_working_environment.md, "Git hooks (opt-in)": the launcher, the two forms, `--scope repo`, legacy and migration, uninstall. `make knowledge-index-update` was not run (it loads the embedding model, and the host limit today allows only the one test file); run it at the next free slot.

## Test Summary
- tests/codebase/test_code_health_install_git_hooks.py with prek 0.6.1 (scratch venv), git 2.51, one process under `systemd-run --user --scope -p MemoryMax=2G`: 31 passed, 8 skipped. Before the change, same env: 2 failed, 21 passed (the worktree test and the no-config control); CI at git 2.56 failed 9.
- The 8 skips are the config-form commit tests: git 2.51 runs no config-registered hooks (needs 2.54+). Each states that reason. CI (git 2.56) runs them end to end. `test_the_registered_config_command_run_through_a_shell_skips_or_reaches_prek` runs the registered command through `sh -c` as git does, on any git: the skip line and exit 0 with prek removed, prek reached when present. A manual probe confirmed the command reaches prek (prek's own error on an empty config).
- New: every behaviour test runs in both forms (install, second install unchanged including git config, foreign hook kept and runs, other hooks untouched, uninstall leaves no registration/shim/launcher, linked worktree installs once into the shared place, ratchet, staged content, missing environment, missing config, missing prek); migration of a guarded 0.5 shim and a plain prek shim (stay shims, once only) and of a plain config registration (re-pointed, `prek.managedHook` once); an unrecognised hook is removed with the launcher; a foreign `prek-guard` is never overwritten. Controls kept: plain `prek install` blocks a commit without the config (message updated to prek 0.6's "No prek configuration found"); a hook without the launcher and no prek fails the commit.
- Not run here: the config form end to end (needs git 2.54+, CI has 2.56). Nothing was pushed, so CI has not run this branch yet.

## Files Changed
- codebase/hooks/install_git_hooks.py
- tests/codebase/test_code_health_install_git_hooks.py
- pyproject.toml, uv.lock (prek 0.6.1)
- docs/guidelines/agent_working_environment.md
- agent-working/stored_artifacts/TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6/{plan,investigation,test_plan}.md

## Completion Summary
The installer works with prek 0.6 on Git before and after 2.54 through one guard launcher passed as `--hook-command`, with `--scope repo`, migration of old shims and an uninstall that removes only what it added. The acceptance criteria hold on this host for the shim form and for the config form up to the commit itself; the config-form commits run in CI (git 2.56), which has not run yet because the branch is held locally until lead-planner orders the push. Closed by hand (hand-orchestrated).
