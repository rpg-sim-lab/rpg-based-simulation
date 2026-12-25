---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-ROUTE-V2-PART-B-REROUTE-REPORTS-ROSTER-AND-SELECTOR-CALL
phase: done
date: 2026-12-10
tags: [delivery, process-improvement]
---

# TCK-20261210-ROUTE-V2-PART-B-REROUTE-REPORTS-ROSTER-AND-SELECTOR-CALL

## Title
Router v2 part B: re-route advisory, per-route reports, roster globs and the selector call

## Status
DONE

## Disposition
WONT-DO

## Disposition Rationale
By its own estimate it saves about 1% of the time per PR for about 590 lines of code. Part A is done and stays. This reverses the owner's earlier go (#1093 7647520657), which was pointed out to him.

The owner approved the close in the to-do review (#1093 8067514804, 2026-12-25):
```
the list reverses his earlier go for part B of the delivery-route tool (7647520657), which closes.
```

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 0

## Request Summary
**No longer deferred:** owner #1093 7647520657 (2026-12-12) finishes the delivery-route epic now. The deferral text below is the history.

This is split out of TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY, from its plan at da9ecd6a1 on 2026-12-10. That ticket keeps part A: the fields, route_consistent (advisory), staging by route, and the owner's trigger set. Filed by agent-working-planner-u24 on 2026-12-10.

**Why it is deferred.** The plan estimates v2 saves about 0.3–0.6 h per median PR. That is about 1% of the 57 h median wall time, and it comes from local work only. The waiting buckets are idle 23 h, owner wait 12.6 h and measurement 5.6 h (timing v2, /mnt/data2/tmp-u24/process_timing/out_v2.txt). This part is about 590 lines (plan estimate) for a share of that saving. It waits until part A has run for 2–4 weeks, or until the owner asks for it.

## Scope
These are the parent ticket's items, unchanged in substance:
1. Scope 3: the re-route signal, as `route_select --expect` plus a pre-push advisory line.
2. Scope 5: path_report per route, with an `## Escape Of` count.
3. Scope 6: the roster owns globs for the six tools/ validators and generators, plus a role-card regeneration.
4. Scope 7: route_select prints the local test scope from testing-planner's selector (`impact_report --route rN --format paths --paths …`). It is parsed by line prefix, with set letters as an open list.
5. Scope 8: implement-ticket.js phase lists from delivery_routes.yaml. This is design-level: the exact text goes to the owner via lead-planner-u24 before any edit.

## Out of Scope
- Everything in part A.
- Blocking escalation (v3).

## Acceptance Criteria
The parent ticket's AC 3, 5, 6, 7 and 8 carry over, plus a before-and-after timing read (process_timing) over PRs on each side of the merge.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY (part A; must merge first)
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE (the selector; merged as #1086)

## Related Docs
- docs/guides/delivery_process.md ("Delivery routes")

## Related Stored Artifacts
None.

## Related Code Areas
- tools/delivery/route_select.py, tools/delivery/pre_push_advisory_hook.py
- tools/agent-monitoring/path_report.py
- registries/session_roles.yaml
- .claude/workflows/implement-ticket.js (owner ask first)

## Assumptions / Open Questions
- Selector output (merged as #1106; its interpreter comes from `ROUTE_SCOPE_PYTHON` or the untracked `~/.config/rpg-sim/route_scope.yaml`, never a tracked path): the `full-path:` prefix is gone and every route gains a `gap ...` line. Parse by line prefix and pass unknown prefixes through.
- Whether part B is worth building at all is an owner priority question; it has been raised with lead-planner-u24.

## Durable state, lifecycle and clocks
N/A: delivery tooling only.

## Problem
Part A declares and checks routes, but routes don't yet pick the test scope, show up per route in reports, or drive the workflow's phases.

## Approach
Build the deferred items from the parent plan once part A has data, and measure the saving with process_timing before and after.

## Revert Path
Revert the PR; part A keeps working on its own.

## Implementation Notes
Nothing was built (closed 2026-12-25).

## Test Summary
No tests: records and document wording only.

## Files Changed
This ticket.

## Completion Summary
Closed without a build. By its own estimate it saves about 1% of the time per PR for about 590 lines of code.
