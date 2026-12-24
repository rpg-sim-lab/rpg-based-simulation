---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT

## Title
CI, the backend image and the host use a uv that keeps the lock file format Dependabot writes

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 15; src none; layers 1

## Request Summary
Source: testing-planner, 2026-12-24, from the lead's question on #1286 (prek 0.6.2, locust 2.48.0). Status: ready. Picked up under #1093 8015742335 (no src, data or config change). #1286 waits for this ticket.

Dependabot now writes `uv.lock` with format revision 5; main has revision 3. CI and the backend image pin uv 0.11.2, `rpg-stage.yml` pins 0.11.21, and the u24 host has 0.11.21. The CI of #1286 is green, so 0.11.2 reads and installs revision 5. By uv's own issue #22911, an older uv that changes the file writes its own older revision back without a warning, and `uv lock --check` and `uv sync --locked` do not notice. From uv 0.14.0 on, uv refuses to lower the revision. So if #1286 merged now, the format would switch back and forth with every relock.

## Scope
1. Choose one uv version that writes revision 5 or later, and say why (read the release notes from 0.11.2 to that version for breaking changes).
2. Move every pin to it: the `setup-uv` steps in `.github/workflows/`, the uv image and digest in `docker/backend.Dockerfile`, and the comments that name the versions. `rpg-stage.yml` follows the host's version: ask rpg-planner before changing it.
3. Add the lock's revision to an existing uv or lock-file test, so that a relock with an older uv turns CI red.
4. Write the exact commands for updating uv on the hosts into the ticket. The hosts are shared: each host's lead picks a moment with no job running.

## Out of Scope
- The version bumps of #1286 themselves.
- Any other package version, and Python's version.

## Acceptance Criteria
1. One uv version is pinned in all workflows and in the backend image (the image build job is green), or the ticket gives the reason for each exception.
2. CI is green with the new version on a lock file of revision 5.
3. A test fails when `uv.lock` goes back to an older revision (shown once with revision 3).
4. The hosts' update commands are in the ticket, and both leads have them.

## Related Tickets
- TCK-20261008-BACKEND-IMAGE-BUILDS-FROM-UV-LOCK (done; it ties the image's uv to CI's)

## Related Docs
- `docs/guidelines/agent_working_environment.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/`, `docker/backend.Dockerfile`, `uv.lock`
- `tests/static/test_ci_uv_install.py`

## Assumptions / Open Questions
- That 0.11.2 and 0.11.21 write revision 3 is inferred from main's lock file and uv's issue tracker; no relock was run.
- Measurement kits compare tool versions and environment digests: check with rpg-planner that a new uv does not make a running comparison invalid.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The pinned uv versions are older than the one Dependabot uses, so the lock file format would flip back and forth.

## Approach
One newer uv everywhere, and a test that holds the format.

## Revert Path
Revert the commit: the old pins and the old lock file return together.

## Implementation Notes
- Version 0.14.0 (fallback 0.13.17). Plan approved by testing-planner, 2026-12-24.
- `rpg-stage.yml` is not in this change (rpg-planner, 2026-12-24): it follows the u24 host's uv and moves together with it as a later step. It is the named exception in the one-version test, and its comment about the other workflows' version is corrected then. Before the u24 update rpg-planner gives a slot: no kit may be running, and the update must not re-sync `/mnt/data/venv-ci-lock` or `/mnt/data/venv-sync2`.
- Until a host has uv 0.14.0, nobody relocks there. Measured with 0.11.21 on the new lock: `lock --check` passes, a plain `lock` of the unchanged project keeps revision 5, and `lock --refresh` writes revision 3. A lock after a dependency change on 0.11.21 was not tried. The revision test turns a lock of revision 3 red.
- Relock (host job q426, uv 0.14.0, main 0818fa933): a plain `lock` leaves the satisfied revision-3 lock as it is, so `lock --refresh` was needed. Names and versions of all 168 packages are unchanged. Besides the revision line, 10 packages have other markers on the same dependency edges (nvidia-*, pycparser, idna, typing-extensions), and `default-groups = ["dev", "lint"]` is new in the project's metadata.
- Host update, after the merge, one host at a time, sent to both leads by testing-planner:

  ```
  # Before: no job running on this host (the queue is empty and no kit or measurement is running).
  # u24 only: get rpg-planner's slot first.
  uv self update 0.14.0 --system-certs     # ubuntu: uv self update 0.14.0
  uv --version                             # must print uv 0.14.0
  # Do not: sync any venv (on u24 above all /mnt/data/venv-ci-lock and /mnt/data/venv-sync2),
  #         run `uv lock` in any checkout, or update while a job is running.
  # If `uv self update` refuses (uv not from the standalone installer), report it to testing-planner and change nothing.
  ```
- `.github/workflows/rpg-stage.yml` (its two pins and the comment that names the other workflows' version) moves together with the u24 host's uv.

## Test Summary
CI run 51603984284 on 3d94641ee, lock revision 5; no local test run.
- Every test step passed. The `Perf / cert / arena` job was cancelled at its 10-minute cap, in the report-only tripwire step after its tests passed (the cap that the perf-cert-arena ticket of the same day addresses).
- The backend and frontend images built.
- A test case gives the revision check a revision-3 lock text and a text with no revision; both are rejected.
- Installed packages from the CI install logs, main run 51581710604 against the PR run: 89 and 89 (with lint), 80 and 80 (without), identical names and versions. Linux only; other platforms not checked.
- Not run on a PR: `nightly-batch`, `simq-nightly`, `paired-arms`, `rpg-gate-report`, `slow-regression`, `mechanism-views`.

## Files Changed
- `.github/workflows/` (the `setup-uv` pins, not `rpg-stage.yml`)
- `docker/backend.Dockerfile`, `uv.lock`, `docs/guidelines/agent_working_environment.md`
- `tests/static/test_ci_uv_install.py`, `tests/static/test_ci_step_summary_reporting.py`

## Completion Summary
CI, the backend image and the lock are on uv 0.14.0. Open after the merge: testing-planner sends the host update block to both leads (not sent yet), and `rpg-stage.yml` moves with the u24 host's uv.
