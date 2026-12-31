---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE
artifact_type: plan
date: 2026-12-31
tags: [testing]
---

# Plan

One worker run, one commit group. No game code, no `src/` import.

1. **`daily_report_post.py`**
   - `reports()`: login in `(BOT, OWNER)` and the body starts with `MARKER`. `answers()` uses the same test before it reads an answer. A comment of any other login is never a report.
   - Put the test in one small function that both use.
   - `Gh.minutes(run_id)`: for a run whose `status` is `completed`, the minutes from `run_started_at` to `updated_at`; otherwise as now.
   - New `full_references(body, repo)`: `#123` becomes `<repo>#123`. Leave alone: the JSON block, text in backticks, web addresses, HTML entities such as `&#123;`, and a `#` that follows a word or a slash.
   - Remove the subcommand `post` when nothing calls it any more; keep the function `post`, `explain` and `outage_text`. Remove the subcommand `outage` for the same reason.
2. **`daily_report_gather.py`**
   - Split `main` so that one function builds the text from: the source repository, the summary, the records folder, the technical report, and the list of comments. `main` keeps its command line and reads the comments of #1355 only (used to try things out).
   - The publisher gives #1355's comments followed by the target issue's.
3. **`daily_report_publish.py`** (new): `python -m tools.test_architecture.daily_report_publish [--dry-run --out DIR] [--run-id ID]`
   - Target file: `<git common dir>/session-roles/daily-world-report/target.json`, `{"repo": "<owner>/<name>", "issue": <n>}`. Refuse (exit 2, one line) when it is missing or malformed, when the target is the source repository, when its visibility cannot be read or is not `PRIVATE`. No repository name of the target in code, tests or docs.
   - A lock file beside it (`fcntl.flock`, non-blocking): a second job at the same time ends with exit 0 and one line.
   - Read the comments of both issues; if either cannot be read, refuse and post nothing.
   - Runs to look at: runs of `nightly-batch.yml` on `main`, newer than the newest run mark in the two issues' reports, oldest first. Stop at the first run that is not completed, so the order holds. At most 5 per call.
   - Per run: with a `nightly-batch-summary` artifact, download it and the records into a temporary folder, build the text, post it. Without one: a scheduled run gets `outage_text`: `skipped` when the run's conclusion is `success`, `failed` otherwise; a run started by hand without that artifact gets nothing (it was no daily batch). If the artifact is there and the text cannot be built: kind `unwritten`.
   - After each post, add the new comment to the list used for the next run.
   - Posting: `full_references`, then `post()` (one comment per run, changed on a second attempt).
   - `--dry-run` writes the text to DIR and posts nothing; it needs no target file and then uses #1355's comments only. `--run-id` takes this one run, with or without a report.
   - Downloads and calls go through one small client object, so tests use a fake.
4. **`.github/workflows/nightly-batch.yml`**: remove the step "Write the daily report", its artifact upload, the download of the records that only it uses, the output `collected`, and the whole job `post-report`. Remove permissions that only these used. Keep `cat report.md >> summary` and the `nightly-batch-summary` artifact.
5. **Templates** `tools/sessions/systemd/daily-world-report.{service,timer}`: copy the daily agent report's pattern. Every hour at minute 40, `Persistent=true`, a `git fetch` that may fail before it, `CPUWeight=1`, `MemoryMax=1G`, `TimeoutStartSec=20min`.
6. **Runbook**, section "The daily report": where the report is posted and by what, the target file, the install lines, how to run it by hand and dry, that the technical report and the artifacts stay public, and the `explain` command with the target issue. No name of the target repository.

Guards: do not change what the report says; do not touch the batch's own rules or alarms.

## Added in the build (the safe side: nothing posted, one line says why)

- The job refuses a `gh` login whose comments would not be known as reports (it would post the same report every hour).
- It refuses when no report on either issue names a run, when the batch's commit is not in the checkout, and when the summary or an existing
  records artifact cannot be downloaded (it tries again next hour). An expired summary gets the `unwritten` text, so it holds nothing back.
- `--run-id` takes only a finished run of `main`.
- A report posted with the owner's login is not read as a seat's `ticket <item> <TCK-id>` record.
