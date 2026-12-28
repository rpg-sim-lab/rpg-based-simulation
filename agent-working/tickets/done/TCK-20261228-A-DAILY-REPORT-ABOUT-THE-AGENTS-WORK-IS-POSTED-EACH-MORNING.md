---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING
phase: done
date: 2026-12-28
tags: [ai, agent-monitoring]
---

# TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING

## Title
A daily report about the agents' work is posted each morning

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 12; src 0; layers 1

## Request Summary
Owner decision #1093 8143370813 (2026-12-28), relayed by lead-planner-u24: one comment a day about the agent process and the tickets, in the approved format (`approved_form.md` in the artifacts folder).

## Scope
1. A script collects a day's numbers (00:00 to 24:00, UTC+7) without tokens and writes them to a file: merged PRs, tickets, cost, worker runs, messages, compactions, closing checks, disk.
2. It renders the approved format: warnings, how tickets moved, the numbers with the average of the 7 days before and a colour. Limits, prices, and seat groups are data. The target repository is a setting on the host, not a file here.
3. One small Claude run without tools writes only the summary, the short meanings and the "what was built" lines. If it fails or its text does not pass the check, the report goes out without that text.
4. It posts the report as a comment on an issue of the private repository, once per day.
5. Templates for a morning timer, like the project sync. The owner installs it.

