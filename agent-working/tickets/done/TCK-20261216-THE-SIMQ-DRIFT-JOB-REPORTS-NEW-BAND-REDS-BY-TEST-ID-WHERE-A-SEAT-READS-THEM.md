---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261216-THE-SIMQ-DRIFT-JOB-REPORTS-NEW-BAND-REDS-BY-TEST-ID-WHERE-A-SEAT-READS-THEM
phase: done
date: 2026-12-16
tags: [testing]
---

# TCK-20261216-THE-SIMQ-DRIFT-JOB-REPORTS-NEW-BAND-REDS-BY-TEST-ID-WHERE-A-SEAT-READS-THEM

## Title
The SimQ drift job reports new band reds by test id where a seat reads them

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
rpg-planner finding 12-16 (lane B's classification, TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS, investigation.md section 4): the CI job "SimQ grade-anchor drift (informational)" in .github/workflows/test.yml (continue-on-error by design) has been red on every main push since b18564299, and nobody reads it, so the fast-list band reds sit unseen. testing-planner read it by hand on 150f27a67: 41 failed, 12 REGRESS, identical by test id to b18564299.

## Scope
1. The drift job compares its failing test ids with a committed list of known band reds (same shape and lint as tools/test_architecture/slow_known_reds.yaml: ticket, owner, expiry) and prints new, gone and still-red ids in the step summary.
2. When the set of NEW ids changes, it posts once to a tracking issue (like rpg-gate-report.yml: post only on change), naming the ids and the sha range.
3. The job stays non-blocking (continue-on-error), as TCK-20260903-WORLD-COMPILE-REPORT-BASELINE-STALENESS decided.
4. Tests for the compare and the post-on-change rule; the env guard rule (values into run: through env:).

## Out of Scope
Re-anchoring (rpg-planner, after M1, owner #1093 7774351085). Making the job blocking (an owner ask). The long-run band tests (TCK-20261216-THE-LONG-RUN-GRADE-BAND-TESTS-GET-A-CALIBRATION-REPORT-IN-THE-SCHEDULED-SLOW-JOB).

## Acceptance Criteria
- AC1: a new failing band test id outside the known list appears in the step summary and in one issue post.
- AC2: an unchanged id set posts nothing.
- AC3: a known entry past its expiry is reported as expired.
- AC4: the known list starts empty or near-empty, because it is built after the re-anchor.

## Related Tickets
TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS (rpg); TCK-20260903-WORLD-COMPILE-REPORT-BASELINE-STALENESS; TCK-20261001-SIMQ-GRADE-ANCHORS-RED-ON-MAIN-UNREPORTED.

## Related Docs
docs/plans/test_architecture/reference/regression_policy.md; docs/plans/test_architecture/reference/baseline_change_policy.md.

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/test.yml (simq-grade-drift job); tools/test_architecture/slow_regression_report.py (the known-reds pattern to reuse).

## Assumptions / Open Questions
HELD until M1 closes (no todo pickups), and ordered after rpg's post-M1 re-anchor of the 143 band anchors: before it, every one of the 96+ known reds would need a list entry, which is noise. Until then testing-planner reads the drift job by test id on each main push it reviews.

## Durable state, lifecycle and clocks
The known list carries expiry dates; an expired entry reports again.

## Problem
A red check that nobody reads hides new reds among old ones.

## Approach
Reuse the slow known-reds pattern: diff by test id, post only on change.

## Revert Path
Revert the PR; the job goes back to an unread informational run.

## Implementation Notes
Closed as superseded, no code. TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE (#1187, merged d78934927 on 2026-12-21, owner #1093 7899927987) removed test.yml's `simq-grade-drift` job and added `.github/workflows/simq-nightly.yml`, which goes red on a NEW move and keeps one rolling issue that comments only when the tracked set changes. That covers scope 1 (new against known, by key/pillar instead of by test id) and scope 2 (post once on change).
## Test Summary
None (closed without a change). testing-planner gave the blocking CI review of #1187 (1187#7899181038, 1187#7899335679).
## Files Changed
This ticket; docs/plans/test_architecture/reference/current_test_system_overview.md (drift-lane bullet) and docs/plans/test_architecture/roadmap.md (§4.3 fallback rule) now name the nightly.
## Completion Summary
Superseded by the SimQ nightly (#1187). The drift job this ticket would have extended no longer exists.
