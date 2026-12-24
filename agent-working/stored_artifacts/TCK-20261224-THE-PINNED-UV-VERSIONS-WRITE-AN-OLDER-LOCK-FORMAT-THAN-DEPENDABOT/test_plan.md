---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT
phase: inprogress
date: 2026-12-24
tags: [testing]
---

# Test plan
- `tests/static/test_ci_uv_install.py`: new revision check, and its rejecting case (AC3).
- Existing `tests/static` workflow-shape tests and `tests/tools/test_ci_split_tools_jobs.py` run in CI.
- CI on the draft PR: every job including the backend image build (AC1, AC2).
- Relock job: `uv lock --check` passes; package names and versions unchanged.