## Out of Scope
- RPG findings and questions for the owner.
- The numbers of the ubuntu host (off now): the report names each host it covers and which one is missing; the day file has a place per host.
- The seat count and price fixes of the existing token tools (TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE, local on agent-working-planner-u24's branch). The price table added here is meant for it too.

## Acceptance Criteria
1. For a day built in a test the script gives the expected counts; a message at 16:59Z counts for that day and one at 17:00Z for the next (test).
2. The report has the sections of the approved sample; a part that cannot be read says "not available" and the others still appear (test).
3. No transcript text reaches the day file, the report or the prompt: a marker string in every text field of a test transcript appears in none of them (test).
4. The report is refused, before anything is sent, when the target repository is not private or is the public one (test).
5. A second run for a day already posted posts nothing (test).
6. When the Claude run fails, times out, costs too much or returns a number that its input does not hold, the report is posted without its text and says so (test).
7. For 2026-12-27 the numbers agree with the approved sample, or the ticket says why not (checked by the planner on the real data).

## Related Tickets
TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE, TCK-20261115-PROJECT-SYNC-HOST-TIMER, TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING/

## Related Code Areas
tools/agent-monitoring/, tools/sessions/systemd/

## Assumptions / Open Questions
- The unattended morning run needs the owner to install the timer; the ask goes through lead-planner-u24 when the PR is up.
- A closing-check row that only holds report-only findings (`blocking` false) is not a failed check. The three tickets named in the relay of 2026-12-28 were of this kind: their artifacts are on main.

## Durable state, lifecycle and clocks
N/A: no src change. The day files are a cache under the git common folder and can be made again from the transcripts and GitHub.

## Problem
The owner sees single PRs and messages, not how the agent work as a whole goes or where it gets stuck.

## Approach
A script counts, one small Claude run explains, one comment a day in a private repository.

## Revert Path
Stop the timer (`systemctl --user disable --now daily-agent-report.timer`), then revert the commit.

## Implementation Notes
Step 1 (the numbers), step 2a (the planner's corrections and the printed report) and step 2b (written text, posting, timer, README, quota) are done.
- Step 2b corrections: reading `gh` calls are tried twice, the posting call once; a stored day file with a missing part is collected again; layers are grouped by `domains` in the rules; no "the day before" note without its numbers; "N waited over 5 hours".
- Text: `--print` and `--post` both make the Claude run; `--no-text` leaves it out. A field that fails the check drops the whole text.
- The service has an `ExecStartPre` that fetches `origin/main` (a failed fetch does not stop the run), because the script reads that ref and does not fetch.
- Posting: a refusal and comments that cannot be listed give rc 2, a failed posting call rc 1; both are in `last-run.json`. The target and the day's marker are checked before anything is counted or written by Claude.
- Quota: read for the asked day only, "now" is the time of collection. A history of under 7 days is averaged from its first row, over 24 hours at least. A share equal to `quota_expected_share` is green. Without a file or usable row the line says "not available" and no warning is raised.
- Step 2a corrections: both kinds of peer message are counted; only the seat's own compactions; prices per model version; one disk entry per file system; a number per PR in the usual is the sum of the days by the sum of their PRs; a day that has not ended is refused (rc 2). Stored day files of the older form are made again.
- A ticket in progress counts as stuck from the limit on ("10 days or more", as the approved form says); the other limits warn only past them.
- "Serious" (red) is only a ticket closed with a failed last check; the disk stays orange, as in the approved form.
- A closing check without a note counts as older when its ticket was already done `named_closed_days` (rules, 30) before the end of the day.
- The quota line says that the day's use was not fully recorded when the recording began after the start of the day (planner's check).
- "Built by background workers" counts closed tickets that have a run record on this host; the runs of a ticket are all of them up to the end of the day.
- The rules file has one key more than the plan: `ticket_ref` ("origin/main"), so that a test can use its own branch. The script does not fetch: step 2 or the timer has to keep that ref current.
- A seat name is kept only when it has the shape of a seat id (small letters, digits, `-`): a session title is free text. Other sessions are counted as "unnamed".
- A check is one (ticket, gate): `failed_first` counts those whose first verdict of the day blocked; `verdicts` holds the row count.
- Pull requests with a failed check: any failed or timed-out workflow run on the PR's branch before the merge.
- The disk is read only for the asked day; day files made for the usual have no disk and no PR check numbers.

## Test Summary
`tests/tools/test_daily_report_numbers.py` (made-up transcripts, run records, repository, gate rows and GitHub answers), `tests/tools/test_daily_agent_report.py` (made-up day files, Claude runs and GitHub answers, timer templates), `tests/tools/test_daily_report_quota.py` (made-up histories), with `test_project_sync_systemd_templates.py` and `test_agent_working_paths_guard.py`: 98 tests; ruff on the new files. No real `claude`, `gh` or transcript was used.

Checked by the planner on the real data of 2026-12-27 (AC 7), printed twice with the Claude text and never posted. Merged PRs, failed PR checks, waiting times, new, closed and waiting tickets, stuck tickets, worker runs and the reasons they stopped agree with the approved sample; the cost agrees within rounding. Different on purpose:
- Messages per PR are higher: the sample missed messages that arrive while a seat is working.
- Closing checks that failed first are fewer: only blocking findings count, so the three "closed with a failed check" tickets of the sample are no longer named.
- Compactions are slightly fewer: helper agents are left out.
- Tickets built by workers are more: any closed ticket with a worker run counts, not only runs of that day.

## Files Changed
- `tools/agent-monitoring/daily_report_rules.json`
- `tools/agent-monitoring/daily_report_numbers.py`
- `tools/agent-monitoring/daily_agent_report.py`
- `tools/agent-monitoring/daily_report_render.py`
- `tools/agent-monitoring/daily_report_text.py`
- `tools/agent-monitoring/daily_report_post.py`
- `tools/agent-monitoring/daily_report_quota.py`
- `tools/sessions/systemd/daily-agent-report.service`
- `tools/sessions/systemd/daily-agent-report.timer`
- `docs/agent-monitoring/README.md`
- `tests/tools/test_daily_report_numbers.py`
- `tests/tools/test_daily_agent_report.py`
- `tests/tools/test_daily_report_quota.py`

## Completion Summary
The report of one day can be printed and posted, with the warnings, ticket moves, numbers, quota line and short written texts of the approved form. Nothing has been posted yet: the first real post and the timer wait for the owner's yes. Known gaps: numbers of the ubuntu host are missing while it is off; game tickets filed under the layer `ai` are counted under "Agent working"; the quota forecast needs a few days of recording.
