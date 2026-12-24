---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CLAUDE-MD-RETIRE-WORDING
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-CLAUDE-MD-RETIRE-WORDING

## Title
One owner diff of CLAUDE.md (and cards) for the approved retire rows R4, R7-R11 (R12 later)

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
After each row's replacement is proven (contract steps 3-5): one CLAUDE.md diff covering R4 (with C5), R7 (monitoring hard rule + stage line), R8 (working_log After Work lines), R9 (stale REGISTRY.yaml close wording, can go first as it has no replacement to prove), R10 (one close command), R11 (artifact location). R12 wording only after B3 evidence, as a separate owner ask. The After Work / review lines are the ubuntu agent-working-planner's: its review via the lead before the owner diff.
- From TCK-20261220-ARTIFACTS-ONE-LOCATION (2026-12-22), in the same owner diff: writers (agent cards, workflow prompts, skills, CLAUDE.md) switch from `staging_artifacts/` to `stored_artifacts/`, and the `.claude/settings.json` sidecar reminder, which matches `staging_artifacts/` paths only, also matches `stored_artifacts/`.
- Before the writers switch (R11 follow-ups): rpg-planner updates section 6 of docs/engine/contracts/context_packet_contract.md, which says in-progress artifacts stay out of the registry because they sit in `staging_artifacts/`; and decide how search and the registry mark an open ticket's draft, because after the switch it is indexed beside closed ones with no mark.

- Work order 2026-12-24 (planner). Owner approval #1093 8027069404, item 2: patch 1 (`.claude/handover/drafts/owner-ask-2-v3-patch-1-before-the-store-switch.patch` in the main checkout, sha256 c1667aad...) goes in word for word; only line positions may change. Patch 2 (sha256 c1f28cab...) is NOT in this PR; it lands in the switch PR. The same PR also: switches the agent cards, workflow prompts and skills to `stored_artifacts/`; adds `--path-reason` and the `skip_reason` of a skipped phase to the closure example in docs/agent-monitoring/README.md ("Recording coverage for a hand-orchestrated closure"); updates the reset map for workers. A card, prompt or skill line that is more than that path change is not covered by the approval: leave it out and tell the planner.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. One diff, every changed line cites its row and ticket. 2. Rules-in-force and docs/guides that repeat the old text updated in the same PR. 3. Owner approval comment id recorded before merge. 4. Role-rule discovery check passes.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
CLAUDE.md, agent-working/lead/rules_in_force.md (lead's), docs/guides/, .claude/agents/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here.

## Durable state, lifecycle and clocks
None.

## Problem
Old wording stays in CLAUDE.md after the mechanism is gone, costing every session context and misleading agents.

## Approach
One reviewed diff after the replacements are proven.

## Revert Path
Revert the diff.

## Implementation Notes
- Patch 1 (sha256 c1667aad) is its own commit, its changed lines identical to the file. Owner approval #1093 8027069404.
- Path change only in the agent cards and workflow prompts. Left out: the `implement-ticket.js` Finalize move step and its bookkeeping check (TCK-20261224-IMPLEMENT-TICKET-FINALIZE-STOPS-MOVING-ARTIFACTS-THAT-ARE-ALREADY-STORED).
- Acceptance criterion 4: no check named "role-rule discovery check" was found; the session card and citation tests ran in the q407 set.

Planner, 2026-12-24, the two R11 conditions: both are met. rpg-planner added the paragraph on drafts to section 6 of the context packet contract on 2026-12-23 (#1241): a draft is told from a closed record by its ticket's phase and carries no mark of its own. Two workflow lines that are more than a path change are filed as TCK-20261224-IMPLEMENT-TICKET-FINALIZE-STOPS-MOVING-ARTIFACTS-THAT-ARE-ALREADY-STORED.

## Test Summary
Queue job q407, head b2409a876, step tools1: collected 1479, 1465 passed, 2 failed, 12 skipped. Failed: `tests/tools/test_duckdb_view.py::test_views_and_queries_never_write_to_the_data_root` and `::test_query_refuses_anything_but_one_read_statement[ATTACH 'x.db']`. The file alone on the same head: 15 passed. Likely cause, not confirmed: TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP. CI decides.
Queue job q408, head b2409a876: step tools2 collected 1631, 1628 passed, 2 skipped, 1 xfailed; step other collected 149, 149 passed.

## Files Changed
- CLAUDE.md, .claude/settings.json
- .claude/agents/{architecture-reviewer,implementer,investigator,planner}.md
- .claude/workflows/{implement-ticket,simq-audit}.js
- docs/agent-monitoring/README.md, docs/guides/{agent_session_reset_boundaries,ticket_reporting}.md

## Completion Summary
The owner's patch 1 is applied, writers use `stored_artifacts/`, and the docs that repeated the old wording are updated. Nine follow-up tickets are filed in the todo folder.
