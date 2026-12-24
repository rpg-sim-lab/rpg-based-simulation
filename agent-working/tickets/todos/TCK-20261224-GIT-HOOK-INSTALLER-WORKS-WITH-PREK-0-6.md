---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6
phase: open
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

## Title
The opt-in git hook installer works with prek 0.6, which registers hooks in git config instead of writing a shim

## Status
OPEN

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

## Test Summary

## Files Changed

## Completion Summary
