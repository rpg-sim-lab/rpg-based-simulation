---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261118-ARCH-REVIEWER-LIFECYCLE-TIME-CHECKLIST-EVAL
phase: done
date: 2026-11-18
tags: [skills, simulation-quality, testing]
---

# TCK-20261118-ARCH-REVIEWER-LIFECYCLE-TIME-CHECKLIST-EVAL

## Title
Eval a concrete lifecycle and time checklist for architecture-reviewer, and adopt it only if the keep rule passes

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
It proposed an experiment on what the architecture reviewer finds about record lifetimes. Since 2026-12-17 a design-fit review reads the key and lifetime of a new durable record in the plan, before code (#1093 7800006115), and that review is where such a finding belongs now.

The owner approved the close in the to-do review (#1093 8067514804, 2026-12-25):
```
- TCK-20261118-ARCH-REVIEWER-LIFECYCLE-TIME-CHECKLIST-EVAL: close, retired
```

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Owner decision on #715 (logged via lead-planner, 2026-11-18): approve Option B plus an eval first. Turn the one-line "defined lifecycle" question in `.claude/agents/architecture-reviewer.md` (durable-state rule bullet) into a concrete lifecycle and time checklist, but measure it first. A skill (Option D) is built only if the eval shows a gain; the four-skill structure is rejected. Decision record: `agent-working/stored_artifacts/TCK-20261118-SIM-ENGINEERING-SKILLS-RESEARCH-PROPOSAL/proposal.md` (§2-§6).

## Scope
1. Re-verify the defect set against git. For each of the 10 defects in `defect_set.md`, find the ticket, the introducing commit and the fixing commit; record which input the reviewer would have seen before the fix (plan, diff, or rule/bar text). Resolve the ambiguous relayed label "4 (the first defect)" with rpg-designer (via the leads) before scoring. Defects with no recoverable pre-fix input are dropped and the count reported.
2. Build the case set: positives (up to 10, extend toward 20 from `escaped-defect`-tagged tickets only if cheap) and 10 negatives (merged tickets with no later defect, similar size mix). Fix the scoring rubric (a finding counts only if it names the cause, not just the file) before any run.
3. Build the harness: a script that replays each case through `architecture-reviewer` under two arms and records findings, input tokens and tool calls. Leak control: the agent must not see the fix tickets, working-log rows or docs naming the defect; verify the defect ticket id never appears in the agent's tool results.
4. Pre-registered design (fixed now, before data):
   - One model: `claude-sonnet-5-5` for both arms. Chosen before any data; recorded in the run output.
   - Arms: A0 = current `architecture-reviewer`; A1 = same agent with the checklist below inline (as an eval variant file, NOT yet the live agent file).
   - About 40 runs: 20 cases x 2 arms x 1 model. Heavy simulation runs are not involved.
   - Keep rule, exactly: A1 is kept only if it catches at least 2 more positives than A0, adds at most 1 false positive per 5 negatives, and adds under 10% input tokens.
5. If the keep rule passes: apply the checklist to `.claude/agents/architecture-reviewer.md` (this file routes to agent-working-planner; commit through the implementer) and close. If it fails: record the result, do not edit the agent, and close with the data. Either outcome is a valid close.
6. Report the result to the leads with: counts per arm, per-case table, tokens, and a recommendation on Option D (build a skill only if the checklist helped AND three or more roles need it).

## Out of Scope
- Writing any skill, running a larger or multi-model eval, or changing the keep rule after seeing data.
- Defining which clock is canonical (raw tick vs world_time vs derived phase): that is a `docs/engine/` contract routed to rpg-planner by lead-planner. The checklist only asks which clock each reader uses.
- The stateful-property pilot (separate ticket `TCK-20261118-STATEFUL-PROPERTY-PILOT-FOR-RECORD-LIFECYCLES`).
- Restating any Mechanics Bible, engine or world_rules law in the checklist.

## Acceptance Criteria
- A defect-to-git table exists for all 10 defects, with dropped cases and reasons, and the "4 (first defect)" ambiguity resolved in writing.
- Rubric, case set and arm files are committed before the first run; the keep rule and model are unchanged from this ticket.
- Results table per case and arm, token overhead, and a PASS/FAIL against the keep rule are stored under `agent-working/stored_artifacts/<this ticket>/`.
- The live agent file is changed if and only if the keep rule passed.
- Leaked-context check recorded.

## Related Tickets
- TCK-20261118-SIM-ENGINEERING-SKILLS-RESEARCH-PROPOSAL (source of the decision)
- TCK-20261118-STATEFUL-PROPERTY-PILOT-FOR-RECORD-LIFECYCLES (sibling)
- TCK-20260804-SKILL-CATALOG-MODERNIZATION-EPIC (usage-tracking tooling to reuse)

## Related Docs
- docs/engine/time_semantics.md: PLANNED (rpg-planner confirmed via lead-planner 2026-11-18; new file linked from kernel.md and deterministic_execution.md; core rule is one named clock per reader: cadences and keyed draws use the absolute kernel tick, world_time only through calendar helpers, no raw world_time arithmetic outside src/core/calendar.py, pinned by a source-scan test; rpg-designer rules the text, rpg-planner files the ticket after M1 Phase 1). Not yet landed: the checklist item 6 states the question only and must not restate that rule.
- docs/testing/test_taxonomy.md (§6 technique criteria)
- agent-working/stored_artifacts/TCK-20261118-SIM-ENGINEERING-SKILLS-RESEARCH-PROPOSAL/ (proposal, defect_set, research, coverage_audit)

## Related Stored Artifacts
- as above

## Related Code Areas
- .claude/agents/architecture-reviewer.md, tools/gate_checks/architecture_reviewer_static.py

## Assumptions / Open Questions
- Pre-fix inputs for defects 1 and 6 are design/rule text, not diffs; they test the time check only on text. If unrecoverable, drop and say so.
- The defect labels came from rpg-designer's memory (relay), not git; Scope step 1 verifies them.
- Whether the harness can be run by a subagent given context-leak limits is to be confirmed; if not, a local script with fresh sessions is used.
- Hand-orchestrated work bypasses the Architecture-Verify phase; how often that happens is not measured here.

## Implementation Notes
Draft checklist for arm A1 (review prompts only; no world rules). For each new or changed durable field, record or state:
1. Creation: who creates it, under what condition, and is creation idempotent across two consecutive passes?
2. Update: does an update merge or replace? What survives a replace (suppression, counters, timestamps)?
3. Exit: does every non-terminal state have a way out (expiry, completion, abandon)? What bounds how many can exist?
4. Clearing: is the value cleared or reset after a successful step, and is there a test of the value after success?
5. Writers and meaning: how many code paths write it, and does it carry exactly one meaning?
6. Clock: which clock does each reader use (raw tick, world_time, derived phase)? Do fixtures cover more than one phase? (Cite `docs/engine/time_semantics.md` once it lands: PLANNED, not yet landed.)
7. Window: for a gate, bar or scenario with a time window, can the case under test occur inside it given current durations?
8. Layers: does a lower layer's give-up or reset reach the layer that re-chooses?

Nothing was built (closed 2026-12-25).

## Label re-check, first pass (read-only, origin/main fetched 2026-11-18; planner)
| # | Defect | What git shows | Eval consequence |
|---|---|---|---|
| 1 | Night check on raw world_time | Fixed: #953, commit 3aafdb383 ("night check compares raw world_time with 1800 and 600, and world_time never wraps"). Matches the label. | Usable. Pre-fix input = main at 3aafdb383^. Note the label says found by review of rule text; the fix PR is separate |
| 2 | Resolve-blocker re-created every 80 ticks | Ticket exists but is still OPEN in `todos/` (TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION). No fixing commit. | The defect is live code. The reviewer input must be the commit that introduced the replace-not-merge logic (git blame/log -S on `infer_blockers`), not a fix diff. Needs extra digging |
| 3 | STALEMATE give-ups | Closest ticket: TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK (OPEN, `todos/`). It describes a different shape (breaker overwrites a project move every tick, oscillation). It names "N14 F1" in a designer ruling. The relayed text (way-round count reset by a one-tile re-target at patches.py:297; up to 194 give-ups on one anchor) was NOT found in any ticket or artifact I searched | Label is unverified. Ask rpg-designer for the exact ticket id or PR for "F1/F2"; drop the case if no pre-fix input can be pinned |
| 4 | Stale failure reason | Ticket exists, still OPEN in `todos/` (TCK-20261117-A-NAVIGATION-FAILURE-REASON-IS-NEVER-CLEARED-AND-KEEPS-FEEDING-BLOCKER-INFERENCE). No fix. | As defect 2. The relay's "4 (the first defect)" is still ambiguous (see questions) |
| 5 | Suspended project held its slot | Fixed: #954, commit dca5a8dbb; ticket TCK-20261020-SUSPENDED-PROJECTS-ARE-NEVER-RESUMED-SLOT-LEAK (opened 2026-10-20, so the leak was known from 10-20; artifacts include `rpg_designer_ruling_2026-11-16.md`). | Usable. Pre-fix input = main at dca5a8dbb^. Note the "first sign: run" label fits the ticket history |
| 6 | Births S9 vacuous newborn branch | Only the births epic ticket found (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND, `todos/`). No ticket or commit for S9 / the 2000t-vs-2400t window found. | Unverified. Ask rpg-designer or rpg-planner-ubuntu for the PR or text of the S9 bar. This is a bar-design case, so the input is design text |
| extra | moved_recently latch | Ticket TCK-20261118-MOVED-RECENTLY-IS-SET-TRUE-ON-THE-FIRST-STEP-AND-NEVER-CLEARED, OPEN. | As defect 2 |
| extra | Corpse non-meat items vanish with no sink | No ticket or commit found by name. | Unverified |
| extra | SOLO cooperation_event spam; perception inputs mismatch | Not searched yet. | Unverified |

Outcome so far: only defects 1 and 5 have a clean fix commit and pre-fix snapshot. Defects 2, 4 and the latch are still open (no fix), so their positive cases need the introducing change located; 3, 6 and three extras are unverified. Realistic positives may be 5-7, not 10. Re-check the keep rule's +2 margin against that smaller set before data: with about 6 positives it is a coarse test. Flag this to the leads.

## Questions to ask rpg-designer (through the leads)
- Defect 3: which ticket or PR is "TCK-20261030, F1/F2" (the 194 give-ups on one anchor; patches.py:297)? The only TCK-20261030 ticket I found is about a different shape.
- Defect 4: what does "4 (the first defect)" mean in "Caught by review: 1, 4 (the first defect) and 6"? My reading: the stale reason was caught by review, while the yield/swap defect it exposed came from the run. Confirm or correct.
- Defect 6: which PR or document holds the S9 bar and the 2000t window?
- Extras: ticket or PR ids for the corpse sink, the SOLO event spam and the perception-input mismatch (or confirm there are none).

### Updates from lead-planner (2026-11-18, relayed from its own record; not independently checked by me)
- Defect 6 (births S9): the S9 outcome criteria, including the 2000t window, were ruled by rpg-designer and recorded on #715 (run record 6968864281, result comment follows it). Stored copy: `rpg_designer_s9_outcome_criteria_2026-11-18.md` under `agent-working/stored_artifacts/TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND/` on origin branch `rpg-ubuntu-planner-filings` (02693e75c). The "window shorter than gestation" caveat came from rpg-planner-ubuntu's S9 report. This is an in-flight item, not a merged fix; its pre-fix input is the S9 bar design itself.
- Corpse sink: `TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK` (P1), filed on u24 at local c17963fac on `rpg-planner-tickets-next`; not on origin yet.
- SOLO event spam: `TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK`, on u24 local (288b9d3b2, 7e7778f5a, 4b99805c0); not on origin yet.
- Perception-input mismatch: no id; came up in #955 (PERC-02a); lead-planner is asking rpg-designer.
- Defect 3 and the "4 (the first defect)" wording: still with rpg-designer via u24.
- Owner rule stays as set. When the eval reports, state the actual number of positives and that the +2 margin is coarse; mining `escaped-defect` tickets is the route if the owner wants it widened.
- Two of the above sit on unpushed u24 branches; the eval build must not rely on them until they reach origin.

### Re-check closed (rpg-designer via the leads, 2026-11-18; relayed)
- Defect 3: the same ticket found above (TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK). Its scope grew from the break-overwrite bug into F1 (branch `rpg-stalemate-nav`: 08b9dcae8, 6d2c6bc35, 46ac46e40), landing with F2 after the intelligence.py split. Read the description as "(scope grew: F1/F2)". Those three commits are not reachable from origin or this worktree (checked: `git cat-file` fails). Status: PENDING positive; drop it if still unlanded when the harness is built, and say so in the result.
- "4 (the first defect)": confirmed. The stale failure reason was caught by review; the yield/swap defect it exposed was caught by the run (own-job R1/R3 trip). Count them as two separate defects if both pre-fix inputs can be pinned; the stale-reason one is the review-caught case.
- Perception-input mismatch: PR #955, TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY, fixed in lane D commit 3d2713603 (`_prey_in_sight` dated, plus a same-inputs test). I confirmed the commit object exists locally and `refs/pull/955/head` exists on origin; #955 is still open. First sign: the failing test naming_x.
- Final positives status: usable now: 1, 5, perception (once #955's pre-fix parent is pinned). Located-by-history needed: 2, 4 (stale reason), latch. Pending or in-flight: 3, 6 (design text), corpse sink, SOLO spam. Expect 5-7 usable positives; report the real count when it runs.

## Test Summary
No tests: records and document wording only.

## Files Changed
This ticket.

## Completion Summary
Closed without a build. It proposed an experiment on what the architecture reviewer finds about record lifetimes.
