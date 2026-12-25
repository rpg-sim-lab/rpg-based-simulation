---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Plan: report-only design-fit check

Report-only. The job always exits 0 and calls no model. **The control condition for blocking is not met** (`control_results.md`): one of two FIT controls passed (the review record), the looter control failed, and no replacement was found.

## Files

1. `tools/gate_checks/design_fit_trigger.py`: the detector. `seam_crossing(paths)` is the one seam function: the detector calls it on the diff, and the guide tells a planner to call it on the planned files. Prints each signal with its path, then whether the PR is triggered.
   - Fires only if a `src/` file changed, and on any of: a new `FIELD_RULES` row; a new mechanisms.yaml id; a new module under `src/`; `src/` files routing to more than one domain.
   - `--replay --since <date>` prints the same per merged PR, for the lead's frequency count. Nothing is stored.
2. `tools/gate_checks/design_fit_record.py`: run by the planner right after the review, given the agent id. Refuses a run that is not `architecture-reviewer`, not finished, or whose prompt does not name design-fit. Writes `design_fit.md` in the ticket's artifact folder: the full reply verbatim, model, agent and session id, sha256 of plan.md, the parsed verdict, the reply's hash. Appends one `gate_verdicts` row (gate `design_fit`).
3. `tools/gate_checks/design_fit_check.py`: reads the PR body and the files, prints one state and the model.
4. `.github/workflows/pr-body-lint.yml`: second job "Design fit, report only"; output to the log and step summary.
5. `docs/guides/delivery_process.md`, "Design-fit review": name the two commands; say the detector sees only part of the trigger and the planner's judgement still applies.
6. Tests under `tests/tools/` (see test_plan.md).

## States

| state | when | would block later |
|---|---|---|
| `not_triggered` | no signal | no |
| `pass_fit` | `FIT`; each `Accepted coupling` id is a comment on #1093 | no |
| `pass_owner` | `OWNER_DECISION` and an `Owner decision: #1093 <id>` line that resolves | no |
| `waiting_for_owner` | `OWNER_DECISION` without it | yes |
| `coupled` | `COUPLED`; passes as `overridden` if the gate ledger has that outcome | yes |
| `not_reviewable` | `NOT REVIEWABLE` | yes |
| `no_valid_verdict` | any other word, no line, no reply. Never read as FIT | yes |
| `missing` | no `design_fit.md` | yes |
| `record_mismatch` | no committed row, or the reply hash differs | yes |

A plan changed after the review is printed as a note, not a state: taking findings into the plan is normal. Comment ids are read with `gh api`; if that fails the line says "not checked", never "pass".

## Reviewer model

Proposal: the guide asks the planner to run triggered plans on Opus, and the report prints the model. Reason: on the one constructed flawed plan, Opus said `COUPLED` (blocks) and Sonnet said `OWNER_DECISION` (passes with a comment id). One run each, so a sign, not proof. Cost: about 40 in 100 `src/` PRs trigger. The card names no model and is not edited here; the check does not fail a Sonnet run.

## Before the owner is asked about blocking

1. A second FIT control: a later real plan, expected verdict written before its first run (also the first blind case).
2. Repeat runs: C2 and C3, three each on the same text, expectations first, every run reported.
3. The report's counts: how often the module rule fires on changes the lead judges trivial, what it missed, and how many triggered PRs carry a card verdict.

## Switching to blocking

The owner decides whether and when. It is then one small PR: the job exits non-zero on the "yes" states, for PRs **created** at or after a UTC timestamp written in the workflow (the GitHub event's `created_at`, not the ticket's date). PRs already open stay report-only. No branch protection change is part of this. Revert: that PR.

## Left out, or split off

- **Split: plan-to-code seam drift (scope 8, AC7).** It needs a machine-readable seam list and cross-package import analysis, and stays report-only by the ticket's own words. File it as its own ticket.
- **Dropped:** a "new dataclass" rule; stored trigger counts; any change to the reviewer card.
- **Not detected:** a shared mechanism added inside an existing file; a field read from another domain.

## Decisions for the planner

1. Scope 1 says the route test "word for word". Proposed instead: add the new-module rule and apply the route test to `src/` files only. Word for word it misses #1359 and #1310 and fires 14 PRs only because of tests or tools.
2. The split of scope 8.
3. The Opus proposal.

## Acceptance criteria

| AC | covered by |
|---|---|
| 1 | file 1; fixtures (changed if decision 1 is refused) |
| 2 | file 3; report-only, so "fails" means the state is reported |
| 3 | `record_mismatch` |
| 4 | per-PR output and `--replay` |
| 5 | not met and not claimed: no blocking |
| 6 | files 4 and 6 |
| 7 | moves to the split ticket |

## Durable state, lifecycle and clocks

`design_fit.md`: written once per review, replaced by a rerun, lives with the ticket's artifacts. The `gate_verdicts` row is append-only. No simulation state.
