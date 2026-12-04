---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261204-THREE-TESTING-STORED-ARTIFACT-SETS-STATE-THEIR-ARTIFACT-TYPE
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-THREE-TESTING-STORED-ARTIFACT-SETS-STATE-THEIR-ARTIFACT-TYPE

## Title
Three testing stored-artifact sets state their artifact_type, so their frontmatter validates

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
agent-working-planner-u24's close-check replay of the last 50 merged closing PRs (run under #1045 7417023148) found nine stored-artifact files that fail `tools/validate_frontmatter.py` with `artifact_type: missing required field`. testing-planner re-ran the validator on each file on main on 2026-12-04, with the same result. The files are `investigation.md`, `plan.md` and `test_plan.md` under:
- `agent-working/stored_artifacts/TCK-20261124-STATE-DIGEST-PROBE-SKIPS-A-SYNTHESIZED-RECORD-WHOSE-ID-WAS-REUSED/` (#1012);
- `agent-working/stored_artifacts/TCK-20261123-STATE-DIGEST-PROBE-SET-PERTURBATION-MUST-CHANGE-THE-SET/` (#1009);
- `agent-working/stored_artifacts/TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR/` (#1008).

The field records what each file is, which its name already says. Adding it fixes the record itself; it does not route around the check.

The replay also flagged gate verdict gv-b16ed3f06ce04aa1 (#1021, `cli:done_checker_static` FAIL, no outcome). testing-planner recorded it on 2026-12-04 as `fixed_and_rerun`, with follow-up gv-5d2b1216006f476e: the later Finalize self-checks passed, and a re-run of `done_checker_static --ticket-id` on main passes. That ledger row rides this ticket's PR as a monitoring shard.

## Scope
1. Add `artifact_type: investigation | plan | test_plan` to the frontmatter of the nine files, matching each file name. Change nothing else in them.
2. Re-run `validate_frontmatter.py` on each file. All nine must pass.
3. Carry testing-planner's parking monitoring shards (including the gate_verdicts row above) in the same PR.

## Out of Scope
- Any other stored artifact. If the docs search or a corpus check finds more testing-layer files missing the field, list them in the Test Summary for a follow-up; don't widen this ticket.

## Acceptance Criteria
- [ ] AC1: all nine files pass `validate_frontmatter.py`.
- [ ] AC2: the diff of each file is the one added line.
- [ ] AC3: the PR carries the gate_verdicts shard row for gv-b16ed3f06ce04aa1.

## Related Tickets
- TCK-20261124-STATE-DIGEST-PROBE-SKIPS-A-SYNTHESIZED-RECORD-WHOSE-ID-WAS-REUSED
- TCK-20261123-STATE-DIGEST-PROBE-SET-PERTURBATION-MUST-CHANGE-THE-SET
- TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR
- TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS (the gate verdict)

## Related Docs
- `docs/guidelines/frontmatter_schema.md`

## Related Stored Artifacts
The nine files above.

## Related Code Areas
None.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Nine closed testing artifacts fail frontmatter validation for a missing artifact_type.

## Approach
Add the one missing field per file and re-validate.

## Revert Path
Remove the added lines.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
