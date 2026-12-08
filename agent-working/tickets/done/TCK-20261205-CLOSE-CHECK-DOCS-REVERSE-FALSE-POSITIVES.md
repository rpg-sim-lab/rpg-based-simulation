---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
phase: done
date: 2026-12-05
tags: [ai, governance]
---

# TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES

## Title
The close check's docs lines stop flagging generated, folded and ride-along docs, and disposition closes

## Status
DONE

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

Rules in `tools/gate_checks/post_close_check.py`: (a) `generated_docs` derives generator outputs from `tools/**` (module-level `*OUTPUT*` constants and the `--format md > docs/...` regen command); (b) a doc declared by any other ticket file the PR changes counts, Files Changed and Related Docs only; (c) `folded_docs` (v1) and `docs_context_docs` (v2); a valid `## Disposition` makes the forward line NA; the header drops the "owner practice" sentence.

T18 (`test_t18_jobs_text_qualifies_every_required`) was rewritten because the old predicate failed against the new header. Old: the module's text never says "required" without "owner practice". New: every "required" carries the branch-protection qualifier and "owner practice" is banned. The AST half covers the module's own literals; the rendered half scans every rendered line with `tmp_path` masked as `<tmp>`, and the test name's first 30 characters avoid "required" because pytest puts them in `tmp_path`.

## Test Summary
Under rpg-planner's HOST GO, S9 #1045 7476649773, kit 3d224d8c9096143065bfe3ab00ee4fd6650112ce, 2026-12-07 11:20-11:33Z:
- `pytest -n 1 tests/tools/test_post_close_check.py tests/tools/test_replay_close_checks.py`: 103 passed (the second file lives only on the kit branch).
- Mutants M1-M24: 24/24 killed (failing set grows over the unmutated baseline, which fails two tests only in the scratch tree).
- Replay of the same 50 commits: PRs flagged on the reverse line 17 (parent) -> 16 (run 1) -> 13 (run 2) -> 12 (run 3). Cleared: #1057 (c v1), #1035 and #1032 (a, inferred), #1016 (b, inferred), #1015 (c v2). Shrunk but still flagged: #1052, #995, #1026. Newly flagged: none. #1001 forward: NA (disposition).
Earlier, run1 (head 19e4448bd): the 64-file `tests/tools` list; the only failure was the old T18, since rewritten (conftest in the list collects nothing).
mypy: CI gates `src/` only. With `--explicit-package-bases` the changed tools files show errors only in lines this branch did not change (`_ticket_body` no-any-return is identical on main); the run1 form without the flag was an invocation error.

## Files Changed
- tools/gate_checks/post_close_check.py
- tests/tools/test_post_close_check.py
- docs/guides/delivery_process.md
- Evidence only, never merged: `evidence/close-check-replay-kit` @ 3d224d8c9096143065bfe3ab00ee4fd6650112ce

## Completion Summary
The reverse line accepts generator outputs, ride-along ticket declarations and folded lines; the forward line honours a Disposition; the header carries the v4 sentence. Report: `agent-working/stored_artifacts/TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES/replay_report.md`.

AC1, AC3, AC4 and AC5: met by the tests above. AC2: NOT met as written. The parent judgement output shows 6 (not 7) PRs whose flags were all false positives; 5 cleared, #1022 still flags under the approved rule (b) sections limit; #1001 clears and the real-gap PRs still flag.

Known gaps:
- `docs/mechanics/content_usage_matrix.md` still flags: a test writes it (rpg ticket TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN).
- The generator list is read from the PR head, so a PR can name its own doc as an output (the §28a residual).
- #1020 and other shorthand (no extension, `ch04`, counts) declare nothing (rule 5); #1022 stays flagged (D2).
- A trailing bare `REGISTRY.yaml` on a docs line declares a phantom `docs/<dir>/REGISTRY.yaml`; it covers no real file.
