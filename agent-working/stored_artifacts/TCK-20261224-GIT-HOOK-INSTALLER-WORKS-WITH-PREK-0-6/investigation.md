---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6
artifact_type: investigation
tags: [testing]
---

# Investigation — TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

## What prek 0.6.1 does (read from v0.6.1 source, confirmed by probes on git 2.51 with a version-faking `git` wrapper)
- `prek install --scope repo` picks the form per hook type (crates/prek/src/cli/install/mod.rs, `install`): an existing prek shim in the active hooks directory stays a shim; otherwise git >= 2.54 (from `git --version`, `git_config::supported`) or an existing `prek.managedHook` registration gives the config form; else a shim.
- `--hook-command C` is parsed with shlex and re-joined. In the shim it writes `exec C hook-impl ... -- "$@"`; in config it sets `hook.prek-managed-pre-commit.command = exec C hook-impl ... --` plus `hook.prek-managed-pre-commit.event` and `prek.managedHook = pre-commit` in the common config. Probe: both forms carry `exec sh <abs>/prek-guard hook-impl ...`.
- prek's own default config command is `PREK=<path>; [ -x ... ] || PREK=prek; exec ...`: shell syntax, so git runs the configured command through a shell. Our `exec sh '<path>' ...` therefore runs the same way.
- A second install with the same arguments rewrites identical bytes and adds no duplicate `prek.managedHook` value. A guarded 0.5 shim (prek ID in its header) is rewritten in place, even when git supports config.
- `prek uninstall --scope repo --hook-type pre-commit` removes either form and restores `pre-commit.legacy` for a shim.
- From a linked worktree, plain `prek install` now defaults to `--scope worktree`, which on git < 2.54 fails ("Worktree-scoped hooks require Git 2.54"): the cause of the worktree test failure on this host.
- The no-config message changed to "No prek configuration found in the current directory": the cause of the control-test failure on this host.

## Baseline on this host (git 2.51, prek 0.6.1, unchanged installer)
2 failed, 21 passed: the worktree test and the no-config control test. CI (git 2.56) fails 9: `guard_shim` reads a shim that the config form never writes.

## A newer git on this host
Not built: a source build of git costs several CPU-minutes, and guild join's measurements have this host today (codebase-planner's limits). The config form is covered by forcing it with the version wrapper, plus a test that runs the registered command through `sh -c` as git does; its end-to-end commit tests skip on git < 2.54. CI (git 2.56) runs them for real.
