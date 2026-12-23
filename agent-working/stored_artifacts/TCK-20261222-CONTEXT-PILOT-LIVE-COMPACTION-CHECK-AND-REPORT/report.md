---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
artifact_type: investigation
phase: done
date: 2026-12-23
tags: [process-improvement]
---

# Compaction pilot report

## Summary for the owner

- The pilot ended at its 10th compaction (2026-12-23 06:43:59Z), about 21 hours after it started: testing-planner 8, testing-implementer 2.
- Cost per reset: the 9 window-triggered compactions average 0.16M to 0.41M ITE, depending on how much reading after the compaction is counted, against 0.55M for a `/clear`. One of the 9, on the widest count, cost more than a `/clear` (0.58M).
- About 0.32M of the 0.55M is the seat running on from 250k until someone types `/clear`. Against a `/clear` typed right at 250k (about 0.23M, start-up only), the pilot shows no proven saving.
- The 283k window fires at about 250k of context, as intended.
- Both testing-implementer compactions happened in the middle of a ticket, and the work carried on.
- testing-planner did not reread the rules page after its first 3 compactions.
- No lost open item was found in any compaction, but testing-planner's summaries left out more of its note's ids each time (15 of 47, then 23 of 48). Rereading the note is what keeps them.
- The owner has decided since: see "Owner decision" below.

## Owner decision (2026-12-23, #1093 7982978801)

- The 283k window stays on for testing-planner and testing-implementer only, with the same limits. They reread the handover note and the rules page after each compaction; at 275k without a compaction the normal reset rule returns.
- The fix to the note check before a compaction is approved as its own ticket, TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION.
- Correction to the comment's wording: the check does not look only at the note's time and rules version. `precompact_state` also checks for a NOW item, and compares the note's time with the seat's last commit and dispatch. The real defect is that it runs early (limit 5).

## Compactions

| # | time (UTC) | seat | kind | preTokens | call | after (rule) | after (upper) |
|---|---|---|---|---|---|---|---|
| 1 | 12-22 11:52 | testing-planner | window | 250,705 | 42,140 | 151,125 | 316,600 |
| 2 | 12-22 13:27 | testing-implementer | window | 259,460 | 49,191 | 164,466 | 534,545 |
| 3 | 12-22 14:31 | testing-planner | window | 251,337 | 39,054 | 157,906 | 351,932 |
| 4 | 12-22 15:36 | testing-implementer | window | 252,173 | 46,349 | 146,116 | 349,895 |
| 5 | 12-22 16:26 | testing-planner | window | 250,273 | 42,101 | 147,610 | 345,407 |
| 6 | 12-22 17:21 | testing-planner | window | 250,263 | 41,940 | 257,164 | 330,580 |
| 7 | 12-22 19:37 | testing-planner | idle | 214,073 | 39,459 | 233,003 | 440,499 |
| 8 | 12-23 02:18 | testing-planner | window | 250,236 | 44,515 | 150,142 | 354,432 |
| 9 | 12-23 04:27 | testing-planner | window | 249,989 | 42,236 | 144,571 | 420,487 |
| 10 | 12-23 06:43 | testing-planner | window | 252,528 | 46,135 | 154,339 | 256,839 |

ITE columns: `call` is the compaction request (estimated, the transcript has no usage row for it); `after (rule)` runs to the last read of the note or rules page within 10 requests; `after (upper)` is all of the first 10 requests. The ITE before the compaction is 0 in every case (see limit 1). All caches were warm. Full numbers: `pilot_numbers.json`.

## 1. Mid-ticket or boundary (testing-implementer)

Read by hand from the transcript (the script found no run record). Both were mid-ticket, on TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL:
- 13:27:52Z: under 2 minutes after testing-planner's message naming the ticket (13:26:08Z); the seat went on with it (commands naming it at 13:32Z and 13:36Z).
- 15:36:45Z: during that ticket's closing commands (15:35:46Z to 15:36:55Z).

## 2. Cost against `/clear`

