---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6
artifact_type: plan
tags: [testing]
---

# Plan — TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

Mechanism: codebase-planner's decision in the ticket (guard launcher + `--hook-command`).

1. codebase/hooks/install_git_hooks.py
   - Write `prek-guard` into the shared hooks directory (`hooks_dir`): a marker line, the prek path resolved by `find_prek` at install time, then PATH; `exec "$PREK" "$@"`, else the existing skip line and exit 0. Never overwrite a `prek-guard` without the marker.
   - Detect the installed form: shim (`PREK_MARKER` in hooks/pre-commit) or config (`prek.managedHook` contains pre-commit). "Current" means the shim or the registered command names our launcher.
   - Install: current -> unchanged (prek is not run). Otherwise `prek install --scope repo --hook-type pre-commit --allow-missing-config --hook-command "sh <quoted launcher>"`, then re-detect; if neither form names the launcher, run `prek uninstall` and fail (nothing that could block a commit stays).
   - Retire `guard_shim`, `GUARD` and `GUARD_MARKER`. A 0.5 guarded or unguarded prek shim is "not current" and gets re-installed in place.
   - Uninstall: `prek uninstall --scope repo --hook-type pre-commit` when either form is present; delete `prek-guard` only if it carries the marker.
2. tests/codebase/test_code_health_install_git_hooks.py: a `form` parameter (shim, config) forced with a `git` wrapper that reports 2.53/2.56 to prek during install/uninstall only. Commit tests in the config form skip on git < 2.54 with a stated reason. A config-form test reads `hook.prek-managed-pre-commit.command` and runs it through `sh -c` with prek removed and present. Migration tests for the 0.5 guarded shim and a plain registration.
3. Pin prek 0.6.1 in pyproject.toml; `uv lock --upgrade-package prek` with uv 0.14.0 (revision 5 kept). `minimum_prek_version` stays 0.5.4: the config uses nothing newer; only the installer needs 0.6 flags, and the pin provides them.
4. Docs: codebase/README.md and the "Git hooks (opt-in)" section, if they describe the shim guard.

Not pushed; no PR until lead-planner orders it.
