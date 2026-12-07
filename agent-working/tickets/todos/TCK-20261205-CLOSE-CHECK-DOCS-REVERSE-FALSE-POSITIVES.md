---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
phase: open
date: 2026-12-05
tags: [ai, governance]
---

# TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES

## Title
The close check's docs lines stop flagging generated, folded and ride-along docs, and disposition closes

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Request Summary
Follow-up to TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB. Its replay over the 50 newest merged closing PRs (#1000-#1057, start 183db2e9c, kit 83bf21958, S9 #1045 7417680648) flagged 17 PRs / 87 docs on condition 5 reverse. Hand judgement (agent-working-implementer-u24, reviewed by agent-working-planner-u24): 7 of the 17 PR flags and about 47 of the 87 docs are false positives of three named shapes. The check shipped as is, with this noise stated, per the owner's "signal over perfect fix" (#715 7186989213).

## Scope
In `tools/gate_checks/post_close_check.py` condition 5 reverse, accept a changed doc when:
1. (a) it is an output of a registry/view generator (mechanism_*_view.md, mechanism_registry.html, content_usage_matrix.md, phase_inventory.md), with the list taken from the generators themselves, not a hand list;
2. (b) it is named by any ticket file changed in the same PR;
3. (c) a Files Changed / Related Docs line declares it in folded form (directory prefix plus bare names), and only those sections count.
4. Condition 5 forward (`_docs_forward`) must honour a Disposition closure the way `_condition_2` does: #1001 (TCK-20261119-PROJECT-SYNC-READS-REMOTE-BRANCHES-NOT-ONLY-CHECKED-OUT-WORKTREES, a valid STALE-PREMISE disposition) is NA on condition 2 but flagged on condition 5 forward for its absent investigation.md. Found by the replay's hand judgement (replay_report.md, follow-up item 2).
5. (12-06) The report `HEADER` (`post_close_check.py:74`) still says "Required checks are required by owner practice while M1 is deferred": the unsourced claim docs v4 removed (#1045 7441626060), and "M1" there means the SDLC merge rule, not the game milestone. Replace it with the v4 docs sentence: it is not required by branch protection; the SDLC merge rule that would make checks branch-protection-required is deferred with the machine account (owner, #715 6889318166 item 1). Found by the ubuntu lead on #1071's own run (#1045 7442028743); lead-planner-u24's call: not a #1071 blocker, fix here. Known gap in review 1071#7442041481.
Replay the same 50 commits (new kit, same start sha) and report before/after counts.

## Out of Scope
- Accepting parity_ledger/*.yaml without naming the file (ruled against: naming the file is cheap).
- Making any line blocking.

## Acceptance Criteria
1. Tests per rule (a)-(c), each with a negative case (a bare name outside Files Changed/Related Docs does not count for (c)).
2. Replay: the 7 false-positive PRs clear on condition 5 reverse, #1001 clears on condition 5 forward; the real-gap PRs still flag.
4. A T3 case: a disposition ticket is NA on condition 5 forward.
3. The generator list is derived, with a test that fails if a generator gains an output that the list misses.
5. The report header carries the v4 docs sentence; a test pins that the header has no "owner practice" and no bare "M1".

## Related Tickets
- TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB (parent; replay_report.md in its stored artifacts)
- TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN (rpg-planner; known gap: docs/mechanics/content_usage_matrix.md keeps flagging until its write moves to a tools/ generator with a module-level `*OUTPUT*` constant, which the derived rule then picks up unchanged)

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB/replay_report.md (once that ticket closes)

## Related Code Areas
- tools/gate_checks/post_close_check.py
- tests/tools/test_post_close_check.py

## Assumptions / Open Questions
- Starts after the parent PR merges.
- The replay needs its own S9 and host go.

## Durable state, lifecycle and clocks
N/A: report-only CI tooling, no src change.

## Problem
About half of the docs flagged by condition 5 reverse were declared or generated, which hides the 10 real declaration gaps.

## Approach
Three accept rules, then a replay against the same 50 commits.

## Revert Path
Revert the PR; the check returns to the noisier line.

## Implementation Notes

Grammar v2 for rule (c) (2026-12-07): the replay rerun showed rule (c) v1 (fixed from #1057 alone) missing other folded shapes. The corpus (sha256 60319ab1...) and rules 1-5 were posted on #1045 as 7476557240 before any code; `docs_context_docs` implements them, v1 `folded_docs` unchanged, and no replay output shaped it. Known gaps stay: names with no extension, shorthand and counts declare nothing, so #1020 stays flagged; #1022 stays flagged by rule (b).

Known gap, v2 carry: a trailing bare name after a directory item is carried under that directory, so `REGISTRY.yaml` at the end of a docs line declares a phantom `docs/<dir>/REGISTRY.yaml` (seen on #995 and #1015). It covers no real file: docs/REGISTRY.yaml is excluded from the reverse check and no real doc sits at that path.

## Test Summary

## Files Changed

## Completion Summary
