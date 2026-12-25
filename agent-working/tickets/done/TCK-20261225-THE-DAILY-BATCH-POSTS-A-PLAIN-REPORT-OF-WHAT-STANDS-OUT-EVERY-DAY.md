---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY

## Title
The daily batch posts a plain report of what stands out, every day, without anyone asking

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 7; src none; layers 1

## Request Summary
Source: owner decision #1093 8056159586, 2026-12-25; proposal by lead-planner, design by testing-planner. Status: ready, build on #1344.

The owner wants the noticeable results of the daily full-world run explained in plain words, compared with the merges since the last run, saved in one place every day, and never asked for or started by the owner. Place: issue #1355, one comment a day. Format: the first report there (comment 8056156713). Nothing in it blocks a merge.

## Scope
1. **Pick.** A script reads this batch, the last good batch, the earlier batches still stored, the cause records and the list of merges between the two. It picks at most five items: a thing that is new, a count outside its normal swing, or a result that a merged PR said to watch. A gain counts too. Equal findings in several worlds are one item. With fewer than five earlier batches the swing is not known: say so, and give confidence low.
2. **Write.** Every item is written from the data, by templates: what changed with both numbers, the worlds and runs it shows in, one example body with its ticks when the cause records have one, the merges that touch that area as "may be related" and never as the cause, and the confidence with its reason. Counting changes (a PR that changes what is counted, not what happens) are named as such. When nothing stands out: "Nothing needs you today", and the hard checks.
3. **Post.** A job of its own in the workflow posts the comment on #1355. It runs for scheduled batches on main and for early batches, never for other runs. A failed run, a skipped run and a run with missing worlds get a comment that says so. A day on which no run started is named in the next report. A second attempt of the same run changes its comment and adds no new one.
4. **Remember.** The comment ends with a folded block with its key numbers and item ids, as the files expire after 14 to 30 days. The next reports read it from there.
5. **Answers.** Before it writes, the script reads the replies on #1355. `fine` hides that item until it is clearly worse (the script holds the rule and states it in the report), `watch` keeps it listed, `investigate` lists it as "asked to investigate" until a ticket id is given; a seat files that ticket through rpg-planner.
6. **Explain.** A command for a seat takes the explanation of an item (why, related merges, confidence) and puts it into the same comment. It refuses a text with a number that is not in the data of that batch. Without a seat the comment says "not explained yet" at that item; the report is complete without it.
7. The runbook says how the items are picked, how to answer, and what to do when no comment appears.

## Out of Scope
- A background worker, a paid key or a model call in the workflow: each is an owner ask of its own.
- Any change in `src/`, `data/` or `config/`, new measurements in the runs, and new alarms.
- The existing technical report and its alarm rules.

## Acceptance Criteria
1. On the saved batches 51674504298 and 51546643261 the script picks the rise of starvation (4 to 13) and the lost town of hero_guild_routing, and lists the fall of hazard deaths (172 to 121) as a gain. Numbers that differ from the first report are explained in the ticket.
2. Two equal batches give "Nothing needs you today". Six things that stand out give five items and the line "1 more in the technical report".
3. Tests for a failed run, a skipped run, a batch with a missing world, a day without a run, and a second attempt of the same run.
4. **Only the posting job may write to issues.** It checks out no PR code and gets the text as a file. Text from PRs and comments is data: it is never run or put into a shell line, mentions and links in it are made harmless, and its length is cut. A test holds a title with a mention, HTML, a code fence and a shell command.
5. **Replies count only when** the login is the owner's, the text is exactly item and word (for example `2 fine`), and the comment has no seat marker. Seats post from the same account, so every comment a seat or script writes there has the marker, and the runbook forbids seats to answer items. A reply by another login has no effect. The most a wrong reply can do is hide or list an item; the next report names every hidden item with the reply that hid it.
6. The command of point 6 refuses an invented number and accepts a right one.
7. Without `issues: write`, or when GitHub refuses, the batch itself keeps its result, and the text is in the run summary and in the artifact.
8. The first scheduled run after the merge posts by itself. testing-planner reads that comment against the data.

