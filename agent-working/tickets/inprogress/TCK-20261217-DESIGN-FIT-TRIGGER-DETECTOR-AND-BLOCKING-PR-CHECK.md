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
A PR that adds a durable record, a mechanism or a cross-domain seam must carry a real design-fit reply, checked in CI without an LLM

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
1. **Deterministic trigger detector** on a PR's diff (base...head). It fires on:
   - a new row in `src/engine/checkpoint_fields.py` `FIELD_RULES`, or a new durable dataclass (the investigation defines "durable" mechanically, e.g. a class reached from checkpoint or state serialization);
   - a new `registries/mechanisms.yaml` entry;
   - a seam crossing, using the DESIGN-FIT ticket's D3 test word for word: the changed files route to more than one domain under `tools/sessions/route.py`, or the PR adds a field that code owned by another domain reads. The guide and the detector share one function, so they cannot disagree.
   It prints which rule fired and on which path or line.
   It fires only when the PR changes `src/`, matching the guide's rule (E1, #634 7801467034; lead ruling: src only, per owner 7799831239). A PR whose files are all outside `src/` is never triggered.
2. **Blocking CI check.** A triggered PR must carry a recorded design-fit reply in its ticket's staging or stored artifacts (proposed: `design_fit.md`) holding the 150-word reply and its `Verdict:` line.
   - Fail: missing, `NOT REVIEWABLE`, or `COUPLED` without a gate_ledger override (`tools/agent-monitoring/gate_ledger.py`).
   - Pass: `FIT` (with any `Accepted coupling` id resolved, scope 7), or `OWNER_DECISION` citing the owner's #1093 comment id.
   - The check runs no LLM, so it costs zero tokens in CI.
3. **The reply must come from a real review run.** CLAUDE.md's hard rule against editing an artifact just to make a gate pass applies to this gate too: a hand-written `design_fit.md` with no real run behind it is that failure.
   - `design_fit.md` records the reviewer run id (agent run or session id plus the run record), and the check verifies the run exists in the monitoring data.
   - The plan states what "exists" means and what it cannot prove.
4. **Trigger counts.** The detector writes or prints per-PR trigger counts (which rule fired), so the lead's frequency review around 2026-12-31 (#634 7800825122, L1) can use them.
5. **Rollout and M1 safety.** The plan proposes how this goes blocking without turning open M1 PRs red. For example: it starts report-only for N days, and it applies only to tickets dated after it lands, or to PRs opened after. Making it blocking is the owner's decision (7800994277). The plan names the exact date or commit when the block starts.

6. **Reviewer controls before any blocking** (lead ruling, 2026-12-17, after the DESIGN-FIT eval: both pre-hold arms COUPLED, and the rework control COUPLED, not FIT). A reviewer that has never returned FIT may always answer COUPLED, and T1 would then block everything. The plan pre-registers at least 2 FIT controls, from done tickets that added a clearly neutral durable record or mechanism, plus 1 more COUPLED case if one exists. Each expectation is written before its run. T1 stays report-only until the reviewer returns FIT on them. The lead's 12-31 count of live replies adds evidence but is not a control. DESIGN-FIT merged with its AC3 unmet (owner #1093 7806357614): its only FIT control returned COUPLED, and no run has read the live principles page yet. These controls are the first runs on the live page, and they carry that gap.
7. **Accepted coupling.** A reply that returns FIT with "Accepted coupling: <id>" (DESIGN-FIT's rule after the lead's ruling) passes only if `<id>` resolves to a comment on #1093 (read-only `gh api`).
8. **Plan-to-code seam drift** (lead finding 2026-12-17, owner catch #2 on #1154: `selected_lead(state, entity, material: str)` appeared at code time, not in the plan). A deterministic diff check: a new public function in `src/` that another package imports, and that the plan's seam list (DESIGN-FIT's required list of added functions or seams that code outside the module calls, with signatures) does not name, is flagged report-only, and the planner reruns design-fit on the diff. This check stays report-only even after scope 2 goes blocking, unless the owner rules otherwise.

## Out of Scope
- T0 fitness functions (testing-planner).
- The T2 reviewer text (DESIGN-FIT ticket).
- Any `src/` edit; the detector only reads `src/`.
- `.claude/workflows/implement-ticket.js`, unless the plan shows a reason (owner ask).
- CLAUDE.md text (its own owner ask).
- Branch protection or ruleset changes (owner).

## Acceptance Criteria
1. The detector fires on each of the three triggers and stays quiet on a bug fix, a tuning value, docs, tests and tooling. Fixture diffs cover each case, including the #1154 S3 diff as a positive case.
2. The CI check fails for missing, NOT REVIEWABLE and un-overridden COUPLED replies, and passes FIT and owner-cited OWNER_DECISION. Each has a test.
3. A `design_fit.md` with no matching run record fails, with a test.
4. Trigger counts are reported per PR.
5. Blocking starts only after the scope 6 controls return FIT, recorded in a stored artifact. No open M1 PR turns red because of this change. The rollout in scope 5 is applied and stated in the PR body.
6. tests/tools passes on GitHub CI, and the new job runs in CI with zero LLM calls.
7. The seam-drift check (scope 8) flags a fixture diff that adds an imported public function the seam list does not name (the #1154 `selected_lead` case), stays quiet when the list names it, and is report-only. Each has a test.

## Related Tickets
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
