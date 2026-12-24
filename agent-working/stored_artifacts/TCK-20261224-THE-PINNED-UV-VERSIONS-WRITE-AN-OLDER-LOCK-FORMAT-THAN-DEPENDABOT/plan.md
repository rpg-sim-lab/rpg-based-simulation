---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT
phase: inprogress
date: 2026-12-24
tags: [testing]
---

# Plan: pin uv 0.14.0 and keep the lock at revision 5

## Version
**0.14.0.** It writes revision 5, the same as Dependabot's 0.13.7, and it is the only release that refuses to lower a revision
some later uv wrote. Its breaking changes touch no command we run (investigation.md). Risk: released one week ago.
Fallback: 0.13.17 (same revision, no refusal), if rpg-planner or the CI run shows a problem.

## Steps
1. **Relock (one queued host job, before any edit of the lock).** In a scratch folder: download the uv 0.14.0 release archive,
   check it against the release's sha256, `git archive` main, run `uv lock` with that binary, a scratch `UV_CACHE_DIR`,
   `--system-certs` and `UV_PYTHON_DOWNLOADS=0`; if the revision is still 3, `uv lock --refresh`. Then `uv lock --check`, and a
   diff check: no `name =` or `version =` line of a package changes. Extra step, same job, scratch copy only: relock the result
   with the host's 0.11.21 and record what revision it writes (today only inferred). No `uv sync`, host uv untouched.
   Stop and report if a package version moves. The lock is **not** taken from #1286 (it carries the version bumps).
2. Commit that `uv.lock`.
3. Pins: the 33 `version:` inputs -> `"0.14.0"`; Dockerfile FROM tag and multi-arch digest (read from ghcr.io) and its comment;
   the `.github/dependabot.yml` comment only if it names a number. `rpg-stage.yml` (2 pins, its comment) only after rpg-planner's
   answer; it should equal the host's uv at the time, so it moves together with the u24 host update.
4. Test in `tests/static/test_ci_uv_install.py`: `uv.lock` revision >= 5, plus a case showing the check rejects revision 3 text.
   Proposed addition, drop it if unwanted: one test that every `setup-uv` step and the Dockerfile name the same version
   (rpg-stage listed as an exception while it differs).
5. Docs: `agent_working_environment.md` uv row ("0.11+" -> "0.14.0 or newer") and the `--native-tls` line.
6. Draft PR; all CI jobs green, the image build job included. The dispatched or scheduled workflows (nightly-batch, simq-nightly,
   paired-arms, rpg-stage, mechanism-views) do not run on a PR: their first run after merge is their proof, unless you want a dispatch.

## Host update commands (go into the ticket)
u24: `uv self update 0.14.0 --system-certs`, then `uv --version`. Ubuntu: `uv self update 0.14.0`, then `uv --version`.
(If a host's uv was not installed by the standalone installer, `self update` refuses; its lead reports that.) Each lead picks a
moment with no job running. Until then an old host uv installs a revision 5 lock but would lower it on a relock; the test catches that.

## To ask rpg-planner
rpg-stage.yml's pin; whether 0.14.0 on the measurement workflows or hosts breaks a running comparison (tool versions,
environment digests). If it does, the PR waits.

## Not proposed
`[tool.uv] required-version = ">=0.14.0"`: it would stop an old uv before it rewrites, but also stop every not-yet-updated host.
