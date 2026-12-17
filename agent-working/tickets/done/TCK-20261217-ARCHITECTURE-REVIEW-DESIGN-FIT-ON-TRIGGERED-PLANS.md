---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
phase: done
date: 2026-12-17
tags: [process-improvement]
---

# TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS

## Title
Architecture review checks design fit on plans that add a durable record, a reusable mechanism or a cross-domain seam

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 0; layers 0

## Request Summary
Owner decision #1093 7800006115 (2026-12-17), filed on lead-planner-u24's finding. Architecture review becomes deeper and design-aware, and runs on plan.md before code:
- it checks fit with the project vision;
- it checks for one-use-case coupling;
- it names future consumers.
The review's summary goes to the lead, who holds the cross-domain context. The lead asks the owner to confirm when the design is a real architecture decision. It runs only on selected plans, not every ticket, to limit time and tokens.
The owner named the work: agent-working-designer upgrades architecture-reviewer and the trigger rule; rpg-planner drafts a one-page design-principles doc from #1093 rulings for owner confirmation (separate work, not this ticket).
Related owner rule #1093 7799831239: the lead checks on every src PR that the domain planner ran the design review. The domain planner keeps ownership of the review.
Worked bad example (#1093 7799757328): #1154 S3 AreaSearch. The record's identity was tied to material search, so the owner held the merge for a neutral identity (intent_kind, subject, region_id). The 'target found' test also moved out of the search lifecycle.
Today `.claude/agents/architecture-reviewer.md` checks rules only: durable state, mutation path, API boundary, systems vs local hacks, strategy/tactics, reason/metadata, Mechanics Bible, engine contracts and parity. Nothing asks whether a new record or mechanism is shaped for one use. No doc tells a hand-orchestrating domain planner when to run the reviewer on plan.md.

## Scope
1. **Design fit section** in `.claude/agents/architecture-reviewer.md`, run in a new mode, `design-fit`, on plan.md. It answers:
   - Principles: does the plan fit the design-principles page? If the page is absent or not yet owner-confirmed, the reviewer says so and checks against CLAUDE.md's Architecture Rule only. It never invents principles. (The page is present on main since #1157; this is only the missing-page path.)
   - One-use-case coupling: are the identity or key, lifecycle, names and enums of each new record, field or mechanism tied to the first use case?
   - Consumer test: name 2 planned features, taken from the roadmap items read, that would reuse the record or mechanism, and say whether each could use it unchanged. If none can be named, say so.
2. **Bounded reading**, with fixed caps set in the plan:
   - the design-principles page;
   - the `registries/mechanisms.yaml` entries nearest the plan (by layer or the mechanisms the plan names);
   - the upcoming roadmap items (the investigation finds the source: the current milestone epic and its SEQUENCE, or a roadmap doc).
   The reviewer does not read the whole tree.
3. **Design summary output**, a fixed short shape:
   - identity;
   - lifecycle;
   - named consumers, each with yes/no for "unchanged";
   - a coupling finding;
   - verdict `FIT | COUPLED | OWNER_DECISION`;
   - one sentence of reason.
   The domain planner sends it to the lead, who checks it across domains and takes OWNER_DECISION items to the owner.
4. **Trigger rule.** Run it when the plan:
   - adds a durable record or field;
   - adds a shared or reusable mechanism (including a new `registries/mechanisms.yaml` entry);
   - crosses a domain seam.
   Do not run it on other plans. Write the rule where domain planners read it. The investigation names the place: the reviewer card plus `docs/guides/delivery_process.md`, or a new short guide that the card cites. It also checks the pipeline Review phase prompt.
5. **Worked example as an eval.** Run the new mode on #1154 S3's plan as it stood before the hold. It must flag the material-tied identity, COUPLED or OWNER_DECISION. Also run it on one plan that should pass FIT. Record both outputs as a stored artifact. This is read-only and needs no host slot.

## Out of Scope
- The design-principles page itself (rpg-planner drafts it; the owner confirms it).
- An enforcing plan gate in `.claude/workflows/implement-ticket.js`. The owner called it optional, and implement-ticket.js edits are an owner ask. The plan may propose one as a follow-up.
- Seat role-card lines (owner 7673971988: no new card lines without the owner).
- CLAUDE.md text (its own owner ask).
- Changing the rule checks or the Architecture-Verify mode.
- Any `src/`, docs/mechanics, docs/engine or parity ledger edit.

## Acceptance Criteria
1. The reviewer card has a design-fit mode with the three questions, the bounded reading list with caps, and the summary shape.
2. The trigger rule is written in a place every domain planner reads before plan review, and it says when not to run.
3. On #1154 S3's pre-hold plan, the mode flags the material-tied identity. On a control plan, it returns FIT. Both outputs are stored as an artifact (inspected, not tuned to pass).
4. A run's design summary is at most about 150 words, and the reviewer reads no more than the capped inputs. The eval output states its token use.
5. tests/tools and tests/docs pass on GitHub CI, including any card or agent-list tests that read `.claude/agents/`.

## Related Tickets
- TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS (agent list; #1155)
- TCK-20260705-GATE-DET-ARCHITECTURE-REVIEWER (Architecture-Verify)
- #1154 S3 (rpg-planner's lane; the worked example)

## Related Docs
- .claude/agents/architecture-reviewer.md
- docs/guides/delivery_process.md
- docs/ai/ticket-lifecycle.md (Architecture Review / Verify)
- registries/mechanisms.yaml
- docs/design_patterns.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS/ (investigation, plan, test plan, eval inputs and results)

## Related Code Areas
- .claude/agents/architecture-reviewer.md
- .claude/workflows/implement-ticket.js (Review phase; read only here)

## Assumptions / Open Questions
1. The path of the design-principles page: agree it with rpg-planner so the card cites a fixed path. Until the page exists, the mode reports "principles page absent".
2. Where the trigger rule lives (scope 4). The investigation compares options; agent-working-designer decides.
3. The source of roadmap items for the consumer test. The investigation names it.
4. #1154 S3's pre-hold plan text: locate it (the branch history or staging artifacts) without checking out the branch.

Answers (lead-planner-u24, 2026-12-17):
- (1) The principles page is `docs/world_rules/design_principles.md`. The owner approved it (#1093 7800115598): 9 principles, P1-P9, with P7 citing #715 6997644382. rpg-planner publishes it. The page is present: it landed on main in #1157 (619c57d48). The card cites the docs/ path only, and the CLAUDE.md Architecture Rule fallback is only the missing-page path.
- (2) The trigger rule's location is agent-working-designer's call. It must sit where every domain planner reads it at plan stage.
- (3) Roadmap source, for now: the M1 status file `/mnt/data2/rpg-measure/status/m1_status_and_backlog_1217.md` (outside the repo) plus the M1 epic's todos folder. The plan names a stable in-repo source for the card.
- Eval pair (scope 5): #1154's pre-hold plan must return COUPLED. The FIT control is the reworked design at f30cabcb6 (rework 7f6680fb8..f30cabcb6). The owner accepted it, with a tripwire test, at #1093 7800077363.
- Order: this ticket goes first, ahead of TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY. M1 item 2, the seam ticket, needs plan-stage design reviews in the next days.
- Review chain: agent-working-planner-u24 reviews the plan, then agent-working-designer reviews the design, then the lead does its R-check. No code before the lead's R-check.

## Durable state, lifecycle and clocks
N/A: agent and doc text only; no simulation state.

## Problem
Architecture review checks rules but not design: a new record shaped for its first use case passes, as #1154 S3 AreaSearch did, and the owner caught it at merge.

## Approach
Add a triggered design-fit mode to architecture-reviewer, with bounded inputs and a short summary that goes to the lead. Write the trigger rule where planners read it. Prove it on the S3 example.

## Revert Path
Revert the PR; the reviewer card and the guide text return as they were.

## Implementation Notes
- Reviews: planner plan review, designer (#634 7800810151, D1-D6 applied), lead R-check (#634 7800825122).
- Guide text: planner wording, then E1 and E2 verbatim from #634 7801467034. The trigger covers only plans that change `src/`, so scope item 4's three triggers apply within that.
- Lead ruling after eval runs 1-3 changed the card: a coupling tied to an owner ruling is FIT with `Accepted coupling: <id>`. Card at eval f7a4dd6e9, card after the change 5d9f612a9. No eval run was made on the new card.
- "With several couplings, the worst verdict wins" was added by the implementer to order the new verdict against the others.
- Lead finding 2026-12-17 (owner catch #2 on #1154, relayed by the planner): the card asks a "Seams" question and replies with a `Seams:` line. A lead-approved scope add (inside #1093 7800006115) requires a seam list, else NOT REVIEWABLE; the guide states it. Card ac7225c63.
- Docs step: docs search named `docs/guides/delivery_process.md` (updated) and three plan or pilot records that mention the card in passing (not updated).

## Test Summary
New `tests/tools/test_architecture_reviewer_design_fit.py`, 9 tests; pytest runs on GitHub CI only. Its functions were called directly and passed; ruff passed.
Eval (n=1 per arm, not a hit rate): pre-hold runs COUPLED twice as expected; rework control COUPLED (expected FIT); a post-hoc run with the owner-decision note restored OWNER_DECISION as expected.
Post-hoc run 5 (seam question): stored inputs NOT REVIEWABLE (no seam list) and, with a seam note added, COUPLED on the seam, both as expected.
Known gap: AC3 NOT MET as written: the control returned COUPLED, not FIT.

## Files Changed
- .claude/agents/architecture-reviewer.md
- docs/guides/delivery_process.md
- docs/ai/agents.md
- docs/ai/ticket-lifecycle.md
- tests/tools/test_architecture_reviewer_design_fit.py
- ticket, stored artifacts, monitoring, docs/REGISTRY.yaml

## Completion Summary
The architecture reviewer has a triggered design-fit mode, and the delivery guide says when a domain planner runs it and who checks that it ran. It now also needs a seam list and flags a seam named for one use. The owner-confirmed principles page is present (#1157); the fallback applies only if it is missing. No eval run reads the live page yet; the FIT controls in the T1 ticket will be the first.
Acceptance: 1, 2 and 4 met. 3 not met. 5 is checked by CI on the PR.
Known gap: AC3 NOT MET as written: the control returned COUPLED, not FIT.
Hypothesis for the miss, untested: the rework kept a lifecycle tie on purpose (#1093 7800077363), and with the decision note redacted the reviewer could only see an unstated coupling.
Follow-up: a real FIT control is still missing; the lead's 2026-12-31 count of live replies can serve as one.
Per-review token cost: about 61-69k over the runs, mostly the fixed card and session overhead.
