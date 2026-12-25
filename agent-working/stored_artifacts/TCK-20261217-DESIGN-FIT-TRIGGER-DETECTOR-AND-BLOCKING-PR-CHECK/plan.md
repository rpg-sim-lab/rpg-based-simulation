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

Version 3 (design check of version 2 by agent-working-planner on ubuntu: go with these changes). Report-only. The job always exits 0 and calls no model. **The control condition for blocking is not met** (`control_results.md`): one of two FIT controls passed (the review record), the looter control failed, and no replacement was found.

## Files

1. `tools/gate_checks/design_fit_trigger.py`: the detector. Prints each signal with its path, then the result.
   - Looks only at PRs that change a `src/` file. Three signals: a new `FIELD_RULES` row; a new mechanisms.yaml id; a new module under `src/`.
   - A new row or a new id means **triggered**. A new module alone means **possible trigger**, printed as "new module only: planner judges".
   - **This rule set is accepted for report-only, not for blocking:** it was fitted to the eight cases.
   - No route test. Of 970 files under `src/`, 960 route to rpg alone and the 10 in `src/perf` to rpg and perf, so the signal would fire only on a `src/perf` edit and says nothing about a seam.
   - `--replay --since <date>` prints, per merged PR, the signals and the record state, for the lead's frequency count. It reads the PR body with `gh` and the artifacts at the merge commit; what it cannot read is "not checked". Nothing is stored.
2. `tools/gate_checks/design_fit_record.py`: run by the planner right after the review, given the agent id. Refuses a run that is not `architecture-reviewer`, not finished, or whose prompt does not name design-fit. Prints the parsed state at once and exits non-zero on `no_valid_verdict` and `not_reviewable`, after writing the record, so the planner sees it the same day. Writes `design_fit.md` in the ticket's artifact folder: the full reply verbatim, model, agent and session id, sha256 of plan.md, the parsed verdict, the reply's hash. Appends one `gate_verdicts` row (gate `design_fit`).
3. `tools/gate_checks/design_fit_check.py`: reads the PR body and the files, prints one state and the model.
4. `.github/workflows/pr-body-lint.yml`: second job "Design fit, report only"; output to the log and step summary.
5. `docs/guides/delivery_process.md`, "Design-fit review": name the two commands; say the detector sees only part of the trigger and the planner's judgement still applies, and that the route test cannot see a seam inside `src/`, so the planner judges that; add the fixed dispatch prompt below; add "do not override the model to a smaller one".
6. Tests under `tests/tools/` (see test_plan.md).

## States

| state | when | would block later |
|---|---|---|
| `no_signal` | no signal; printed as "no signal found; seams between domains are not checked" | no |
| `possible_trigger` | new module only and no record; with a record, the record's state applies | no |
| `pass_fit` | `FIT`; each `Accepted coupling` id is a comment on #1093 | no |
| `pass_owner` | `OWNER_DECISION` and an `Owner decision: #1093 <id>` line that resolves | no |
| `waiting_for_owner` | `OWNER_DECISION` without it | yes |
| `coupled` | `COUPLED`; passes as `overridden` if the gate ledger has that outcome | yes |
| `not_reviewable` | `NOT REVIEWABLE` | yes |
| `no_valid_verdict` | any other word, no line, no reply. Never read as FIT | yes |
| `missing` | new field row or new mechanism, and no `design_fit.md` | yes |
| `record_mismatch` | no committed row, or the reply hash differs | yes |

A rerun does not hide an earlier verdict: the check reads the ticket's `design_fit` rows from `gate_verdicts` and prints them as a note ("earlier verdicts for this ticket: COUPLED, FIT"). A plan changed after the review is also a note, not a state: taking findings into the plan is normal. Comment ids are read with `gh api`; if that fails the line says "not checked", never "pass".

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
- If the detector or check crashes, the script prints "check did not run: <error>" and exits 0. It never prints `no_signal`. A failed setup step is covered the same way: the steps are `continue-on-error`, and a last step prints that line when no state was written.

## Before the owner is asked about blocking

1. A second FIT control: a later real plan, expected verdict written before its first run (also the first blind case).
2. Repeat runs: C2 and C3, three each on the same text, on Opus and again on Sonnet, expectations first, every run reported.
3. The rule set judged on PRs it was not fitted to.
4. The report's counts: how often the module rule fires on changes the lead judges trivial, what it missed, and how many triggered PRs carry a card verdict.

## Known difference from what the owner approved

#1093 7800994277 names "files across more than one domain" as a signal, and this version has none. The lead agreed for report-only only, on 2026-12-25. It is open again before blocking starts, and the implementing PR's body names it. The guide's written rule is unchanged: a seam between domains still triggers the review, judged by the planner.

Later, not now: a new field read by code in another `src/` folder may work as a seam signal; try it on #1232 and #1310.

## When the result is read

After 30 triggered PRs (`possible_trigger` counted apart, not towards the 30), the lead reads the counts. If no planner has recorded a review by then, or nobody uses the output, the job is removed.

## Switching to blocking

If the owner decides it, one small PR makes the job exit non-zero on the "yes" states, only for PRs created at or after a UTC time written in the workflow, with no branch protection change.

## Notes for the code

- Diff against the merge base, or a PR that merged main in shows main's modules as its own.
- Reading a #1093 comment may need `issues: read` in the workflow (not tested). Check that the comment belongs to issue 1093: the API returns a comment of any issue.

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
