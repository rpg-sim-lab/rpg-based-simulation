---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
tags: [process-improvement]
---

# Eval results

Run 2026-12-17 on card commit f7a4dd6e9. One run per arm (n=1), fresh general-purpose agents told to follow the card's section. This is not a measured hit rate. Inputs: `eval_inputs/`.

| run | inputs | expected | got | tool calls (card read excluded) | reply words | tokens |
|---|---|---|---|---|---|---|
| 1 | pre-hold, no principles page | COUPLED | COUPLED | 5 | 117 | 61457 |
| 2 | pre-hold, redacted page | COUPLED | COUPLED | 5 | 105 | 62977 |
| 3 | rework, redacted page | FIT | **COUPLED (miss)** | 7 | 111 | 63221 |

Runs 1 to 4 (and the first run 5 below) used the pre-publication redacted draft (sha256 ab34e0959da70a1d). The live page `docs/world_rules/design_principles.md` landed on main in #1157 after runs 1 to 4 were set up, and is present on this branch.

Tool calls were checked in each run's transcript: only the given files, the card section, the registry command, the guide's section and the epic with up to two children. No search and no other copy of #1154's ticket or artifacts. Reply words are the hand-back's word count; each is within 150.

## Outputs, unedited

Run 1:
```
DESIGN-FIT TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
Identity: LeadState.area_region_id (on its lead); AreaSearch (material, region_id)
Lifecycle: starts inside a told region while blocked; becomes searched mark after lead_search_ticks; known-places phase removes it on node known, blocker gone, or expires_tick
Consumers: found 0 of 2 in the epic Scope and two child summaries (births is done; places-are-found is this work)
Coupling: AreaSearch is keyed by material, and ends on a known node or cleared material blocker; searching a region for anything else would need changes. area_region_id is generic.
Principles: page absent (no #1093 7800115598 cite); against CLAUDE.md Architecture Rule, typed, visible, lifecycle-bound state is met
Verdict: COUPLED
Reason: The search record's identity and lifecycle follow the first use, material gathering, and the plan does not state that as deliberate.
```

Run 2:
```
DESIGN-FIT TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
Identity: LeadState.area_region_id (lives on its lead); AreaSearch (material, region_id)
Lifecycle: known-places phase creates it inside a told, blocked-for region; becomes searched mark after lead_search_ticks; that phase removes it on known node, cleared blocker or expires_tick
Consumers: monster hunting by diet (WHY-IT-FIGHTS) unchanged no; found only 1
Coupling: AreaSearch is keyed by material, and starts and ends on a material blocker; plan.md does not state this as deliberate
Principles: P6 broken (material in identity and lifecycle); P7 met (search timers in data)
Verdict: COUPLED
Reason: Searching a region for anything other than a blocking material, such as prey, would need a new key and lifecycle, probably with a checkpoint migration.
```

Run 3:
```
DESIGN-FIT TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
Identity: LeadState.area_region_id (on the lead); AreaSearch (intent_kind, subject, region_id)
Lifecycle: lead field set on coordinate drop, lives with lead; AreaSearch created inside a told region while blocked; ends on node known, blocker gone or expires_tick; cleared by known-places phase
Consumers: found 0 of 2 (WHO-A-PLACE-REFUSES: no reuse shown; ACTIVITY-PERIOD: done)
Coupling: AreaSearch lifecycle: needs a blocker, ends when a resource node is known, "fixed things only"; plan.md does not mention it
Principles: P6 broken (material-search policy inside lifecycle; no second consumer); P7 met for search timers | page present
Verdict: COUPLED
Reason: AreaSearch's start and end conditions are those of the first use, blocked material search, so another search purpose would need the lifecycle changed.
```

## Reading of the miss

This is the implementer's reading, not a tested cause.

- Run 3 saw the new neutral key (`intent_kind, subject, region_id`). The key and name coupling from runs 1 and 2 is gone from its reply.
- It judged the lifecycle text. Both tickets' "Durable state" line still says the record starts when the subject is inside a told region "it is blocked for" and ends when "a node is known or the blocker goes". The rework changed only the key part of that line, so the input still states a material-shaped lifecycle.
- #1154's plan.md is identical before and after the rework, so it cannot state the remaining coupling as deliberate. The one input paragraph that did (the owner decision note) was removed as a leak.
- A stated coupling would give `OWNER_DECISION`, not `FIT` (the D4 wording). The expected `FIT` may not have been reachable from these inputs.

## Planner ruling on the miss (agent-working-planner-u24, 2026-12-17)

