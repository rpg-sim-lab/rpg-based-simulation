---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
phase: open
date: 2026-12-17
tags: [process-improvement]
---

# TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK

## Title
Every src PR declares its design-fit status, with a report-only CI hint and no LLM

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 8; src 0; layers 0

## Request Summary
Owner decision #1093 7800994277 (2026-12-17) sets up a design-review harness in four tiers. This ticket is T1, the pipeline gate left out of TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS as its ruling R4.
- T0 (fitness functions in tests/architecture) goes to testing-planner, filed separately.
- T2 is the capped LLM design-fit review (7800006115), in the DESIGN-FIT ticket.
- T3 is the lead's design read and the owner-catch log.
- Tokens are spent only at T2. T1 runs no LLM.
Routing: the owner gives T1 to agent-working-designer. It comes after DESIGN-FIT and stays outside M1's critical path. Filed by agent-working-planner-u24 on lead-planner-u24's finding. Review chain: agent-working-planner-u24, then agent-working-designer (via #634, lead to lead), then lead-planner-u24's R-check.

## Scope
Narrowed 2026-12-25 (planner and lead): the first PR is report-only, and the author declares the trigger. Items marked **moved** wait until blocking is proposed; this ticket does not claim them.

1. **A declared line** in the body of every PR that changes `src/`: `Design-fit: <path of design_fit.md or link to the reply>` or `Design-fit: not triggered, because <reason>`. The template and `pr_render.py` ask for it; a report-only job says when it is missing, the reason is empty or the path does not exist.
2. **A hint** next to the line, from the merge-base diff: a new `FIELD_RULES` row, a new mechanisms.yaml entry, a new module under `src/`. It never decides the result.
3. **A recorder** writes `design_fit.md` from a real reviewer run, and the guide gets a fixed dispatch prompt. **Moved:** the check that a record is genuine.
4. **Counts:** read by the lead after 30 `src/` PRs from the bodies and job summaries. **Moved:** `--replay`.
5. **Moved:** the blocking check, its states and its rollout.

6. **Reviewer controls before any blocking** (lead ruling, 2026-12-17, after the DESIGN-FIT eval: both pre-hold arms COUPLED, and the rework control COUPLED, not FIT). A reviewer that has never returned FIT may always answer COUPLED, and T1 would then block everything. The plan pre-registers at least 2 FIT controls, from done tickets that added a clearly neutral durable record or mechanism, plus 1 more COUPLED case if one exists. Each expectation is written before its run. T1 stays report-only until the reviewer returns FIT on them. The lead's 12-31 count of live replies adds evidence but is not a control. DESIGN-FIT merged with its AC3 unmet (owner #1093 7806357614): its only FIT control returned COUPLED, and no run has read the live principles page yet. These controls are the first runs on the live page, and they carry that gap.
7. **Moved:** resolving accepted-coupling ids.
8. **Plan-to-code seam drift:** moved to `TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT` (planner ruling, 2026-12-25).

## Out of Scope
- T0 fitness functions (testing-planner).
- The T2 reviewer text (DESIGN-FIT ticket).
- Any `src/` edit; the detector only reads `src/`.
- `.claude/workflows/implement-ticket.js`, unless the plan shows a reason (owner ask).
- CLAUDE.md text (its own owner ask).
- Branch protection or ruleset changes (owner).

## Acceptance Criteria
1. A `src/` PR with a missing line, an empty reason or a path that does not exist is reported; each has a test. The hint fires on each of its three signals, stays quiet on a bug fix, a tuning value, docs, tests and tooling, and never changes the result.
2. **Moved** (only if blocking is proposed): the pass and fail states.
3. **Moved:** a `design_fit.md` with no matching run record fails.
4. The job prints, per PR, the line and the signals.
5. **Moved:** blocking and its rollout. The job exits 0, so no open PR turns red.
6. tests/tools passes on GitHub CI, and the new job runs in CI with zero LLM calls.
7. Moved with scope 8 to `TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT`.

## Related Tickets
- TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT (child: scope 8, split 2026-12-25)
- TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS (T2; D3 seam test; R4)
- T0 fitness-functions ticket (testing-planner, to be filed)
- TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB (existing close check, post_close_check.py)

## Related Docs
- docs/guides/delivery_process.md ("Design-fit review", added by DESIGN-FIT)
- .claude/agents/architecture-reviewer.md (design-fit mode)
- docs/world_rules/design_principles.md (when published)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS/ (after DESIGN-FIT closes)

## Related Code Areas
- src/engine/checkpoint_fields.py (read only)
- registries/mechanisms.yaml (read only)
- tools/sessions/route.py
- tools/agent-monitoring/gate_ledger.py
- tools/gate_checks/ (new detector and check)
- .github/workflows/ (the new job's home: the investigation picks pr-body-lint.yml, owned here, or test.yml, which is testing-planner's)

## Assumptions / Open Questions
1. What counts as a "durable dataclass" mechanically.
2. Where the job lives, and whether it reads the PR diff via GITHUB event data or git.
3. How the check finds the ticket for a PR (the PR body's `Closes:` lines, as pr_render.py writes them).
4. What the run-id check can verify (that a run row exists with role architecture-reviewer and mode design-fit) and what it cannot (that the reply text came from that run unedited). Name that gap.
5. The rollout start (scope 5).

## Durable state, lifecycle and clocks
N/A: CI and tooling only; no simulation state. `design_fit.md` is a per-ticket artifact that lives with the ticket's staging, then stored, artifacts.

## Problem
The design-fit review is advice only: nothing stops a triggered PR merging without one, as #1154 S3 nearly did.

## Approach
Use a deterministic detector on the diff and a no-LLM CI check for a recorded reply tied to a real run, rolled out so open M1 PRs stay green.

## Revert Path
Revert the PR, or switch the job to report-only.

## Implementation Notes
(to be filled by the implementer)

## Test Summary
(to be filled by the implementer)

## Files Changed
(to be filled by the implementer)

## Completion Summary
(to be filled by the implementer)
