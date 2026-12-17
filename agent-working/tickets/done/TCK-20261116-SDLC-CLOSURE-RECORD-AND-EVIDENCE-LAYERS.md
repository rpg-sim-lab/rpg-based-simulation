---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS
phase: done
date: 2026-11-16
tags: [ai, agent-monitoring, observability]
---

# TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS

## Title
Every ticket close writes one closure record, and a derived view links ticket, sessions, PR, CI and decision, with no database.

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
SDLC Phase 3, filed by agent-working-planner on 2026-11-16. Filing only: dispatch needs a separate owner go.

The owner chose OD-11, three linked layers with no database, by accepting the designer's recommendation (#715 6910853925). Plan:
- §29a: the evidence lifecycle, L1/L2/L3;
- §39 Phase 3: the objective that every close links ticket → sessions → PR → CI → decision, validated by E5.

Phase 3 can run in parallel with Phase 2. When this lands, the close check's condition 6 ("a closure record exists") switches on.

## Scope
1. **L1, the closure record.** One record per ticket close, written in the PR's tree. It holds:
   - the ticket id and tier;
   - the session ids and roles that worked it;
   - the run ids;
   - the gate verdict ids and their outcomes;
   - the owner-approval comment ids it cites.

   The binding to the PR and head SHA is derived later and not stored (§28 condition 6). The record is written by the same entry point as the closure tool, and by `work close` once that exists.
2. **L2, the derived view.** A read-only generator joins L1 with the monitoring shards, the working log and GitHub PR and CI data, giving ticket → sessions → PR → CI → decision. It is regenerated from main, never hand-edited.
3. **L3, the append.** Week close (or the retro batch PR) appends the merged PR and CI result to each record closed that week. That is never done by a post-merge bot. This holds with or without M1.
4. **Turn on condition 6** in the close check from TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB, still report-only.
5. **Schema.** Add the record to `docs/agent-monitoring/schema.md`, with a compatibility reader: closes from before this ticket have no record, and readers tolerate that.
6. **E5.** Reconstruct 10 closes made after this lands end to end. Zero missing links is the target. Record each gap found.

## Out of Scope
- Attribution fields on tool rows, event labels, SessionEnd and coordination metrics: TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS.
- A database or external store (OD-11 B and C, not chosen).
- Back-filling records for past closes.
- Native OTel export.

## Acceptance Criteria
1. A close made with the closure tool writes exactly one L1 record, and a second write for the same close is refused. Shown by tests.
2. The L2 generator rebuilds the same view twice from the same inputs, byte for byte. A test covers a close with no record from before this ticket.
3. Week close appends L3 for the week's closes. Shown by a test on a temp week.
4. E5 over 10 new closes is recorded as a stored artifact, with each missing link named. The plan's acceptance target is at least 95% complete chains; the result is reported, not tuned to hit the target. **Deferred by design:** this ticket ships the E5 tool (`closure_view.py e5`) and its fixture test, but ten new merged closes with records cannot exist before this PR merges; the real run is carried by `TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES`.
5. The close check's condition 6 reports for a PR without a record. It stays report-only.

## Related Tickets
- TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION
- TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
- TCK-20261116-SDLC-WORK-CLOSE-CLI
- TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS

## Related Docs
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (§29, §29a, §39 Phase 3)
- docs/agent-monitoring/schema.md

## Related Stored Artifacts
- none

## Related Code Areas
- tools/agent-monitoring/record_hand_orchestrated_closure.py
- tools/agent-monitoring/ (week close, generate_retro.py)
- tools/agent-monitoring/gate_ledger.py

## Assumptions / Open Questions
- Where L1 lives (a per-week shard or one file per close) is the implementer's design choice. Bring it to agent-working-planner before code. Watch for the shard merge-conflict patterns already known for the per-week files.
- GitHub reads for L2 use `gh` read-only, with no token in any record.

