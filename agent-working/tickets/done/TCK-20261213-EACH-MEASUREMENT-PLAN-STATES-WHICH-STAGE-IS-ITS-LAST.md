---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-EACH-MEASUREMENT-PLAN-STATES-WHICH-STAGE-IS-ITS-LAST
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-EACH-MEASUREMENT-PLAN-STATES-WHICH-STAGE-IS-ITS-LAST

## Title
Each measurement plan states up front which stage is its last, and what result ends it there

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 0

## Request Summary
Owner go 2026-12-13 22:30, logged on #1093, relayed by the lead (item 3 of 3: stop rule).
A plan says before it runs when it stops: "stage 2 ends it if X; stage 3 runs only if Y". Today a plan adds stages after each result, so a measurement can grow without an end.

## Scope
1. Where plans are written. RPG measurement plans are S9 packets. The only repo text that describes the packet is `tools/rpg_measure/README.md` ("The S9 packet line and the evidence labels"). The S9 rule itself is an owner rule recorded on GitHub, not in a repo file. `docs/simulation_quality/` and `docs/guides/` have no plan template.
2. Add a "Plan header" section to `tools/rpg_measure/README.md` (rpg-owned). Every plan opens with:
   - the claim, and whether it is a behaviour claim (scenario first, see the sibling ticket) or a whole-world outcome;
   - each stage, its cost, and its stop line: "stage N is the last if <result>";
   - the condition for each next stage: "stage N+1 runs only if <result>";
   - what is reported if the last planned stage ends without an answer (a finding and a ticket, not another stage).
   A new stage that the header did not name is a new plan, with its own S9 ask.
3. A worked example from today's day/night orc rerun.
4. Handoff: the rpg planner role card (`docs/guidelines/session_roles/domains/rpg.md`, and `functions/planner.md`) should point at the section. Those files are owned by agent-working-designer (`docs/guidelines/session_roles/**` in `registries/session_roles.yaml`). This ticket sends the pointer request; it does not edit them.

## Out of Scope
- Running stages on GitHub.
- Replay or hash regression.
- A tool that checks plans. Add one later only if plans keep missing the header.
- Editing the role cards or `docs/guides/delivery_process.md` (agent-working-designer's process docs).

## Acceptance Criteria
- `tools/rpg_measure/README.md` has a "Plan header" section with the four parts in Scope 2 and one worked example.
- The section says that an unnamed stage is a new plan with its own S9 ask.
- The section links the "Scenario first" section from TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST, or states it lands with it.
- The ticket records the handoff message to agent-working-designer for the role-card pointer, with its id.
- The next RPG measurement plan after merge carries the header. The ticket's completion notes cite it, or say none ran yet.
- The PR names its SimQ coverage: none changed; doc only.

## Related Tickets
- TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST (item 1 of the same owner go)
- TCK-20261213-A-BODY-THAT-RESTARTS-THE-SAME-GOAL-OR-ACTION-WITHOUT-PROGRESS-IS-FLAGGED-IN-THE-RUN (item 2 of the same owner go)
- TCK-20261118-A-DIAGNOSTIC-KIT-PREFLIGHT-CHECKS-EACH-KIT-ON-BOTH-FROZEN-TREES-BEFORE-ITS-RUN (done; the README's kit preflight and S9 packet line)
- TCK-20261015-STANDARD-PAIRED-MEASUREMENT-COMMAND-FOR-BEHAVIOUR-STEPS (done; the paired measurement command)
- No duplicate found. overlap scan: 2 hits, none duplicate (gate metric rows and warehouse search, not plan text).

## Related Docs
- tools/rpg_measure/README.md
- docs/guides/delivery_process.md (behaviour evidence comes from the pinned runner)
- docs/guidelines/session_roles/domains/rpg.md, docs/guidelines/session_roles/functions/planner.md (agent-working-designer owns)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261015-STANDARD-PAIRED-MEASUREMENT-COMMAND-FOR-BEHAVIOUR-STEPS/

## Related Code Areas
- tools/rpg_measure/README.md

## Assumptions / Open Questions
- Whether the lead wants the rule also in the S9 record format it keeps on GitHub. That is the lead's call; this ticket only writes the repo text.
- Owning seats: `tools/rpg_measure/**` is rpg-planner's. `docs/guidelines/session_roles/**` is agent-working-designer's. `docs/guides/delivery_process.md` has no `owns` entry; process docs route to agent-working-designer.

## Durable state, lifecycle and clocks
None. Doc only.

## Problem
Plans add stages one at a time after each result, so no one can say up front what ends a measurement.

## Approach
A required plan header in the README where S9 plans are described, with a worked example, plus a pointer request to the role-card owner.

## Revert Path
Revert the commit; the README section goes.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
Replaced by the kit limit (#1093 7881373782 d) and one scenario per PR (#1093 8024911069 a).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261213-EACH-MEASUREMENT-PLAN-STATES-WHICH-STAGE-IS-ITS-LAST: close, retired
```
