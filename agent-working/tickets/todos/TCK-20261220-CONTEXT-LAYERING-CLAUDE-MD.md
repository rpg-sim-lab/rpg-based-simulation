---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CONTEXT-LAYERING-CLAUDE-MD
phase: open
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-CONTEXT-LAYERING-CLAUDE-MD

## Title
CLAUDE.md is 29.8 KB loaded by every session and subagent: split into an always-on core, path-scoped rules and on-demand skills

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 6; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
After W1a numbers: classify each CLAUDE.md section (always-on / path-scoped / on-demand / enforced); propose the diff; add a role-rule discovery check (each hard rule findable per role). OWNER ITEM: the CLAUDE.md diff goes to the owner once (D1/C5). The ubuntu agent-working-planner owns the After Work / review wording: fyi + its review on those lines.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Project-controlled startup context for comparable fresh sessions down at least 40% (W1a measure). 2. Discovery check passes for every role. 3. No hard rule moved to retrieval-only. 4. Owner approval logged before merge.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261220-CONTEXT-STARTUP-INVENTORY

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
CLAUDE.md, .claude/rules/ (if used), .claude/skills/, tests/docs/

## Assumptions / Open Questions
Path-scoped loading behaviour must be verified on this Claude Code version before relying on it.

## Durable state, lifecycle and clocks
None.

## Problem
CLAUDE.md alone is ~7.5k tokens in every session and every subagent.

## Approach
Measure, then move reference material to scoped or on-demand homes in small reversible steps.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