## Implementation Notes
**Dispatch (agent-working-planner, 2026-12-17).** Handed over by agent-working-planner-u24 (#634 7799226672). Owner go #1093 7799179209: the epic may proceed if M1 isn't slowed. Priority #1093 7799232948: process tickets first, done carefully. Reviewer: agent-working-planner-u24, which reviews the plan stage before any code and the PR by comment.
Conditions:
- (a) The L1 write never fails a close. RPG seats close through the same closure tool, so a failed or refused write warns and the close goes on. AC1's "a second write is refused" means the record is not written twice; it never means a non-zero close.
- (b) Close-check condition 6 (`tools/gate_checks/post_close_check.py`) stays report-only. No CI or gate change that could turn an M1 PR red.
- (c) No host slot and no heavy run while an RPG measurement holds the host (R3a's SimQ re-pin, about 3h after #1154 merges). Check busy_gate / the rpg-planner slot first. Scoped tests only.
- (d) No edits to src/, docs/mechanics, docs/engine or the parity ledger, nor to files on an open M1 branch (#1154, R3a's src/ and SimQ kit).
- (e) Any CLAUDE.md text change needs its own owner yes. Prefer none.
- E5 (AC4) needs 10 closes made after this lands, so it is a follow-up measurement, not a merge blocker. The plan states how and when it runs.
Order: the plan stage (investigation.md, plan.md, test_plan.md, including the L1 location choice) goes to agent-working-planner, then u24; code only after u24's yes.

## Test Summary
Scoped runs only (R3a re-pin live; no whole tests/tools, no ci_lanes --run):
- `python3 -m pytest tests/tools/test_closure_record.py tests/tools/test_closure_view.py tests/tools/test_closure_integration.py -q -p no:cacheprovider` : 54 passed (L1 create-only, week boundary, cross-week refusal, R2 verdict/outcome across weeks; L2 determinism, R1 approval good / wrong issue / 404, R3 duplicate_record, gh failure modes, e5; L3 append, idempotence, pending, offline).
- `python3 -m pytest tests/tools/test_record_hand_orchestrated_closure.py tests/tools/test_record_run.py tests/tools/test_week_close.py tests/tools/test_post_close_check.py -q -p no:cacheprovider` : 209 passed (hook placement, malformed `--approval-ref`, hook failure, fold unchanged with `closure_integration.jsonl` beside it, condition 6 missing / recorded / `recorded (2 files)` / unparseable).
- Guards: `tests/tools/test_agent_working_paths_guard.py`, `tests/tools/test_ci_workflow_test_coverage.py`, `tests/integrity/test_no_duplicate_content_blocks.py`, `tests/tools/test_generate_registry.py`: passed. `ci_lanes --run` not run (host held by R3a); CI runs the lanes.

## Files Changed
- New: `tools/agent-monitoring/closure_record.py`, `closure_view.py`, `closure_integration.py`; `tests/tools/test_closure_record.py`, `test_closure_view.py`, `test_closure_integration.py`, `closure_support.py`.
- Changed: `tools/agent-monitoring/record_hand_orchestrated_closure.py` (hook, `--approval-ref`), `record_run.py` (pipeline hook), `week_close.py` (L3, `--no-integration`); `tools/gate_checks/post_close_check.py` (condition 6); tests of those; `docs/agent-monitoring/schema.md`, `docs/guides/delivery_process.md`.

## Completion Summary
Known gap: AC4 (E5 over ten new closes, stored as an artifact with each missing link named) is not done here; it can only be made after this merges, and goes to TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES.

L1 closure record (create-only, cross-week), L2 derived view (resolves cited approvals, read-only) and L3 week-close integration rows are in; condition 6 now reports (report-only). Cited approvals are shape-checked in L1 and resolved only in L2; `check_attempts` is not read. AC4 (E5 over ten new closes) is deferred to `TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES` because those closes do not exist before merge. Closes before this ticket have no record.
