---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-ONE-HOME-PER-RULE
phase: open
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-ONE-HOME-PER-RULE

## Title
R13: one home per rule (Bible chapter or engine contract id); other docs cite the id instead of restating the rule

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: filed, dispatch after R14. Measured: 47 rule restatements outside the home in 40 src PRs (world_rules 12, engine 9, simulation_quality 7, guides 5). Owner decision 2: forward-only for RPG docs now; bulk cleanup waits for the cognition rework docs.

## Scope
1. Rule text: a rule lives in its home (docs/mechanics chapter or docs/engine contract) under a stable id; other docs cite the id. Wording in delivery_process.md and doc-updater.md; rules_in_force row via lead-planner-u24.
2. Rule ids: confirm with rpg-planner/rpg-designer what the stable id is (heading anchor, mechanism id, or a new id form) before any check; record in investigation.md.
3. Report-only check: a PR that changes a rule sentence outside its home without citing an id is listed (heuristic, with a positive control), forward-only.
4. Non-RPG docs that restate a rule (guides, simulation_quality): replace with a citation where the id exists, one doc per commit.

## Out of Scope
Bulk rewriting of RPG docs (owner decision 2); creating rule ids in the Bible without rpg-designer.

## Acceptance Criteria
1. Rule wording landed; rule-id form agreed by rpg-planner/rpg-designer and recorded.
2. Check has positive and negative controls and is report-only.
3. Non-RPG restatements replaced or listed with the reason they stay.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
docs/guides/delivery_process.md, .claude/agents/doc-updater.md, tools/gate_checks/

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Rules restated in several docs go stale when one copy is missed (#1185's ch02 case was the inverse).

## Approach
One home per rule with an id; citations elsewhere; forward-only for RPG docs.

## Revert Path
Restore the restated text from git; remove the check.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