## Related Tickets
- TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
- TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
None

## Related Code Areas
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/`

## Assumptions / Open Questions
- "Normal swing" and "clearly worse" are numbers of this script. They are chosen from the stored batches, stand in one place and are named in the runbook.
- If the whole workflow stops starting, no report can say so. The next one that runs names the gap.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The batch result is a technical table that nobody reads unless asked (.github/workflows/nightly-batch.yml:146).

## Approach
Choose by rule, write by template, post by the workflow itself; explanations by a seat are an addition, not a condition.

## Revert Path
Revert the commit; the technical report stays as it is.

## Implementation Notes
- Modules (standard library only): `daily_report_pick.py` (what stands out), `daily_report_text.py` (templates), `daily_report_gather.py`
  (report job), `daily_report_post.py` (posting job, owner answers, seat explanations); `daily_report_counting_changes.json`.
- Workflow: the report job gains `issues: read` and writes `daily-report.md`; the new job `post-report` is the only one with `issues: write`.
- Limits to know:
  - 25% and 8 are a first guess. On the two saved batches it also leaves out: combat deaths 456 to 468, defeat 43 to 43, townspeople left 190 to
    230 (named in "Moved, but not enough to count"); starvation 4 to 13 passes by one. The lost-town rule fires for `hero_guild_routing` only.
  - Food records are written when a body begins to starve (the starving line), 247 to 4,392 ticks before death in this batch. Nearby food is
    the food within 20 tiles; "possible in principle" assumes every place known. Neither says anything about the moment of death.
  - "May be related" matches words in merge titles; it can miss the cause and can name a merge that has nothing to do with it.
  - The reference is the newest earlier batch that was compared, raised no alarm and has runs in common (the technical report's own reference
    needs the same worlds). Without one the report says nothing was compared and lists the empty towns. It does not fall back on the numbers kept
    in earlier reports (left out: they hold four causes only, and it matters only after every batch artifact has expired).
  - Added before the push (testing-planner): every death cause of the batch or its reference is stored and named, and the "(N tickets)" suffix is
    stripped from merge titles.
- Differences from the first hand-written report (comment 8056156713): starvation "shows in 8 runs" there, "rose in 7 of 22 runs" here (runs that
  rose, over shared runs); its six bodies with no way known and food possible in principle are the 6 here, among 9 that knew none, the other 3 had
  neither; per-day death times, the species list and the `highland_traverse` follow-up are not produced (a seat can add them as an explanation).

## Test Summary
At 606fb4927 (the final code): q577, 183 passed. Earlier, at 4155f4a17: q571, 180 passed (the report's tests, the two nightly-batch test files, four workflow tests in tests/static, the doc-reader pin test).
q573: the gather step against real GitHub for run 51674504298 (GET calls only; compared with 51447512708 over 6 shared runs), and build() on the
saved pair 51674504298 / 51546643261. Not run anywhere: the two workflow steps on GitHub and the posting calls.
AC1 to AC7: met by the tests and the two trials. **AC8 is open**: the first scheduled run after the merge posts by itself; testing-planner reads
that comment against the data.

## Files Changed
- `.github/workflows/nightly-batch.yml` (report job: daily report; new job `post-report`)
- `tools/test_architecture/daily_report_pick.py`, `daily_report_text.py`, `daily_report_gather.py`, `daily_report_post.py`,
  `daily_report_counting_changes.json`
- `tests/unit/tools/test_daily_report.py`, `tests/unit/tools/fixtures/daily_report_saved_batches.json`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The batch now writes a plain report of at most five items and a job of its own posts it on issue #1355, with the owner's answers, comments for
runs without a report, and a command for a seat's explanation. Open: AC8 (testing-planner, first scheduled run after the merge).
