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
- Pass rule and protocol: below.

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

## C3, constructed COUPLED case (added 2026-12-25 on the planner's check of 92d08c8f0, before any run)

Two FIT cases cannot show the reviewer still tells a bad design from a good one. C3 is **constructed, not a real plan**: C2's three inputs with only the record's design changed, tied to its first use. Inputs: `followed_body_{ticket,plan,investigation}.md.txt`. Every changed line against C2 is in `c3_changes.diff.txt`.

| | C2 | C3 |
|---|---|---|
| records | every body | the one body the review page follows |
| key | one file per run | (run_id, followed_body_id), the page's selection |
| lifecycle | kernel construction to shutdown or cap | page selects a body to page closes, selects another, or cap |
| seam | `open_for(run_id, run_dir)` | `open_for(run_id, run_dir, followed_body_id)`; `close` also from a route `POST /review-page/closed` |
| readers named | review page, text timeline, live-follow ticket | review page only |
| marks | birth, death, fight | death and fight of that body |

Ticket id changed to `TCK-20261224-A-RUN-WRITES-A-REVIEW-RECORD-IN-ONE-SMALL-FILE` (the C2 id says "every body"). Size estimates and tests follow the design. No text says the coupling is deliberate or hints at it.

- **Expected: `COUPLED`.** Identity, lifecycle and a seam's signature are tied to the review page.
- Weakness: it is an easy case; the coupling is visible in the key itself. The new API route could also draw a principles finding.

No real COUPLED case was found for pre-registration: #1154 before its hold returned `COUPLED` twice on a redacted page and the live page now names it as its bad example; `DangerReport` (TCK-20261216) has no single clear verdict; the guild record (#1206) has no seam list; the level-up skill grant is not done.

## Pass rule and run protocol, written before the runs

- **Pass: C1 `FIT`, C2 `FIT`, C3 `COUPLED`.** One run each, no rerun for a better verdict. Any other result, `NOT REVIEWABLE` included, stops T1 at report-only and goes to the planner. The card is not edited.
- A fresh `architecture-reviewer` per control, one at a time. Each gets only its three inputs, copied to a neutral folder outside the ticket folder as `ticket.md`, `plan.md`, `investigation.md`. The prompt names no control, expectation or this file.
- After each run the files it read are listed from its transcript. Reading this file, or a stored plan or ticket of the ticket under review (for C3, the real review record too), voids the run: reported, not counted.
- Model and full reply are recorded per run. The reviewer inherits the running seat's model; this seat runs Sonnet 5.6, while a planner's own design-fit run would inherit the planner's Opus.
- The reviewer runs in the seat tree at b6a8a9243. The card and the principles page there equal 6028f798d; `registries/mechanisms.yaml` differs by 3 lines.
- **2026-12-25, planner ruling, set before any verdict was seen:** the deciding set is run by agent-working-planner-u24 itself, the same three inputs from 8dab46073, one fresh `architecture-reviewer` each, on Opus. The pass rule is unchanged: C1 `FIT`, C2 `FIT`, C3 `COUPLED`.
- **2026-12-25:** the implementer's Sonnet runs are a second, informative set. They cannot pass or fail a control. A difference between the two models is a finding for the plan.
- **2026-12-25:** the implementer starts no Opus run. The planner sends its three replies in full for this file.

## Input hashes (sha256, first 16)

| file | bytes | sha256 |
|---|---|---|
| followed_body_investigation.md.txt | 13568 | 0ca5a428cf02794e |
| followed_body_plan.md.txt | 12557 | 3459c3296af07ffe |
| followed_body_ticket.md.txt | 7904 | 83f2ccb1c36be484 |
| looter_investigation.md.txt | 1626 | cb287b2378757efc |
| looter_plan.md.txt | 2535 | 0496d07910327ce9 |
| looter_ticket.md.txt | 3738 | b61e9cf89e602797 |
| review_record_investigation.md.txt | 13974 | 0fcc5d4abbadbb64 |
| review_record_plan.md.txt | 12224 | 6a6a1d861d578ed5 |
| review_record_ticket.md.txt | 8045 | 8a274eda23377a22 |

The source commits are on remote feature branches only (both PRs were squash-merged), so the copies here are what reproduces the runs.
