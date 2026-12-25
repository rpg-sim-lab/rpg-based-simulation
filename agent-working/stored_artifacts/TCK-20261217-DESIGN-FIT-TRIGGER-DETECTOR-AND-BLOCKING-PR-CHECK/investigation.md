---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Investigation: trigger detector and design-fit check

Measured 2026-12-25 on origin/main 6028f798d. Scripts and raw output: `replay_triggers.py.txt`, `past_reviewer_runs.txt`, `control_results.md`.

## 1. The reviewer has returned FIT

The ticket (scope 6) says a reviewer "that has never returned FIT" may always answer COUPLED. That is out of date. FIT replies found: power bands (2026-12-19), finished objective (12-23), level-up skill grant (12-25), review record (12-25, two models), and the looter plan (recorded in commit 47db71147; its transcript is not on this host). These are replications, not controls: only the review-record case had its expectation written first.

## 2. What past design-fit runs returned

Source: local reviewer transcripts on u24. 22 runs had a prompt naming the design-fit mode. The control runs of 12-25 did not and are not counted.

| outcome | runs |
|---|---|
| a verdict from the card (`FIT` 3, `COUPLED` 1, `OWNER_DECISION` 1) | 5 |
| `NOT REVIEWABLE` | 1 |
| another word (`CHANGES` 2, `NEEDS_CHANGES`, `FIT_WITH_CHANGES`, `APPROVED_WITH_NOTES` 2) | 6 |
| no reply text or no `Verdict:` line found | 10 |

- The `CHANGES` and `FITS WITH CHANGES` results in the host-queue-v6, power-seam and scored-brain plans come from runs whose prompt named design-fit. They were design-fit runs.
- Most replies with a verdict are far over the card's 150 words (450 to 2,200). Cause not checked; the dispatch prompts were not compared.
- Consequence: under "only the card's exact verdicts count", most past runs would read as `no valid verdict`. A blocking check would turn most triggered PRs red until planners get card-shaped replies.

## 3. Triggers, replayed on 101 `src/` PRs merged since 2026-12-01

| signal | PRs firing |
|---|---|
| new `FIELD_RULES` row | 10 |
| new mechanisms.yaml entry | 4 |
| route test on all changed files | 35 (14 by this alone, all from tests, perf, codebase or tool files) |
| route test on `src/` files only | 2 (adds to the others) |
| new module under `src/` (not `__init__.py`) | 39 |
| new dataclass anywhere in `src/` | 24 (adds 1 PR to field row, mechanism and module together) |

| rule set | PRs firing |
|---|---|
| ticket's three, word for word | 39 |
| field row, mechanism, new module | 40 |
| the same plus route on `src/` only | 42 |

The eight cases from the lead's look-back. The verdicts come from the lead's message; neither the lead, the planner nor I have read the replies.

| PR | should fire | lead's verdict | ticket's three | field row, mechanism, module |
|---|---|---|---|---|
| #1359 | yes | FIT | **no** | yes (module; also a new dataclass) |
| #1347 | yes | FIT | yes, only via a tests file | yes (module) |
| #1232 | yes | OWNER_DECISION | yes, only via a tests file | yes (module) |
| #1310 | yes | COUPLED | **no** | yes (module; also a new dataclass) |
| #1304 | no | none | no | no |
| #1274 | no | none | no | no |
| #1311 | no | none | no | no |
| #1303 | by the letter, harmless | none | no | no |

The module rule was chosen after seeing these eight. 8 of 8 is a fit to them, not evidence that it generalises.

### Five more PRs: not a blind test

The planner asked for the rules as at 776ce3159 on #1192, #1329, #1334, #1172 and #1284, expectations committed first. **It cannot be blind:** the 101-PR replay had already printed per-signal results for all five, and I had read them. The rules were not changed afterwards.

The lead's status, marked provisional: #1329 and #1334 reviewed (not cited in the PR body); #1192 asked, none found; #1172 designer ruling only; #1284 none found.

| PR | expected | field row | mechanism | new module | `src/` route | fires |
|---|---|---|---|---|---|---|
| #1192 | fire | no | no | yes | no | yes |
| #1329 | fire | yes | yes | yes | no | yes |
| #1334 | fire | no | no | yes | no | yes |
| #1172 | unknown | no | no | yes | no | yes |
| #1284 | unknown | yes | yes | yes | no | yes |

The module signal alone catches #1192, #1334 and #1172. A blind test is the PRs merged from now on.

#1303 (replay manifest fields nothing reads): no mechanical rule fires on it. It counts "by the letter" only under the guide's words "adds a durable record or field". Narrowing those words to "a field something reads" would also excuse fields written for a later reader, where key and lifecycle are first set. No change proposed.

#1310 as a later real-world control: its plan has a record with row keys but no seam list, so by the card it would likely be `NOT REVIEWABLE`. Not usable as it is.

### After the design check: route signal dropped

Of 970 files under `src/`, 960 route to rpg alone and 10 (`src/perf`) to rpg and perf (recounted with `route.py`). The route signal and `seam_crossing()` are dropped.

With a new module alone now only a possible trigger, the 101 PRs split into 10 with a new field row or mechanism, 30 with a new module only, and 61 with neither. **All four PRs that should fire (#1359, #1347, #1232, #1310) are module-only**, so the report says `possible_trigger` for them, not `missing`.

## 4. The ticket's open questions

1. **Durable dataclass.** Mechanically: it has a `FIELD_RULES` row. A separate "new dataclass" rule fires on 24 PRs, mostly on in-memory types, and adds one PR to the set. It is left out. Records written to files have no `FIELD_RULES` row (#1310); only the module rule reaches them.
2. **Where the job lives.** A second job in `.github/workflows/pr-body-lint.yml`, which agent-working owns and which already reruns on body edits. It needs the base commit, so it checks out with history and reads the diff with git, the same way a seat does locally. Only the ticket list comes from event data (the body).
3. **Finding the ticket.** The `Closes:` lines of the PR body. With several tickets, one valid record in any of their artifact folders counts, and the report names it.
4. **What the run check can verify.** The hook rows that would show a reviewer run go to the host store and are not on the branch at PR time, so CI cannot see them. What the host does have is the reviewer's transcript and its metadata (`agentType`, `model`, `finished`). A recorder script on that host can copy the reply verbatim into `design_fit.md` and write one committed `gate_verdicts` row with the run id and the reply's hash. CI can then check that file and row agree. **It cannot prove** the transcript existed: a person who writes both by hand passes. Nor can it prove the reviewer read the recorded plan version, or that a cited #1093 comment holds the owner's own words.
5. **Rollout start.** Not chosen. See the plan.

## 5. Two limits of the whole approach

- The guide asks for the review on plan.md before code. A check on a PR diff can only see that a record exists at PR time, not that the review came first.
- A seam inside `src/` is not detected, by route or otherwise; the planner judges it. "Adds a field that code owned by another domain reads" is not detected. All of `src/` routes to one domain, so only a `tools/` or test reader would count, and finding readers is not cheap or reliable.
