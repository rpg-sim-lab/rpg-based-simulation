---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS
phase: open
date: 2026-12-06
tags: [delivery, process-improvement]
---

# TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS

## Title
The two codebase impact reports read the registry through the shared loader (Phase 1b)

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Request Summary
Phase 1b of TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (option B, owner #1045 7452132670). The lead split Phase 1 at #1045 7460363092 (D1): 1a (the loader `tools/registry_cache.py` and the three agent-working readers) shipped first; these two readers are codebase-owned and wait for codebase-planner's OK. Phase 2's owner ask waits for this ticket.

## Scope
- `codebase/reports/code_health_impact.py::load_registry_entries`: the default (no path) goes through `registry_cache.registry_entries()`; an injected path is read as today; a missing or ungeneratable registry no longer returns `[]`: the report marks its registry section `unavailable: <reason>`.
- `codebase/reports/pr_impact_report.py` (l.55 on 27ebb86b8): stop passing `repo_root / "docs" / "REGISTRY.yaml"`; pass nothing.
- Tests for both, including the unavailable case (never a populated-looking empty section).

## Out of Scope
- `codebase_health_baseline.py` / `codebase_health_snapshot.py` (they measure the committed file; Phase 2 retires or recomputes that metric).
- Any change to the loader itself.

## Acceptance Criteria
1. codebase-planner OKs the two hunks before Implement (cited in the ticket).
2. Both reports load through the loader by default; an explicit path is unchanged.
3. A test per report: generator failure gives the `unavailable` marker, not an empty section.
4. The parent ticket's AC1 rows 4-5 are met.

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (parent, Phase 1a; plan §5 rows 4-5)
- TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 (waits for this)

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS/plan.md (once closed)

## Related Code Areas
- codebase/reports/code_health_impact.py
- codebase/reports/pr_impact_report.py
- tools/registry_cache.py

## Assumptions / Open Questions
- Needs a codebase seat (none running on 12-06).

## Durable state, lifecycle and clocks
N/A: advisory report tooling, no src change.

## Problem
Both reports still open the committed `docs/REGISTRY.yaml`, and a missing file silently yields `[]`; Phase 2 cannot untrack the file while they do.

## Approach
Two small default-path hunks plus tests, as planned in the parent's plan §5.

## Revert Path
Revert the PR; the reports open the committed file again.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
