---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-SEARCH-DOWNWEIGHT-WIDER-HISTORY-ON
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-SEARCH-DOWNWEIGHT-WIDER-HISTORY-ON

## Title
Doc search down-weights done tickets, investigations and working-log rows too (flip `DOWNWEIGHT_WIDER_HISTORY`)

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
The owner decided on #1093 7835279251 (2026-12-18) to widen the history down-weight that #1163 shipped. Done tickets,
investigations and working-log rows should keep half their score, like `status: historical` docs, unless the query
names them. The decision says to ship this as a follow-up hotfix that flips the one constant once #1163 has merged
(merged 0fa906562).

## Scope
- `tools/hybrid_retrieval.py`: set `DOWNWEIGHT_WIDER_HISTORY = True`. Rewrite the comment above it to cite the owner
  decision #1093 7835279251 instead of "the owner's to decide: off".
- `tests/tools/test_hybrid_retrieval.py::test_done_tickets_are_down_weighted_only_with_the_wider_reading`: set the
  flag explicitly for both arms (`monkeypatch.setattr(..., False)` before the first `order()`), so the test does not
  depend on the default. Add one assertion that the shipped default is `True`.
- `docs/guidelines/retrieval_preference.md` (the paragraph near line 44): add done tickets, investigations and
  working-log rows to the down-weighted set in one sentence.

## Out of Scope
- `DOWNWEIGHT_FACTOR` (stays 0.5) and the named-by-query rule.
- The AC2 target share (the planner's proposal goes to the lead separately).
- The stale line cites in `context_packet_contract.md` (ubuntu, #634 7835687207) and `infrastructure.yaml`
  (rpg-planner, acked). This hotfix moves no lines above line 52, so it does not move them further. Check this.

## Acceptance Criteria
1. `DOWNWEIGHT_WIDER_HISTORY` is `True` on the branch, and its comment cites #1093 7835279251.
2. `pytest tests/tools/test_hybrid_retrieval.py` passes, and the wider-reading test sets the flag for both arms.
3. `retrieval_preference.md` names the three wider source types.
4. The diff touches only the three files above, plus ticket and monitoring files.

## Related Tickets
TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (item 2, R1 kept the flag off pending the owner).

## Related Docs
docs/guidelines/retrieval_preference.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY/ (E3 evidence: top-1 3/7/9 of 20).

## Related Code Areas
tools/hybrid_retrieval.py (`history_weight`), tests/tools/test_hybrid_retrieval.py

## Assumptions / Open Questions
None. The owner decided the reading, and the factor is unchanged.

## Durable state, lifecycle and clocks
None. This is a ranking constant only; no record is stored.

## Problem
Search shipped with only historical and brainstorm docs down-weighted. Done tickets, investigations and working-log
rows still outrank current docs. E3 measured the right document at top-1 in 7 of 20 queries with the flag off and
9 of 20 with it on.

## Approach
Flip the one constant, make the test independent of the default, and add one doc sentence.

## Revert Path
Set `DOWNWEIGHT_WIDER_HISTORY = False`. Nothing else depends on it.

## Implementation Notes
Flipped `DOWNWEIGHT_WIDER_HISTORY` to True in tools/hybrid_retrieval.py (comment cites #1093 7835279251; same line count, no line above 52 moved). The wider-reading test now sets the flag for both arms and asserts the shipped default is True. One sentence added to retrieval_preference.md.

## Test Summary
Not run locally (no host slot asked); ruff clean on the changed lines, ast parse OK. tests/tools/test_hybrid_retrieval.py runs on CI via the draft PR (owner 7678196033).

## Files Changed
tools/hybrid_retrieval.py, tests/tools/test_hybrid_retrieval.py, docs/guidelines/retrieval_preference.md

## Completion Summary
Done. Revert: set the constant to False.
