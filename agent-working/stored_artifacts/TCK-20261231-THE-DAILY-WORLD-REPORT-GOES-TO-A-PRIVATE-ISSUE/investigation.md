---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE
artifact_type: investigation
date: 2026-12-31
tags: [testing]
---

# Investigation

- Today: the job `report` of the nightly batch runs `daily_report_gather` (reads #1355, the earlier batches, the cause records) and writes `daily-report.md` to the run summary and an artifact; the job `post-report` posts it with `daily_report_post post`. Both places are public.
- Everything the text is built from is in the run's artifacts: `nightly-batch-summary` (`summary.json`, `report.md`) and `nightly-batch-records-*` (kept 14 days). An early batch by hand has the same names; another run (`batch=false`) has `nightly-batch-other` instead.
- `daily_report_post.reports()` and `answers()` know a report by the login `github-actions[bot]`. Posted from the host, the login is the owner's, the same as for answers. `answers()` must therefore test for a report first.
- `Gh.minutes()` counts from the run's start to now. Built hours later this is wrong; GitHub's `updated_at` of a finished run is its end.
- The report writes pull requests as `#1499`. In another repository this leads to that repository's own number. `rpg-sim-lab/rpg-based-simulation#1499` works everywhere.
- The daily agent report (`tools/agent-monitoring/daily_report_post.py`) already has the rules for a private target: named only in a host file, visibility read before each post, never the source repository.
- Choice: an access key as a secret of the public repository would let the workflow post, but it must be made and renewed by the owner, and it can write to the private repository. The host job needs neither.
