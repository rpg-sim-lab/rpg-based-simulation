---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2
phase: open
date: 2026-12-06
tags: [delivery, process-improvement]
---

# TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2

## Title
Stop committing docs/REGISTRY.yaml so queued PRs stop conflicting on it (option B, Phase 2)

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Phase 2 of option B (owner R1 #1045 7451903965; pick 7452132670), carried from TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS, whose Phase 1a shipped the shared loader. Plan stage started 2026-12-18 (planner dispatch). Gates before code: (1) TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS (Phase 1b, PR #1169) merged; (2) the one owner ask (plan.md, "Owner ask") answered yes and logged on #1093; (3) an empty PR queue for the landing (untracking gives any PR still carrying the file a one-time modify/delete conflict); the lead picks the moment. Lead ruling Q1: it goes as filed, untrack plus .gitignore, the loader regenerates on demand, no bot or CI commits to main.

## Scope
As filed in the parent's Scope, Phase 2:
- `git rm --cached docs/REGISTRY.yaml` plus a `.gitignore` line (same path; the loader writes it on demand).
- done_checker `registry_entry_regenerated` checks the closing ticket's entry in a fresh in-memory generation, not the committed file.
- Drop `TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`; keep the "real tree generates with rc 0" test.
- Retire the merge driver, the post-merge/post-commit regen hooks and the pre-push stale-registry advisory (check E); record_hand_orchestrated_closure stops writing the file.
- Codebase health baseline/snapshot: retire or recompute the registry-size metric (codebase-owned: its seat's OK).
- CLAUDE.md (After Work "stage REGISTRY" lines, the driver paragraph, the Graphify "query it with grep" line) and delivery_process.md wording.

## Out of Scope
- Retiring the registry re-sync gate (`tools/test_architecture/registry_resync_skip.py`) and its CI jobs: its own ticket once Phase 2 shows REGISTRY-only re-syncs have stopped.
- Monitoring shards' `merge=union` path.

## Acceptance Criteria
1. The owner's yes is logged on #1045 before Implement, naming the CLAUDE.md, delivery_process and CI-test changes.
2. Two PRs that each close a ticket, merged one after the other, leave the second MERGEABLE on GitHub with no re-sync (real PRs, or a driverless `merge-tree` of both heads onto main).
3. done_checker still fails a close whose ticket is absent from done/ or not tracked/staged.
4. `grep` on `docs/REGISTRY.yaml` works once any loader call or `make docs-registry` has written it; the Graphify/CLAUDE.md wording says so.

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (parent; options, readers, Phase 1a)
- TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS (blocks this)
- TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX (the driver this retires)

## Related Docs
- CLAUDE.md (After Work; Graphify Integration; Proactive Tool Use)
- docs/guides/delivery_process.md
- docs/README.md ("The doc registry")

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS/ (once closed)

## Related Code Areas
- docs/REGISTRY.yaml
- tools/gate_checks/done_checker_static.py
- tools/hooks/registry_post_merge_regen.sh
- tools/hooks/post-commit-reindex.sh
- tools/delivery/pre_push_advisory_hook.py
- tools/agent-monitoring/record_hand_orchestrated_closure.py
- tests/tools/test_generate_registry.py
- .gitattributes
- Makefile

## Assumptions / Open Questions
- Lands only on an empty PR queue; the lead picks the moment.

## Durable state, lifecycle and clocks
N/A: no src change. The registry becomes a local cache rebuilt from tracked sources.

## Problem
Every merge leaves every queued PR CONFLICTING on the committed `docs/REGISTRY.yaml`, because GitHub's merge never runs the local regen driver; each needs an S7 re-sync, a CI rerun and a new merge command.

## Approach
Untrack the file once every reader goes through the loader; move done_checker's check in-memory; retire the driver, hooks and drift test.

## Revert Path
Revert the PR, then one `make docs-registry` and commit, which re-tracks the file.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
