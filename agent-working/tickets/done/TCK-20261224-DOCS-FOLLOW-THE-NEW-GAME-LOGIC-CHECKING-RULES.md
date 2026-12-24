---
status: historical
layer: guidelines
authority: P1
audience: agent
ticket_id: TCK-20261224-DOCS-FOLLOW-THE-NEW-GAME-LOGIC-CHECKING-RULES
phase: done
date: 2026-12-24
tags: [process-improvement]
---

# TCK-20261224-DOCS-FOLLOW-THE-NEW-GAME-LOGIC-CHECKING-RULES

## Title
The delivery guide, CLAUDE.md and the done-checker follow the owner's new game-logic checking rules

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner decision #1093 8024911069 (2026-12-24) replaced the checking rules for game-logic PRs; lead-planner reported the texts that still say the old ones. It implements that decision, so the lead reads it as outside the process-ticket freeze.

## Scope
1. `docs/guides/delivery_process.md`: the "Evidence tiers" section becomes "What a PR shows before it merges"; the paragraph on steps that change no behaviour loses its merge condition.
2. `CLAUDE.md`, "Authoritative Mechanics Rule": the parity ledger is updated once per milestone. ONLY after the owner's yes to the exact text (asked by the lead).
3. `.claude/agents/done-checker.md`, condition 6: no ledger check per ticket. Same ask as item 2.

## Out of Scope
- `.claude/workflows/implement-ticket.js`: its Parity phase still asks for ledger rows per ticket. That is code, not text.
- `docs/plans/systemic_world/roadmap.md` (rpg-planner), `tools/test_architecture/behaviour_kit/` and `docs/testing/nightly_batch_runbook.md` (testing-planner).

## Acceptance Criteria
1. No text in the three files asks a PR for a kit, an `@slow` sweep, a base comparison or a ledger row.
2. The three files together get shorter.
3. The CLAUDE.md and done-checker texts equal the ones the owner approved.

## Related Tickets
None.

## Related Docs
docs/guides/delivery_process.md, CLAUDE.md

## Related Stored Artifacts
None.

## Related Code Areas
.claude/agents/done-checker.md

## Assumptions / Open Questions
- The decision names the ledger and the divergence notes only, so Mechanics Bible and engine docs are still updated with the change.
- The decision replaces #1093 7951759750 "as a merge condition", so a separate PR for a step that changes no behaviour stays the default.

## Durable state, lifecycle and clocks
None.

## Problem
The guide tells a planner to run a kit that the owner has stopped.

## Approach
Replace the old rules with the new ones where they stand.

## Revert Path
Revert the commit.

## Implementation Notes
Texts the owner approved (#1093 8025220638), applied as written:

CLAUDE.md, "Parity" bullet:
> - **Parity**: Documentation and source code must remain in semantic parity. If logic changes, update the corresponding doc in the same session. The parity ledger (`docs/parity_ledger/`) and divergence notes are updated once per milestone (#1093 8024911069).

CLAUDE.md, "Parity Ledger", the "When a behavior changes" line:
> **At each milestone:** update `status` and `v2_evidence` for the behavior that changed; add missing entries. `P0` entries require a passing `test_path`.

.claude/agents/done-checker.md, condition 6, last bullet:
> - Do not require `docs/parity_ledger/` rows: they are updated once per milestone.

## Test Summary
`tests/docs` and every test file in `tests/tools` that names CLAUDE.md, the delivery guide or the done-checker: 1858 passed, 2 skipped, 1 expected failure.

## Files Changed
- `docs/guides/delivery_process.md`
- `CLAUDE.md`
- `.claude/agents/done-checker.md`

## Completion Summary
The three files state the owner's new checking rules and are about 960 bytes shorter together.

Known gap: the Parity phase of `implement-ticket.js` still asks for ledger rows per ticket (Out of Scope); TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS covers that file's future.
