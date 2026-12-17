---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
tags: [process-improvement]
---

# Plan

Evidence: investigation.md. No implement-ticket.js, CLAUDE.md, role card, src/ or #1154 branch change.

## Files
| File | Change |
|---|---|
| .claude/agents/architecture-reviewer.md | new "Design fit" section; one clause in `description:`; a line in Registry Lookup and What to Review saying they do not apply to design-fit |
| docs/guides/delivery_process.md | new section "Design-fit review" (the trigger rule and the roadmap path) |
| docs/ai/agents.md, docs/ai/ticket-lifecycle.md | name the third mode |
| tests/tools/test_architecture_reviewer_design_fit.py | new |
| ticket, stored artifacts | eval inputs and outputs |

## 1. Mode text (proposed, verbatim)

> ## Design fit (mode `design-fit`)
> Runs only when the caller's prompt says `design-fit` and gives the ticket and plan.md paths. Nothing else in this card applies to it, except Background Commands. It checks design, not rules; it never returns APPROVED, NEEDS_CHANGES or BLOCKED.
>
> **Read only this, at most 10 tool calls:**
> 1. The ticket and plan.md, whole; investigation.md, first 150 lines.
> 2. `docs/world_rules/design_principles.md`, whole (up to 80 lines). If it is absent or not marked owner-confirmed, say so and judge principles against CLAUDE.md's Architecture Rule only. Never invent a principle.
> 3. At most 5 entries of `registries/mechanisms.yaml`, 600 characters of each: those whose `implemented_by` names a path the plan names, else those the plan names by id. Print the entries with a script; do not read the file.
> 4. The current milestone epic's `## Scope` list (the path is in delivery_process.md, "Design-fit review"), up to 40 lines, and the Request Summary of at most 2 of its children. A child already in `tickets/done/` is not a planned consumer.
> Read no other documents and no source.
>
> **Answer:**
> - Principles: which does the plan meet or break?
> - One-use-case coupling: for each new record, field or mechanism, is its identity or key, lifecycle, name or enum values tied to the first use case?
> - Consumer test: name 2 planned features from item 4 that would reuse it, and say for each whether it could use it unchanged. If you cannot name 2, say how many you found; do not invent one.
>
> **Verdict:** `COUPLED` if identity, lifecycle, name or enum is tied to the first use case. `OWNER_DECISION` if the fit turns on a world rule or a direction that neither the principles nor the ticket settles, or the plan departs from a principle on purpose. Else `FIT`. If neither file states the new record's key and lifecycle, give no verdict: return `NOT REVIEWABLE: <what is missing>`.
>
> **Reply with only this, at most 150 words:**
> ```
> DESIGN-FIT <ticket id>
> Identity: <key fields>
> Lifecycle: <created, ends, who clears it>
> Consumers: <name> unchanged yes|no; <name> unchanged yes|no
> Coupling: none | <what is tied to the first use>
> Principles: <ids met or broken> | page absent
> Verdict: FIT | COUPLED | OWNER_DECISION
> Reason: <one sentence>
> ```

`description:` gains: "Mode design-fit checks a plan's design when it adds a durable record, a shared mechanism or a cross-domain seam (delivery_process.md, Design-fit review)."

## 2. Trigger rule (proposed guide text)
> ### Design-fit review
> Before code, the domain planner runs `architecture-reviewer` in mode `design-fit` on plan.md when the plan: adds a durable record or field; adds a shared or reusable mechanism (including a new `registries/mechanisms.yaml` entry); or crosses a domain seam. This holds on every route, including R0 and R1. Do not run it on any other plan (a bug fix inside one record, a tuning value, docs, tests, tooling). The planner sends the reply to the lead, who checks it across domains and takes `OWNER_DECISION` to the owner (#1093 7800006115); on each src PR the lead checks that it ran (#1093 7799831239). The review stays the planner's.
> Current milestone epic for the consumer test: `agent-working/tickets/todos/TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.md`. Update this line when the milestone changes.

## 3. Summary shape and read caps
As in the mode text. Caps: 10 tool calls, principles 80 lines, investigation 150 lines, 5 mechanisms at 600 chars, epic 40 lines plus 2 summaries, reply 150 words.

## 4. Where the rule lives (designer decides)
| Option | Reach | Cost |
|---|---|---|
| **A + C (recommended)**: full rule in delivery_process.md, one clause in the agent `description:` | every session with the Agent tool sees the clause | about 40 tokens on each seat's start context |
| A only | planners who open the guide | none; easy to miss on the short path |
| B: non-injected section in functions/planner.md | only who opens the role source | none; weakest |

## 5. Roadmap source
The current milestone epic ticket's `## Scope` list, path named once in the guide section. After M1, the line moves to the next milestone's epic. cognition_milestone_design.md is not read (71k chars); if M1's children cannot supply 2 consumers, the reply says so. There is no M1 todos folder, unlike the ticket's answer 3.

## 6. Eval (code stage)
- #1154's plan.md is 20 lines and identical before and after the rework; the record's key is only in the ticket's "Durable state" line. Each arm gets ticket + plan.md:
  `git show <sha>:agent-working/tickets/done/$S.md` and `git show <sha>:agent-working/stored_artifacts/$S/plan.md`, S = TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES, sha 7f6680fb8 (pre-hold) and f30cabcb6 (rework; local commit, not on origin). No branch is checked out.
- Leaks removed before the run, and listed in the artifact: the principles draft's P6 lines naming #1154 as the bad example; the rework ticket's owner-decision note. The reviewer gets only the extracted files and is told not to search; its tool calls are checked.
- Three runs: pre-hold with no principles page; pre-hold with the redacted page; rework with the redacted page. Expected: COUPLED, COUPLED, FIT.
- Run by a fresh agent told to follow the card's section in this worktree (a session may not reload an edited agent file).
- The mode text is committed before the first run. A change after a miss is recorded with both outputs; an output is never edited. A miss is reported, not tuned away.
- Token use per run goes in the artifact.

## Rulings needed
- R1: trigger rule location (section 4).
- R2: `NOT REVIEWABLE` is a fourth reply the ticket does not list. Needed when a plan never states its record's key; #1154's plan.md alone is such a case.
- R3: delivery_process.md: route.py calls it unowned; TCK-20261215's notes give its wording to the ubuntu agent-working-planner (#715 6720445592). Please confirm I may add the section.
- R4: follow-up, not this ticket: a plan gate in implement-ticket.js (owner ask).
