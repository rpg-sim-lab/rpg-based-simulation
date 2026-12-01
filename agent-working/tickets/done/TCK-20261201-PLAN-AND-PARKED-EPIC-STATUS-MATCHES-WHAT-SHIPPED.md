---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261201-PLAN-AND-PARKED-EPIC-STATUS-MATCHES-WHAT-SHIPPED
phase: done
date: 2026-12-01
tags: [ai, documentation, governance, planning]
---

# TCK-20261201-PLAN-AND-PARKED-EPIC-STATUS-MATCHES-WHAT-SHIPPED

## Title
Agent-working plan files, parked epics and paused epics carry the status their own records already state

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Owner go: #715 7300145763, item 2. Source: plan-scout's read-only reports (2026-12-01). agent-working-planner-u24 rechecked them against origin/main b7ae07560. Docs and ticket text only.

The rule "every named ticket is in done/" reproduces at 71 files under `docs/plans/` (outside `archive/`). It does not show that a plan is finished: the 71 include living indexes, reference docs, specs not yet run and an explicit IDEA. By `tools/sessions/route.py` owner: codebase 21, agent-working 14, rpg 13, testing 5, perf 3, asset 3, architecture 2, unowned 10. Only agent-working's 14 are in this ticket; the rest go to their owners as findings.

