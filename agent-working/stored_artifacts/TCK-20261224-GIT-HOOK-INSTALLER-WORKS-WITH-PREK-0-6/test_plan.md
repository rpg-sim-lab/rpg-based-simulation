---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6
artifact_type: test_plan
tags: [testing]
---

# Test plan — TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

Run: only tests/codebase/test_code_health_install_git_hooks.py, one process, `systemd-run --user --scope -p MemoryMax=2G`, with the scratch prek 0.6.1 env.

- Both forms (shim, config): install writes the launcher and the hook; a second install changes no file and no config value; uninstall leaves no registration, shim or launcher; a foreign pre-commit hook is kept and still runs; other hooks untouched; a linked worktree installs once into the shared directory/config.
- Both forms, end-to-end commits (config form skipped on git < 2.54): ratchet blocks a new violation; grandfathered code passes; staged content checked; missing environment skips; missing config skips; prek removed -> commit succeeds with the skip line.
- Config form on any git: the registered command, run through `sh -c` as git does, prints the skip line and exits 0 with prek removed, and reaches prek when present.
- Migration: a 0.5 guarded shim and a plain prek shim are rewritten to the launcher; a plain config registration is re-pointed; once only.
- Failure: a prek that writes neither form with the launcher -> install exits 2 and leaves nothing behind; a foreign `prek-guard` is never overwritten.
- Controls: plain `prek install` without `--allow-missing-config` blocks a commit without the config; a hook without the launcher and no prek fails the commit.

## Proof Plan
- level: tool (installer and its real commit path in temporary repositories)
- proof kind: behaviour tests with real prek 0.6.1 and real git commits; config form through `sh -c` where git < 2.54
- oracle source: prek v0.6.1 install source (crates/prek/src/cli/install/mod.rs, git_config.rs); the skip line of TCK-20261003-PREK-GIT-HOOKS-OPT-IN
- expected effect: before, 2 failed on git 2.51 and 9 in CI; after, all pass, config-form commits skipped with a reason on git < 2.54
- selected commands: `systemd-run --user --scope -p MemoryMax=2G <scratch env>/python -m pytest tests/codebase/test_code_health_install_git_hooks.py -q`
