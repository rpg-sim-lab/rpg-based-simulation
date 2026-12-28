---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING
artifact_type: investigation
date: 2026-12-28
---

# Approved form of the report

The approved sample with its figures taken out: this repository is public, the report is not. The planner holds the original.

```markdown
## Agent work, <27 December 2026>
<!-- daily-agent-report <2026-12-27> -->

**<One sentence: how the day went.>** <One or two sentences: the main figures and the weak points.>

### Errors and warnings

| | What went wrong | Why it matters | Who acts |
|---|---|---|---|
| 🟠 | **<n> of <m> worker runs stopped early:** <a> waited for a test, <b> had a refused command, <c> had a question | Each stop needs the planner and a new run | <seat> |
| 🟠 | **One ticket needed <n> worker runs** ("<ticket title>") | It was cut into steps that were too big | <planner of the runs>: smaller steps |
| 🟠 | **<seat> filled its memory <n> times** in one day | It reads its notes again each time, which costs money | lead |
| 🟠 | **<n> tickets are marked "in progress" but nobody touched them for 10 days or more**, the oldest since <date> | They look active and are not | Their planners: go on, or put them back |
| 🟠 | **<n> failed closing checks have no note on what was done** | We can't tell if they were fixed or skipped | agent-working-planner |
| 🟠 | **The system disk is <n>% full**, <n> GB free | A full disk stops every seat on this computer | lead |

🔴 Serious problems: none.

Questions for you are asked in the session, not here.

### How tickets moved

| Step | <27 Dec> | |
|---|---:|---|
| New tickets | <n> | <n> of them were closed the same day |
| Built by background workers | <n> | the rest by seats |
| Failed a PR check at least once | <n> of <m> PRs | <colour> the day before: <n> of <m> |
| Failed the closing check first | <n> of <m> checks | <note> |
| Closed | <n> | <n> normal, <n> small fixes |
| Time from new to closed | 0 to 1 day for <n> of <m> | <note on old ones> |
| Still waiting to start | <n> | <n> fewer or more than the day before |
| In progress | <n> | <n> of them stuck, see above |

### Numbers

🟢 good · ⚪ normal · 🟠 worth a look. Usual = average of the 7 days before.

| | <27 Dec> | Usual | | In short |
|---|---:|---:|---|---|
| Merged PRs | | | | <short meaning> |
| Tickets closed | | | | |
| Cost, USD ¹ | | | | |
| Cost per merged PR ¹ | | | | |
| – planners, designer, lead | | | | <share of all cost, usual share> |
| – helper agents | | | | |
| – building: seats and workers | | | | <workers alone> |
| Messages per merged PR | | | | |
| PRs that failed a check | | | | |
| Worker runs that stopped early | | | | <reasons> |
| Full memories, all seats | | | | <highest seat> |
| Checks done to merge, middle PR | | | | <how many waited over the limit> |

### Extra: what the agents built

| Domain | Tickets | In short |
|---|---:|---|
| <layer> | <n> | <one line> |

¹ Estimate from list prices. PRs from both computers, cost only of <host>: good for comparing days, not a real price.
```