| 9 window-triggered compactions | mean ITE | median ITE |
|---|---|---|
| after (rule), without the call | 163,715 | 151,125 |
| after (upper), without the call | 362,302 | 349,895 |
| after (rule), with the call | 207,456 | 194,657 |
| after (upper), with the call | 406,042 | 390,986 |
| `/clear` baseline (study #634 7801916927) | 550,000 | |

The idle compaction replaces no `/clear` and is left out. So is testing-implementer-2's one (idle, 13:07Z, preTokens 238,094), shown beside the pilot and not as a control.

## 3. PreCompact rows

| seat | state | rows | reason |
|---|---|---|---|
| testing-planner | current | 8 | |
| testing-implementer | stale | 1 | the `Reconciled against:` line names no rules_in_force sha or date |

Blocked: 0 (by design). testing-implementer has one row for two compactions; why none was written for 13:27Z was not checked.

## 4. Lost open items

testing-planner's comparison (sent 2026-12-22 17:21:24Z): no open item lost in any compaction up to then. The SimQ nightly demo check was no longer named after its 3rd and 4th, and two parking ride-along commits after its 3rd. Limit: compared with that day's note, not the note as it was at each compaction. 
testing-planner's comparison of the later ones (sent 2026-12-23), each summary against its note as read just after that compaction (comment ids, PR numbers, ticket ids and commits in NOW and NEXT, plus the open-task list):

| compaction | lost | note ids missing from the summary |
|---|---|---|
| #7, 12-22 19:37Z | none found | 15 of 47 |
| #8, 12-23 02:18Z | none found | 19 of 46 |
| #9, 12-23 04:27Z | none found | 22 of 46 |
| #10, 12-23 06:43Z | none found | 23 of 48 |

The missing ids were all still in the note and belong mostly to smaller open items, which the summaries cover with "the rest is in the note's NEXT section". The other way round, one item (a red job on PR #1201) was in the last three summaries and not in the note. Limits: an item missing from both would not show; ids were compared by script and the task lists read, not every sentence.

## Reread after compaction

The SessionStart hook injected the note text after each of the 10 compactions. Rereads by tool call:
- testing-implementer: note and rules page read first, 2 of 2.
- testing-planner before the 17:30Z message asking about it: no whole-note or rules-page read seen in tool calls after its first 3 compactions (0 of 3). "Not opened" is not "not seen": the hook had injected the note.
- testing-planner's 4th: both files read 4 s before the boundary and kept in context (`preservedMessages`). One case, not counted as a miss.
- testing-planner's 5th to 8th: note and rules page read in the first calls after the boundary, 4 of 4. These may be prompted by the 17:30Z message. testing-planner itself counts four slips on 12-22 (it includes the 4th) and has withdrawn its own 02:19Z report of a fifth.

## Window size

The 9 window-triggered compactions have preTokens from 249,989 to 259,460 (mean near 252k), so a 283k window compacts at about 250k. Context after the compaction, first request: about 88k to 99k (63k for the idle one).

## Limits

1. "Before" is 0 because no single request reached 250k before its compaction: the window fires first. The `/clear` figure includes about 0.32M of running on from 250k to the `/clear`, which compaction avoids by firing there. Most of the saving comes from this.
2. A compaction leaves about 90k in context. The extra cache-read cost this adds to later requests, compared with a fresh session, is not measured.
3. The `/clear` figure is the study's (0.32M crossing to `/clear`, re-derived by the script as median 321,799 ITE over 27 sessions with a cut-off hour chosen here, since the study records none; 0.23M start-up, taken as is). Its start-up is the first turn, close to but not the same as "after" here.
4. The compaction call is estimated (output = summary characters / 4 x 5; input = preTokens x 0.1, warm). ITE weights are assumed price ratios.
5. The `precompact` row is written when the summary is precomputed (about 220-223k), 5 to 34 minutes before the boundary, so the note is checked at the earlier time. Later messages are kept in context; whether the summary text covers them was not checked.
6. Two seats, one day, one kind of work. testing-planner gave 8 of the 10.
