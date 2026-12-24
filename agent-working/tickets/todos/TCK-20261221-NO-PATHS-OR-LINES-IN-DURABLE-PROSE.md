---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE
phase: open
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE

## Title
R14: no file paths or line numbers in durable prose; mechanisms.yaml implemented_by and the changed-code advisory hold code locations

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: filed, dispatch after R16. Measured: 43 path-citing prose edits in 40 src PRs; 416 of 723 docs name src paths or code lines. Owner decision 2: RPG docs (Bible, contracts, world_rules) are forward-only now; their bulk cleanup waits for the cognition rework docs.

## Scope
1. Rule text: durable docs name the mechanism id or the code symbol, never a line number; code locations live in registries/mechanisms.yaml implemented_by. Wording in delivery_process.md ("Docs as the review source") and the doc-updater agent prompt (.claude/agents/doc-updater.md); rules_in_force row via lead-planner-u24.
2. Line numbers first: a report-only scan lists `file.py:N`, `#LN`, `LN-LM` in durable docs (scope below), with counts per doc; remove them from NON-RPG durable docs (guides, observability, simulation_quality, agent-monitoring, testing, guidelines) keeping file+symbol.
3. Then paths in the same non-RPG docs, folder by folder (one folder per commit); before removing a path the scan checks it appears in some implemented_by or the doc keeps the symbol.
4. RPG docs (docs/mechanics, docs/engine, docs/core, docs/world_rules, combat/strategy specs): forward-only. The scan reports NEW line refs/paths added by a PR to these docs (report-only); existing text untouched.
5. After the first folder lands: re-scope TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY (ea5dab716) to structured fields only (implemented_by, parity test_path) - planner step, not this ticket.

## Out of Scope
Bulk edits of RPG docs (owner decision 2); plans (R16); trackers (parity_ledger v2_evidence/test_path stay).

## Acceptance Criteria
1. Rule wording landed in delivery_process.md and doc-updater.md.
2. Scan with a positive control (a fixture with each line-ref form) and a negative one (a symbol name alone).
3. Non-RPG durable docs carry no line refs; per-folder path counts before/after in Test Summary.
4. The forward-only report fires on a PR fixture adding a line ref to docs/mechanics, and is silent on untouched text.
5. No path removed that is in no implemented_by and has no symbol left (script output in Test Summary).

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
tools/gate_checks/, .claude/agents/doc-updater.md, docs/guides/delivery_process.md, non-RPG docs/

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Paths and line numbers in prose go stale on any code edit and make each src PR edit extra docs.

## Approach
Hold code locations in mechanisms.yaml; prose names ids or symbols; forward-only for RPG docs.

## Revert Path
Restore the removed citations from git per folder; the scan stays report-only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
