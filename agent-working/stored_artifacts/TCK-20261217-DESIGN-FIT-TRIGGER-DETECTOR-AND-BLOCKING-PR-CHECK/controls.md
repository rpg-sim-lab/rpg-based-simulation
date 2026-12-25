---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Reviewer controls (scope 6), pre-registered

Written 2026-12-25 before any run. No run has been made for this ticket. The planner checks these choices first.

## How a control is run

- One run per control (n=1): `architecture-reviewer`, mode `design-fit`, the card and `docs/world_rules/design_principles.md` as on main at 6028f798d.
- The reviewer is given only the `control_inputs/` copies of the ticket, plan.md and investigation.md. They are `.md.txt` so they are not read as tickets.
- No rerun to get a wanted verdict. `NOT REVIEWABLE` counts as a failed control.
- Pass: every FIT control returns `FIT`. Otherwise T1 stays report-only and the card is fixed before blocking.

## Controls

### C1, mechanism: TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS (done, #1370)

- Inputs: `looter_{ticket,plan,investigation}.md.txt`, from a2742a29c, the last commit before the plan recorded a design-fit result. None of the three mentions one.
- Key and lifecycle: no new state; a part-taken corpse keeps its decay tick (ticket, "Durable state").
- Seam list: present, with signatures: `what_fits(bag, stacks)` (moved), `corpse_offer(taker, state, corpse)` (new).
- **Expected: `FIT`.** `what_fits` names no kind or use and already has two callers (heir, looter). `corpse_offer` names the thing looted, not who loots or why.
- Risk to the expectation: a strict reading of "names one kind or use case" could flag `corpse_offer`.

### C2, durable record: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE (done)

- Inputs: `review_record_{ticket,plan,investigation}.md.txt`, from 8dfebe596, plan revision 1, the text written for its design-fit review. No verdict in it.
- Key and lifecycle: one file per run; opened at kernel construction, closed at shutdown or the size cap, deleted with the run folder (plan, "Durable record").
- Seam list: present in the same section. Signatures are given in the module section for most functions, not on the list line itself.
- **Expected: `FIT`.** It records every body of every kind, nothing in the simulation reads it, and its rows are additive for later readers.
- Risk to the expectation: the name `ReviewRecord` comes from its first reader (the review page).

## What these two do not prove

- Both texts have had a design-fit run that returned `FIT` (the plans at later commits say so). These runs are replications on frozen inputs, not blind cases. I found no done ticket that adds a record or shared mechanism, states a seam list and was never reviewed; the search was not exhaustive.
- Both are small and clearly bounded. They do not show how the reviewer treats a large plan.

## No second COUPLED control

I found no clean one. The parent ticket's case (#1154 before its hold) returned `COUPLED` twice, on a redacted page; the live page now names that case as its bad example, so a live-page run of it would prove nothing.

Rejected:
- `DangerReport` (TCK-20261216, town defence): the plan calls the shape neutral, but the enum has one value and two end causes assume a hostile source. No single verdict is clearly right.
- Guild membership record (#1206): no per-plan seam list; the answer would be `NOT REVIEWABLE`.
- TCK-20261225 level-up skill grant: has a good seam table and a recorded `FIT`, but the ticket is not done.

## Input hashes (sha256, first 16)

| file | bytes | sha256 |
|---|---|---|
| looter_investigation.md.txt | 1626 | cb287b2378757efc |
| looter_plan.md.txt | 2535 | 0496d07910327ce9 |
| looter_ticket.md.txt | 3738 | b61e9cf89e602797 |
| review_record_investigation.md.txt | 13974 | 0fcc5d4abbadbb64 |
| review_record_plan.md.txt | 12224 | 6a6a1d861d578ed5 |
| review_record_ticket.md.txt | 8045 | 8a274eda23377a22 |

The source commits are on remote feature branches only (both PRs were squash-merged), so the copies here are what reproduces the runs.