## Scope
1. **`docs/plans/agent_infrastructure/` set `status: historical`, in place (no move, so links hold), with one dated line naming the evidence.** Read each file first; if an open item is found, leave it active and say so in Implementation Notes.
   - `github_delivery_process/plan.md` (epic folder in done/; §8's `todos/` path is stale).
   - `ai_first_hardening_epics/workflow_reliability_epic.md` (M1 shipped, M3 resolved; M2 instrumentation shipped, its lock-or-convention call lives in the experiment file).
   - `ai_first_hardening_epics/telemetry_retention_epic.md` (M1 superseded, M2 and M3 shipped).
   - `ai_first_hardening_epics/agent_evaluation_foundation_experiment.md` (all 3 exit criteria met, decision recorded).
   - `ai_first_hardening_epics/standalone_items.md`, after marking the headings of items 3 and 4 SHIPPED (`roadmap.md` rows 11 and 12).
2. **Same folder, stay `active`; do not flip:** the architecture audit (its epic is live), `agent_working_direction.md`, `plans_tracking.md` (living), `governance_capability_policy_epic.md` (roadmap item 17 open), `guardrail_enforcement_epic.md` (M4's two-retro confirmation is not recorded), `model_routing_mechanical_agents_experiment.md` and `task_success_rate_metric_experiment.md` (not yet run), `ticket_claim_detection_experiment.md` (kill decision not recorded), `llm_security_mapping.md` (reference).
   - Correct false text only: `agent_working_direction.md` session-layer row ("planned ... nothing built yet"; the folder is in `done/session-layer/`); the two epics' "Tracking ticket: not yet created" lines where a done ticket names the work.
3. **`AI_FIRST_SDLC_DECISION_SUMMARY.md`:** "Status: proposal, nothing implemented" becomes a dated line: Phase 0 and the safe slice of Phase 1 shipped (7 done tickets), decisions in `SDLC_DECISION_RECORD.md`, which wins.
4. **`plans_tracking.md`:** declared-status cells follow what this ticket changes, with a dated note that the 59-row/200-file counts are the 2026-10-31 ones. No rebuild.
5. **Paused todos/ epics:** `TCK-20261109-EPIC-DISTRIBUTED-WORKERS-EXPERIMENT` and `TCK-20261109-EPIC-NEXT-GENERATION-ENGINE`, `## Status` to exactly `BLOCKED` (the staleness tool compares the whole section body). The reason goes in Assumptions / Open Questions, citing each epic's own `SEQUENCE.md` (#715 6917359910 and 6911759453; stages 3-5 after M1). Children keep their own statuses: `DISTRIBUTED-WORKERS-CONTRACT-DOCS` may proceed, and the step-registry ticket is open.
   - `TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION` is NOT marked: the owner reopened it in the same comment.
6. **Parked backlogs:** `## Status` OPEN to `BLOCKED` for the 6 epic tickets whose folder has a `PARKED.md` (4 hud-*, 2 live-map-*), with one line pointing at `PARKED.md`. `BACKLOG` is not in `WORKFLOW_STATUS_VALUES`, so it is not used. The 7th folder, `intention-log-first-class`, has no epic ticket. The 8 parked child tickets are unchanged: their folder says parked.
7. **`backlogs/codex-runtime-activation/`:** the epic and the pilot, `## Status` OPEN to `BLOCKED`; both bodies already say so. OD-6 (kept as legacy) is cited in the epic; whether it closes the epic is the owner's call and not made here.
8. **`TCK-20261027-SESSION-ROUTE-OTHERS-OWNS-BEAT-CATCHALL-ROUTE`:** `git mv` from `inprogress/` to `todos/`. It was never dispatched and no seat holds it; it waits for the owner's precedence choice.

## Out of Scope
- Files owned by another domain, the 10 unowned files, `docs/architecture/**`, `docs/plans/systemic_world/**`.
- Any change to `epic_staleness_check.py`: BLOCKED already does what is needed.
- Moving files into `docs/plans/archive/`; deleting anything; the 19 legacy `epic-NN` files.
- `backlogs/` statuses of `TCK-20260710-EXECUTABLE-WORKFLOW-RUNTIME` and `TCK-20260728-CONTEXT-EFFICIENT-RETRIEVAL-EPIC` (`BACKLOG`, non-canonical, long-standing).

## Acceptance Criteria
1. `python3 tools/agent-monitoring/epic_staleness_check.py` lists the two paused epics under "Informational: BLOCKED epics", not under stale. Before and after output are in the close.
2. `python3 tools/validate_frontmatter.py <file>` passes for every changed file (one path per call).
3. Each historical flip carries its evidence line; Implementation Notes list every file of items 1 and 2 with its verdict.
4. `planning_doc_staleness_check.py` no longer lists the two `standalone_items.md` findings.
5. `git diff --name-only origin/main` holds only `docs/plans/agent_infrastructure/**`, `docs/REGISTRY.yaml`, and `agent-working/**`.

## Related Tickets
- TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION
- TCK-20260817-EPIC-STALENESS-STATUS-AWARE-EPIC
- TCK-20261116-DOC-CLASSIFICATION-LIST (lists, changes nothing; later sweep)

## Related Docs
- docs/plans/agent_infrastructure/plans_tracking.md
- docs/guides/agent_monitoring.md ("Epic Staleness Check")

## Related Stored Artifacts
- none

## Related Code Areas
- tools/agent-monitoring/epic_staleness_check.py (read only)
- tools/gate_checks/planning_doc_staleness_check.py (read only)

## Assumptions / Open Questions
- Claim: no pytest is needed. A docs-registry regeneration is light; knowledge-index-update stays held.
- The epic tickets in item 5 were filed by architecture-planner-u24 (closed). The owner named them in the decision; architecture-planner gets an fyi.

## Durable state, lifecycle and clocks
N/A: no src change. Docs and ticket text.

## Problem
Plan files and paused or parked epics carry statuses their own records contradict, so the staleness hook flags paused epics every session and readers treat shipped plans as live.

## Approach
Flip only statuses that each file's own text or a done ticket proves; leave the rest active and say why; route other domains' files to their owners.

## Revert Path
Revert the PR. Docs and ticket text only.

## Implementation Notes
Verdict for each of the 14 files in items 1 and 2 (paths under `docs/plans/agent_infrastructure/`, `H/` = `ai_first_hardening_epics/`):

| File | Verdict | Ground |
|---|---|---|
| `github_delivery_process/plan.md` | historical | read in full; the six children, the hotfix and the separate vocabulary check are done. No "after" cost number is recorded; the plan's M6 deliverable is the tool |
| `H/workflow_reliability_epic.md` | **stays active** (differs from item 1) | read in full; its own acceptance signal says "M2: instrumentation met, decision gate open". The window started 2026-09-07, a quarter ends about 2026-12-06, and no lock-or-convention decision was found. The experiment file does not record it either |
| `H/telemetry_retention_epic.md` | historical | read in full; M1 superseded, M2 and M3 shipped (both docs exist, tickets done). Its M3 acceptance line is not worded "met" but the body says M3 is shipped |
| `H/agent_evaluation_foundation_experiment.md` | historical | read in full; 3 of 3 exit criteria met and the decision recorded; the results file exists |
| `H/standalone_items.md` | historical, headings 3 and 4 marked SHIPPED | read in full; item 3's ticket recovers 26 of 45 flagged rows and flags the rest, as the item's own constraint allows; item 4 shipped with the Codex side compared on `AGENTS.md` |
| `AI_FIRST_SDLC_ARCHITECTURE_AUDIT.md` | stays active | its epic is live (not re-read in full) |
| `agent_working_direction.md` | stays active; session-layer row corrected | living index |
| `plans_tracking.md` | stays active; delivery-plan cell and a dated note | living index |
| `H/governance_capability_policy_epic.md` | stays active; "Tracking ticket" line corrected | roadmap item 17 open (not re-read in full) |
| `H/guardrail_enforcement_epic.md` | stays active; "Tracking ticket" line corrected | M4's two-retro confirmation not recorded, per item 2 (not re-read in full) |
| `H/model_routing_mechanical_agents_experiment.md` | stays active | no results section: not yet run |
| `H/task_success_rate_metric_experiment.md` | stays active | no results section: not yet run |
| `H/ticket_claim_detection_experiment.md` | stays active | kill decision not recorded (exit, kill and limits sections read) |
| `llm_security_mapping.md` | stays active | reference (not re-read in full) |

- The "Tracking ticket: not yet created" lines in `H/workflow_reliability_epic.md` and `H/review_independence_epic.md` also look out of date. Item 2 names only two epics, so they are unchanged.
- Parked backlog epics changed (item 6): the four `hud-*` and the two `live-map-*` epic tickets.
- Item 8 is a `git mv` only; the ticket text is unchanged.
- The ticket file came from the planner's commit 445bca2fb with `git show`, not a path checkout.

## Test Summary
Result: no pytest run, by dispatch; tool checks only: frontmatter validation passed on every changed Markdown file, and both staleness tools show the expected change.
Record: /mnt/data2/tmp-u24/plan_status/epic_staleness_before.out, epic_staleness_after.out, planning_doc_staleness_before.out, planning_doc_staleness_after.out, validate_frontmatter.out.
AC1: the two paused epics moved from "Stale epics" to "Informational: BLOCKED epics"; `TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION` stays listed as stale, as intended.
AC4: the two `standalone_items.md` findings are gone (5 findings before, 3 after).

## Files Changed
- docs/plans/agent_infrastructure/: github_delivery_process/plan.md, AI_FIRST_SDLC_DECISION_SUMMARY.md, agent_working_direction.md, plans_tracking.md, and in ai_first_hardening_epics/: telemetry_retention_epic.md, agent_evaluation_foundation_experiment.md, standalone_items.md, governance_capability_policy_epic.md, guardrail_enforcement_epic.md
- agent-working/tickets/: 2 paused epics (todos/), 6 parked backlog epics, the Codex epic and pilot (backlogs/), TCK-20261027-SESSION-ROUTE-... moved from inprogress/ to todos/
- docs/REGISTRY.yaml (regenerated)

## Completion Summary
Agent-working's plan files, paused epics and parked epics now carry the status their own records state. Four plan files are historical with a dated evidence line.

`workflow_reliability_epic.md` was proposed for the same change and stays active, because its ticket-claim decision gate is still open. No other domain's files were touched.
