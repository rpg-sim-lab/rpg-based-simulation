---
status: active
layer: ai
authority: P2
audience: developer
date: 2026-12-12
tags: [delivery, process-improvement]
---

# Proposal: per-stage delivery routes (evidence, approvals, idle)

Part of the delivery-route epic (owner #1093 7647520657). Written by agent-working-planner-u24, 2026-12-12.
Routes R0-R3 are defined in `docs/guides/delivery_process.md`, "Delivery routes".

## What was measured

**Before the 12-10 approval rules** (PRs #1083-#1088, medians of 6, heuristic buckets): wall 57.0 h; idle 23.3 h;
owner wait 12.6 h; measurement 5.6 h; local work 4.2 h; lead records 0.5 h; CI 0.3 h.

**After them** (PRs #1094-#1103, 9 PRs):

- Final CI to merge (exact): median 0.7 h; 8 of 9 within 2.3 h; #1102 waited 20.5 h overnight.
- No owner ask matched in any of the 9. The measurement and lead-record buckets can no longer be measured: they were
  read from per-step records that seats stopped posting.
- Long idle gaps remain on some PRs (#1096 14.2 h, #1098 11.3 h, #1102 20.5 h, #1103 23.3 h). The data does not say why.
- Computed route: R1 1 PR, R2 2, R3 6. R3 came from parity `path::symbol` pairs, config/data/fixture paths and src
  size. So lighter-route savings mostly do not reach RPG PRs.

**Tokens** (7 days to 2026-12-12): 4.18B cache-read; coordination seats 57.5%; turns after a peer message 87%.

## Conclusion

Approvals and idle are no longer where a route can save much: the 12-10 rules removed most approval waits, and no
route rule shortens a night. The cost a route can still change is **messages between seats**, which is what the token
numbers point at. Evidence is already partly sized by route (staging artifacts, test scope).

## Proposal

| Stage | R0 | R1 | R2 | R3 |
|---|---|---|---|---|
| Staging artifacts (in force) | none | none | plan, test plan | all three |
| Test scope (selector; part B prints it) | r0 | r1 | r2 | r3 |
| Plan review before code (new) | none | none | planner | planner, plus architecture review |
| Messages planner to implementer (new) | dispatch, ready | dispatch, ready | + plan, plan verdict | + findings as needed |
| Lead messages (new) | ready | ready | ready | ready, host slot |
| Owner | merge | merge | merge, design | merge, design |

The message rows are a budget, not a gate. A blocker or a finding is always sent. A host slot is asked for whenever a
run needs one, on any route.

**Build:** a short paragraph in `delivery_process.md` for the two new rows. No new tool or check. **Not proposed:** an
idle mechanism, automatic merge, or new approval records.

## How to judge it

- Tokens per merged PR line, by route, from `tools/agent-monitoring/token_report.py` (a route column is a small later
  change).
- Route accuracy: the ticket's declared `## Route` against the PR body's `Route:` line. A miss is a declared route
  lighter than the computed one. **No data yet:** none of the tickets closed since router v2 declares a route. The
  close check expects the fields on tickets dated 2026-12-14 or later, but the ticket template does not list them.

## Owner design questions

**Decided 2026-12-12: yes to both** (#1093 7647643520). Implemented by
`TCK-20261212-TICKETS-DECLARE-ROUTE-AND-ESTIMATE-AND-LIGHT-ROUTES-TAKE-THE-SHORT-PATH`.

1. **Add `## Route` and `## Estimate` to the ticket format in `CLAUDE.md`?** Recommended: yes. Without it the later
   blocking-or-report question has no accuracy data. Text, under `## Priority` in "Required sections":
   `## Route (R0 | R1 | R2 | R3)` and `## Estimate (files <n>; src <band>; layers <n>)`, plus: "Both are required on
   tickets dated 2026-12-14 or later (epic exempt); the close check reports and never blocks."
2. **May R0 and R1 work skip the separate plan review and step reports** (one dispatch, one ready message, then the PR
   review)? Recommended: yes. The PR review and the owner's merge stay.
