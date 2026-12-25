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

Version 2 (planner review of 776ce3159). Report-only. The job always exits 0 and calls no model. **The control condition for blocking is not met** (`control_results.md`): one of two FIT controls passed (the review record), the looter control failed, and no replacement was found.

## Files

1. `tools/gate_checks/design_fit_trigger.py`: the detector. `seam_crossing(paths)` is the one seam function: the detector calls it on the diff, and the guide tells a planner to call it on the planned files. Prints each signal with its path, then whether the PR is triggered.
   - Fires only if a `src/` file changed, and on any of: a new `FIELD_RULES` row; a new mechanisms.yaml id; a new module under `src/`; `src/` files routing to more than one domain. The new-module signal is printed on its own line, apart from the other three, so the counts show what it adds.
   - **This rule set is accepted for report-only, not for blocking:** it was fitted to the eight cases.
   - `--replay --since <date>` prints the same per merged PR, for the lead's frequency count. Nothing is stored.
2. `tools/gate_checks/design_fit_record.py`: run by the planner right after the review, given the agent id. Refuses a run that is not `architecture-reviewer`, not finished, or whose prompt does not name design-fit. Prints the parsed state at once and exits non-zero on `no_valid_verdict` and `not_reviewable`, after writing the record, so the planner sees it the same day. Writes `design_fit.md` in the ticket's artifact folder: the full reply verbatim, model, agent and session id, sha256 of plan.md, the parsed verdict, the reply's hash. Appends one `gate_verdicts` row (gate `design_fit`).
3. `tools/gate_checks/design_fit_check.py`: reads the PR body and the files, prints one state and the model.
4. `.github/workflows/pr-body-lint.yml`: second job "Design fit, report only"; output to the log and step summary.
5. `docs/guides/delivery_process.md`, "Design-fit review": name the two commands; say the detector sees only part of the trigger and the planner's judgement still applies; add the fixed dispatch prompt below; add "do not override the model to a smaller one".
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

## Dispatch prompt

Only 5 of 22 runs gave a card verdict. The guide gets this one prompt, used as written, with the three paths filled in:

> Mode: design-fit. Ticket: <path>. Plan: <path>. Investigation: <path, or "none">. Follow the card's "Design fit" section: its inputs, its limits and its reply shape, and nothing else. Reply with that block only, at most 150 words, and no heading or text around it. The `Verdict:` value is exactly `FIT`, `COUPLED` or `OWNER_DECISION`. If the card says the plan cannot be reviewed, reply `NOT REVIEWABLE: <what is missing>` instead.

That the fixed prompt yields card verdicts is not tested; the report's counts will show it.

## Reviewer model

No model is required. The card names none, so a run uses the calling seat's model unless overridden; the guide says only not to override it to a smaller one, and the report prints the model. On the one constructed flawed plan Opus said `COUPLED` and Sonnet `OWNER_DECISION`, one run each, which is too little to decide on. Decide after the repeat runs.

## Safety of the job

- The PR body is untrusted. It reaches the script only through an environment variable, as in the existing job; it is never interpolated into a shell line.
- A ticket id is used in a path only if it matches `TCK-[0-9]{8}-[A-Z0-9-]+` in full. A comment id is digits only.
- A comment id that resolves proves only that the comment exists. `pass_owner` and `Accepted coupling` print "comment exists, content not checked".
- No `Closes:` line is `missing`, printed as "no ticket named in the PR body", because the fix differs.
- If the detector or check crashes, the script prints "check did not run: <error>" and exits 0. It never prints `not_triggered`. A failed setup step is covered the same way: the steps are `continue-on-error`, and a last step prints that line when no state was written.

## Before the owner is asked about blocking

1. A second FIT control: a later real plan, expected verdict written before its first run (also the first blind case).
2. Repeat runs: C2 and C3, three each on the same text, on Opus and again on Sonnet, expectations first, every run reported.
3. The rule set judged on PRs it was not fitted to.
4. The report's counts: how often the module rule fires on changes the lead judges trivial, what it missed, and how many triggered PRs carry a card verdict.

## Switching to blocking

The owner decides whether and when. It is then one small PR: the job exits non-zero on the "yes" states, for PRs **created** at or after a UTC timestamp written in the workflow (the GitHub event's `created_at`, not the ticket's date). PRs already open stay report-only. No branch protection change is part of this. Revert: that PR.

## Left out, or split off

- **Split: plan-to-code seam drift (scope 8, AC7)** into `TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT` (P3, report-only). It needs a machine-readable seam list and cross-package import analysis.
- **Dropped:** a "new dataclass" rule; stored trigger counts; any change to the reviewer card.
- **Not detected:** a shared mechanism added inside an existing file; a field read from another domain.

## Acceptance criteria

| AC | covered by |
|---|---|
| 1 | file 1; fixtures |
| 2 | file 3; report-only, so "fails" means the state is reported |
| 3 | `record_mismatch` |
| 4 | per-PR output and `--replay` |
| 5 | not met and not claimed: no blocking |
| 6 | files 4 and 6 |
| 7 | moved to the split ticket |

## Durable state, lifecycle and clocks

`design_fit.md`: written once per review, replaced by a rerun, lives with the ticket's artifacts. The `gate_verdicts` row is append-only. No simulation state.