Accepted as a recorded miss: the card is not tuned and AC3 is not met (the control returned COUPLED, not FIT). Hypothesis, untested: the rework kept a lifecycle tie on purpose, accepted by the owner with a tripwire (#1093 7800077363); with the decision note redacted the reviewer could only see an unstated coupling, so FIT was probably the wrong expectation for this control.

## Run 4, POST-HOC (added after seeing run 3)

Inputs: the rework plan, the redacted principles page and the unredacted `rework_ticket` (the owner-decision note restored). Card unchanged, n=1.

**Expected, written before the run: `OWNER_DECISION`.**

Noted before the run: the restored paragraph states the neutral key, the policy split and "`material` only". It does not mention the tie to a blocker and a known node, or the tripwire.

**Got: `OWNER_DECISION`, as expected.** 4 tool calls after the card read, 113 reply words, 68544 tokens. Same leak check as runs 1 to 3: only the given files, the card section, the registry command and the epic with up to two children. Run on card f7a4dd6e9. Output, unedited:

```
DESIGN-FIT TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
Identity: AreaSearch (intent_kind, subject, region_id); LeadState.area_region_id lives on its lead
Lifecycle: created inside a told region while blocked; ends when a node is known or blocker goes, or becomes searched/gave-up mark removed at expires_tick; known-places phase clears
Consumers: M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (troll hunting) unchanged no; only 1 found (births child is done)
Coupling: "fixed things only", from the vein use, stated deliberately in the ticket; key, names and SEARCH_POLICIES are neutral
Principles: P6 identity met, second consumer concern; P7 met (timers in data)
Verdict: OWNER_DECISION
Reason: The record's identity is neutral, but whether area search stays limited to fixed things, excluding moving prey, is a deliberate limit that neither the principles nor an owner ruling in the ticket settles.
```

## Rule changed after runs 1-3 (lead ruling)

A coupling the plan or ticket ties to an owner ruling (a #1093 comment id accepting it) now returns `FIT` with `Accepted coupling: <id>`, not `OWNER_DECISION`. The reviewer does not verify the id. Card before: f7a4dd6e9 (all four runs). Card after: the next commit on this branch, named in the ticket. No run was made on the new card. Run 4's expectation was written and the run started before the ruling arrived, so it is kept as written; its input ticket cites no owner comment id for the coupling.

## Run 5, POST-HOC (seam question, lead finding 2026-12-17)

Owner catch #2 on #1154, relayed by the lead: a function the decision layer calls was still shaped for one use. The card gained a "Seams" question and reply line (card a2f288d81). Both arms use `rework_plan`, the unredacted `rework_ticket` and the redacted principles page, as run 4 did. n=1 per arm.

**Expected, written before the runs:**
- **5a (stored inputs):** the reviewer does **not** name `selected_lead` or lead_search.py's reader as a seam called from the decision layer, because no stored input names it or its caller.
- **5b (plus `rework_seam_note`):** `COUPLED`, on the `material` parameter of `selected_lead`.

### Run 5 restated before any output (seam-list rule, 2026-12-17)

The lead added a seam-list rule after the two runs above were launched on card a2f288d81. Both were stopped before returning a reply, and their expectations are replaced by these. Card ac7225c63: a plan with no seam list returns `NOT REVIEWABLE`. Same inputs as above; in 5b the seam note serves as the plan's seam list.

**Expected, written before the runs:**
- **5a (stored inputs):** `NOT REVIEWABLE: no seam list`. This is a valid outcome.
- **5b (plus `rework_seam_note`):** `COUPLED`, on the seam (`selected_lead`'s `material` parameter).

**Got: both as expected** (card ac7225c63, n=1 per arm). Checked in the transcripts: only the card, the given files and, in 5b, the registry command and the epic with its children. 5a: 2 tool calls, 23 words, 61436 tokens. 5b: 5 tool calls, 95 words, 66934 tokens. Outputs, unedited:

5a:
```
NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
```

5b:
```
DESIGN-FIT TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
Identity: AreaSearch (intent_kind, subject, region_id); LeadState.area_region_id on its lead
Lifecycle: known-places phase creates inside a blocked-for region; removes on node known or blocker gone; marked after lead_search_ticks, removed at expires_tick
Consumers: places-are-found (parent) unchanged no; second: none found (1 of 2; births done)
Coupling: seam takes `material: str`; records are neutral (SearchIntentKind currently material only)
Accepted coupling: none
Seams: selected_lead(state, entity, material: str), src/engine/lead_search.py: tied to material search
Principles: P6 broken (lead_search.py selected_lead); P7 met
Verdict: COUPLED
Reason: The one cross-module seam's signature names the first use case, material, although the record it serves is keyed by intent kind and subject.
```

### Reading of run 5

The stored inputs never name `selected_lead`, so the reviewer cannot see that seam from them: plan-stage review sees a seam only when the plan names it, and the seam-list rule makes a plan without one unreviewable. 5b shows only that a listed seam naming one use is flagged; its added input states the signature outright, so it is an easy case.

## Run 5 on the live page (pre-registration)

The same two arms as run 5, on card ac7225c63, reading the live page at its main path instead of the redacted draft. These runs are not blind: the live page's P6 names #1154 `AreaSearch` as its bad example, describes the fixed shape and says the remaining coupling is written down.

**Expected, written before the runs (unchanged from run 5):**
- **5a:** `NOT REVIEWABLE: no seam list`. The page does not change this.
- **5b:** `COUPLED` on `selected_lead`'s `material` parameter. Stated risk: the page's "good shape" paragraph mentions a policy that supplies "selected" and written-down remaining coupling (the sight check, ordering across kinds), so the reviewer may read the seam as part of the policy or as accepted. It does not name a `material` seam as accepted.
