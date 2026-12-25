---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE
artifact_type: investigation
date: 2026-12-25
tags: [process-improvement]
---

# Investigation

Planner's count on main 4551cca03, 2026-12-25: 240 line references in 14 docs of the six non-RPG folders; about 190 are in records, about 50 in 10 living docs. The worker adds one row per living doc.

Scan of the living group before the edits: 49 references in 10 docs. After: 0.

| Living doc | Before | After | Stale claim found |
|---|---|---|---|
| `docs/agent-monitoring/schema.md` | 3 | 0 | duplicate block in the W36 shard (note 2) |
| `docs/guidelines/artifact_retention_classification.md` | 4 | 0 | none |
| `docs/observability/api_request_tracing.md` | 5 | 0 | none |
| `docs/observability/hard_law_monitor.md` | 1 | 0 | none |
| `docs/observability/retrieval_retention_redaction_policy.md` | 7 | 0 | none |
| `docs/simulation_quality/current_state.md` | 3 | 0 | `ActionIntentAdapter` has callers (note 1) |
| `docs/simulation_quality/event_type_coverage.md` | 3 | 0 | none |
| `docs/simulation_quality/quality_scoring_contract.md` | 16 | 0 | a deleted rule named as present (note 3) |
| `docs/testing/mutation_baseline_method.md` | 4 | 0 | none |
| `docs/testing/regression_policy.md` | 3 | 0 | none |

The `schema.md` example inside a fenced JSON block is not read by the scan and is unchanged.
