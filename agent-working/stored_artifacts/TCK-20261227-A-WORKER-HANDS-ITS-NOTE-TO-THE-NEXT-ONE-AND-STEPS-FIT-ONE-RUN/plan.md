---
status: historical
layer: ai
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN
date: 2026-12-27
---

# Plan

1. `headless_cli.py`, `report`: three optional, repeatable arguments `--decided`, `--tried`, `--left`, written to `report.json` as lists under the same names. `report.json` of older runs has none of them: treat as empty.
2. `headless_worker.py`, `_previous_run` becomes "Previous runs":
   - the latest ended run: today's keys, then the report's `evidence`, `decided`, `tried`, `left`, one bullet per entry, empty fields left out; read from the run folder's `report.json`. No report file: say so in one line.
   - each earlier ended run of the ticket, newest first: id, phase, status, and only `decided` and `tried`.
   - the order in `later` stays: this part comes first, so it is cut last. Ticket, plan and step stay uncut.
   - Reuse the reader in `headless_runs.py` for `report.json` (make it public if needed); do not write a second one. No new field in `RunRecord`.
3. `WORKER_RULES`: the last-action bullet names the three arguments in one or two sentences: what you decided and why, what you tried that failed, what is left; one short sentence each, for the next worker, who sees nothing else of your run. Keep the block short: every worker reads it.
4. `headless_cli.py`, `_describe`: an ended run with a peak above 0 also shows `peak 129k context, 1.00 USD`. At or over the limit add: `step too big for one run: cut the next one smaller`. The limit is a constant in `headless_cli.py`, `STEP_CONTEXT_TOKENS = 200_000`. Nothing under `registries/headless/` changes.
5. `docs/guides/cross_session_messages.md`, "Headless workers": the report arguments and what the next pack holds, one bullet; and one short part "How big is a step": one step = one commit group that one run finishes with its checks; cut at the plan's step borders; on u24, 22 runs from 12-26 to 12-27 peaked at 33k to 202k, and a build over about 15 changed files, tests included, reached about 200k; a run on ubuntu that peaked at 279k needed another run; tests or docs can be their own step.
6. Tests, see test_plan.md. Then fill in Implementation Notes, Test Summary and Files Changed.
