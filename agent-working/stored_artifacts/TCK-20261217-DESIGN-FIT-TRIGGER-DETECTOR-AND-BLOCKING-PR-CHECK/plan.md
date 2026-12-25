---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Plan: a declared design-fit line, with a hint

Version 4 (planner and lead change of direction, 2026-12-25): the check no longer decides whether a PR triggers the review; the author declares it. Report-only: exit 0 always, no model called. **The control condition for blocking is not met** (`control_results.md`): one of two FIT controls passed (the review record), the looter control failed, and no replacement was found.

## The line

Every PR that changes `src/` carries one of:

- `Design-fit: <path of design_fit.md, or link to the reply>`
- `Design-fit: not triggered, because <reason>`

A PR that changes nothing in `src/` needs no line. The reader also accepts what rpg-planner has written by hand so far: `Design-fit: not triggered (<reason>)` (#1376), and a list line `- Design fit: <verdict>, <where the reply is>` (#1373), printed as "reply quoted, not checked". Two bodies is a small sample; look at more before the code fixes the pattern.

## Files

1. `tools/delivery/templates/pr_body.md` and `tools/delivery/pr_render.py`: a "Design fit" section, dropped when no `src/` file changed. It renders the path when the ticket's artifact folder has a `design_fit.md`, else `Design-fit: not triggered, because <reason>` for the author to fill. The unfilled placeholder counts as an empty reason.
2. `tools/gate_checks/design_fit_check.py`: for a PR that changes `src/`, prints what it finds: line missing; reason empty; path not found; or the line as given. If the line points to a `design_fit.md`, it prints its verdict, its model and the earlier verdicts from the ticket's `gate_verdicts` rows.
3. `tools/gate_checks/design_fit_trigger.py`: the hint, printed next to the line. Three signals on the merge-base diff: a new `FIELD_RULES` row, a new mechanisms.yaml id, a new module under `src/`. Example: "says not triggered, but adds a new field row". With no signal: "no signal found; seams between domains are not checked". **The hint never decides the result.**
4. `tools/gate_checks/design_fit_record.py`: run by the planner right after the review, given the agent id. Refuses a run that is not `architecture-reviewer`, not finished, or whose prompt does not name design-fit. Prints the parsed state at once and exits non-zero on `no_valid_verdict` and `not_reviewable`, after writing the record. Writes `design_fit.md`: the full reply, model, agent and session id, sha256 of plan.md, the parsed verdict. Appends one `gate_verdicts` row (gate `design_fit`).
5. `.github/workflows/pr-body-lint.yml`: a second job, "Design fit, report only", with a full-history checkout; output to the log and step summary. The existing job is not changed, so its pass or fail is not affected.
6. `docs/guides/delivery_process.md`, "Design-fit review": the line and its two forms; the two commands; the fixed dispatch prompt below; "do not override the model to a smaller one". The written trigger rule, seams included, is unchanged and judged by the planner.
7. Tests under `tests/tools/` (see test_plan.md).

## Dispatch prompt

Only 5 of 22 runs gave a card verdict. The guide gets this one prompt, used as written, with the three paths filled in:

> Mode: design-fit. Ticket: <path>. Plan: <path>. Investigation: <path, or "none">. Follow the card's "Design fit" section: its inputs, its limits and its reply shape, and nothing else. Reply with that block only, at most 150 words, and no heading or text around it. The `Verdict:` value is exactly `FIT`, `COUPLED` or `OWNER_DECISION`. If the card says the plan cannot be reviewed, reply `NOT REVIEWABLE: <what is missing>` instead.

That the fixed prompt yields card verdicts is not tested; the report's counts will show it.

## Reviewer model

No model is required. The card names none, so a run uses the calling seat's model unless overridden; the guide says only not to override it to a smaller one, and the report prints the model. On the one constructed flawed plan Opus said `COUPLED` and Sonnet `OWNER_DECISION`, one run each, which is too little to decide on. Decide after the repeat runs.

## Safety of the job

- The PR body is untrusted. It reaches the script only through an environment variable, as in the existing job; it is never interpolated into a shell line.
- A path from the line is opened only if it matches `agent-working/(stored|staging)_artifacts/TCK-[0-9]{8}-[A-Z0-9-]+/design_fit.md` in full. Anything else is reported and not read. A link is printed as "link, not checked" and never fetched.
- If a script crashes, it prints "check did not run: <error>" and exits 0. It never prints `no signal found`. A failed setup step is covered the same way: the steps are `continue-on-error`, and a last step prints that line when no result was written.

## The weakness

A wrong reason can be written, and nothing here catches it. The PR's reviewer and the lead's merge check read the line.

## Difference from what the owner approved

#1093 7800994277 asks for a detector and a blocking check, with a design-fit reply carried by a triggered PR. This plan has a declared line, a hint and no blocking, and no signal for "files across more than one domain". The lead takes this to the owner, with the numbers in investigation.md, if blocking is ever proposed. The implementing PR's body names the difference.

## What is read, and when

After 30 merged PRs that change `src/`, the lead reads: how many carry the line, how many hints contradicted it, and how many reviews gave a card verdict. Counted by hand from the PR bodies and job summaries. If nobody uses the output, the job is removed.

## Only if blocking is proposed

- The full state table (`pass_fit`, `pass_owner`, `waiting_for_owner`, `coupled` with its ledger override, `missing`, and which states fail).
- Checks that a record is genuine: the reply hash against the committed row (`record_mismatch`), and `Accepted coupling` and `Owner decision` comment ids resolving on issue 1093 (this may need `issues: read`, not tested; the API returns a comment of any issue, so check the issue number).
- `--replay` over merged PRs.
- The rollout: only PRs created at or after a UTC time written in the workflow; no branch protection change.
- Before asking the owner: a second FIT control (a later real plan, expected verdict written first); C2 and C3 three runs each on Opus and again on Sonnet, every run reported; the hint judged on PRs it was not fitted to.
- Later: a new field read by code in another `src/` folder may work as a seam signal; try it on #1232 and #1310.

## Left out, or split off

- **Split: plan-to-code seam drift (scope 8, AC7)** into `TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT` (P3, report-only).
- **Dropped:** the route signal, a "new dataclass" rule, stored counts, any change to the reviewer card.

## Acceptance criteria

The ticket's AC 1, 4 and 6 are covered (files 2, 3, 5, 7). AC 2, 3 and 5 moved to "Only if blocking is proposed". AC 7 moved to the split ticket.

## Durable state, lifecycle and clocks

`design_fit.md`: written once per review, replaced by a rerun, lives with the ticket's artifacts. The `gate_verdicts` row is append-only. No simulation state.
