---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Title
Milestone 1, kinds by properties: the §12.3 items, the two gate probes and the record

## Status
DONE

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1 and its §12.5 done criteria and freeze rule (owner, 2026-10-23, #715 6356123802).

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
Child tickets, one per §12.5 in-scope item, plus the gate probes and the record:
- TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL
- TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261109-M1-WHO-A-PLACE-REFUSES
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE (name-check probe only since 2026-11-15)
- TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS (content-alone probe, split from the line above 2026-11-15; HELD until rpg-planner says the retirements allow green)
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

Also in milestone 1's scope, and tracked by their own tickets: the repairs that close a v1 disclosure row (§12.5). Under the owner's ruling #715 6731822583, the TOWN-RETURN and ESC-SWITCH precedence sites get unit precedence-grid rows only, with a behaviour step only if a count shows a defect. FLEE-LINE stays a full fix.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.
- Moved in from the closed decision-core epic (TCK-20261007-EPIC-DECISION-CORE-LIVE-MOTIVATION-AND-HONEST-FIGHT-OR-FLEE-INPUTS), owner #715 6875278006, re-scoped at dispatch:
  - TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE: reads species and occupation, not role. Its role-based drive defaults are dropped (owner). Sequenced with M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD and M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS.
  - TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER and TCK-20260915-COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH: measured in M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL.
- The de-hero inventory (closed epic TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY, DUPLICATE, owner #715 6875278006) is carried by M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES's inventory step.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).
- The free-meal removal (decision 73): its own step before the items (§12.5).

## Acceptance Criteria
- Every child is closed, or moved out by owner ruling, and the record ticket's done items hold (§12.5).
- PERFORMANCE is a first-class non-functional requirement (owner #715 6968328816, 2026-11-18):
  - REGRESSION RULE, for every M1 PR: a significant performance regression the PR introduces is investigated, then either explicitly accepted by the owner or fixed before merge. It is never auto-deferred to a backlog ticket. The PR review checks a before/after cost read of the changed phases whenever the PR changes a per-tick or per-entity path. A regression is significant against perf-planner's quiet-host baseline, once that exists.
  - PERF BUDGETS: the two M1 items that replace measured hot reads each carry a perf budget plus a before/after profile in their own acceptance. TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY replaces nearest_town_tile. PERC-02b, the perceived_neighbours migration under TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS, replaces the nearby_entities reads. The budget numbers wait for perf-planner's quiet-host baseline; no quantitative target is set before it.
  - Temporal scaling (TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS) is a separate question from execution cost per tick.

## Related Tickets
- TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL
- TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261109-M1-WHO-A-PLACE-REFUSES
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE (name-check probe only since 2026-11-15)
- TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS (content-alone probe, split from the line above 2026-11-15; HELD until rpg-planner says the retirements allow green)
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE
- TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE (moved in, #715 6875278006)
- TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER (moved in, #715 6875278006)
- TCK-20260915-COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH (moved in, #715 6875278006)
- TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY (closed DUPLICATE into this epic, #715 6875278006)

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
See the child tickets.

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
- 2026-12-17, CHILD STATUS (rpg-planner; read against main 3699fa408; supersedes the 12-06 block below). Owner pace ruling #1093 7799439206: deliver M1 fast, repair later.
  - **Pace rule:** a new defect is M1 HARD only if it breaks an M1 done item; everything else is filed for after M1.
  - **Record gate:** every gate cell GREEN on the record commit EXCEPT cell 3 (urban s42 1000t), a disclosed known exception until town defence (7799439206 (a)). The 143 band reds are re-anchored after M1 and are not an M1 gate (7774351085).
  - **CRITICAL PATH (front of the rpg queue):**
    - (1) S3 #1154 merge, then R3a.
    - (2) Item 2, then item 7's code step.
    - (3) Item 6 stages: lane B starts the step-1 inventory 12-17.
    - (4) Item 8 stages on ubuntu.
    - Then Phase 3 measurement, the record and disclosure.
  - Item 1: DONE (#946, #949, #952, #965).
  - Item 2, coarse bands and the appraisal: NOT STARTED. The power-seam order was asked of rpg-designer 12-17; dispatch when S3 merges. It carries NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER and COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH.
  - Item 3: DONE (#1046).
  - Item 4: S0 #1048, S1 #1081, S2a #1087 and S2b #1098 merged. S3 (the last slice) is #1154: review fixes rechecked, merge ask after CI. The region-search follow-ups are filed for after M1 (TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS).
  - Item 5: DONE (#1123).
  - Item 6: STARTED 12-17. The step-1 inventory (name branches plus HERO grants, 3 categories, proposed R1-R3) is with lane B, read-only. The rule text from rpg-designer is asked; then the stages.
  - Item 7: INPROGRESS (investigation parked); the code step follows item 2.
  - Item 8: 8a0 #1141 and 8c #1146 merged. 8a, 8b, 8d, 8e and R3a are open on ubuntu; R3a runs after S3 merges. The fence lifted when #1153 merged.
  - Item 9: DONE (#1019).
  - Item 10: MOVED OUT of M1 (7799439206 (c)), with a disclosure line in item 12.
  - Name-check probe: DONE (b6ac7dabb). Content-alone probe: HELD for the record commit.
  - Item 12, record and disclosure: OPEN. The disclosure lines so far are cell 3 (a), item 10 (c), drive profiles (d), and the S3 limits (2.275).
  - Drive profiles (TCK-20261007-...): MOVED OUT of M1 (7799439206 (d)). No M1 done item reads them. If the item 6 inventory finds a name branch that can only retire through them, the smallest scope goes back to the owner via the lead.
  - M1 HARD: held move, mode overwritten, DONE #1151. Held move with no target, DONE #1153.
  - TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK: ruling pending a content check (lane B, 12-17). It is M1 HARD only if a species the mid-run spawners can name has no sense profile, or a gate log shows the error; otherwise it is after M1.
  - Backlog triage of todos happens at M1 close (7799439206 (e)).
- 2026-12-06, CHILD STATUS (rpg-planner; owner R2, #1045 7451903965; read against main 096cd7414). Done tickets are in done/ with Status DONE and a completion summary (inspected):
  - Item 1, kind=species and occupation (TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD): DONE. Steps 2-5 are #946, #949, #952, #965; in done/ since 4af5ef2a3.
  - Item 2, coarse property bands and the appraisal: NOT STARTED. Waits for the power-seam order (designer at dispatch). It carries the two moved-in measures, TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER and TCK-20260915-COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH.
  - Item 3, honest perception: DONE, closed by its children 02a and 02b in #1046 (291c369c7).
  - Item 4, places from perception and memory: STARTED. Slice 0 (home range and home position, nothing reads it yet) is #1048 (6133b802d). Slices 1+ are next at the front of the rpg queue once #1068-#1071 land (owner R3, 7451903965).
  - Item 5, activity period and hazard tolerance: NOT STARTED.
  - Item 6, retire role/kind/faction name branches: NOT STARTED as its own stages. R1 waits for item 4's range readers; the step-4 rulings (11-17) are recorded in its notes.
  - Item 7, each monster kind declares why it fights: STARTED (INPROGRESS). The rule text is accepted and its docs are merged; owner answers are in 7332882672. The code step comes after item 2's power seam.
  - Item 8, the hero is work and the guild is membership: STARTED (answers only). The owner answered Q1-Q6 at 7332882672; no code yet.
  - Item 9, basic wild births: DONE, #1019; in done/ since 6331ff211.
  - Item 10, who a place refuses: BLOCKED on per-subject records (owner #715 6356123802). It is out of the M1 done list until those exist.
  - Name-check probe: DONE (b6ac7dabb). Content-alone probe (TCK-20261115-...): HELD. It is the milestone's done-proof and runs on the M1 record commit.
  - Item 12, the record and disclosure: OPEN. Disclosure lines are collected as items land.
    - Item 6 R1 (option C, only if the owner picks it): no body keeps to a home range in M1; `home_range` is declared and unread as a bound; the leash code is unused (divergence 2.276).
  - Drive profiles (TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE): NOT STARTED. An owner question comes first: scope item 1 is stale.
- 2026-12-01, DISPATCH QUEUE (rpg-planner; was only in messages and the board): after the act-proposal strip (#1044): the XP-refill fix (own short branch, owner #715 7300561524), then item 4 slice 0 (home range and home position; own S9, G1 hash read), item 4 slices 1+, the calendar (stage 1), item 5, item 6 R1 (not before item 4's range readers), the extinction line (tooling, before the record freeze), drive profiles (owner question first: its scope item 1 is stale and rule (b) reads role, against "role-based defaults dropped"), item 2 with the one power seam (rpg-designer 4938f97b, e976c259; owner #715 7305832579; the self-rating scale mismatch is fixed with it, 7306064882; the P3 eviction ticket TCK-20261201-A-NEWLY-LEARNED-OPPONENT-MODEL-... belongs with its salience), item 7 (rule text accepted, merged docs; code step after item 2's seam), item 6 R2/R3, item 8 (owner questions Q1-Q7 asked after the strip). Order between the judge_power seam ticket and item 2: named by the designer at dispatch. Nothing here is a dispatch yes; each step keeps its own.
- 2026-12-01, STANDING RULE CHECK: each S10 and merge recommendation walks these standing rules (hunger rows for every food-touching PR, clock line, settings-in-data, bar-design, perf read): #1044 was held because the hunger rows were missed.
- 2026-11-21: the owner named Milestone 1 **systemic_foundation** (#715 7064089876). Write "systemic_foundation (M1)" in tickets, PRs, #715 records and handovers. The gate baseline label stays `M1` until the milestone ends. roadmap.md §12.3 item 1 and the §12.5 heading carry the name (rpg-planner).
- 2026-11-16 (rpg-planner): M1-base RECORDED at 9c398a068 (#715 6912633288); gate reference re-baselined to v2 from main run 43895014837 (memo row 97; owner 6920465555, 6920528237). Item order on u24 (rpg-designer, under the M1 pace rules, owner 6912138476): kind=species (dispatched, owner 6920334481; step 2 proven neutral, owner GO 6921470279) → coarse bands and the appraisal → honest perception defaults → places from perception and memory → activity period (A' folded in) → hero-as-work. Name-branch retirement in stages: camp tether after places, faction hostility after ubuntu's why-it-fights, hero role after hero-as-work. Ubuntu lane (owner 6916732562): N10, births (code after kind=species step 2 is on main, species read only through species_of()), why-it-fights after kind=species.
None yet.

- 2026-11-17, MEASUREMENT PLAN (owner rulings on #715): 6936783692 (3 batches) and 6936842047 (5 domain runs) are superseded by 6936893143 (3 PHASES).
  - Phase 1: implement every item; each PR merges on CI + the hard checks + its own job. The extinction line + liveness are read on the host at each domain boundary (6937306315; S9 scope 6937352120).
  - Phase 2: RPG-first lifts.
  - Phase 3: each boundary is measured against the previous one (3x5x5000), then the strict M1 record + the content-alone probe.
  - Slow corpus grade pins: rule (a), 6941107808.
- PHASE 1 BOUNDARY LIST. Rules: a boundary is recorded before every domain switch; no ping-pong; neutral steps are their own segments; docs-, ticket- and registry-only PRs ride the open segment.
  - B0 = bb26e4e5f: main at the start of Phase 1, after #948.
  - B1 = efba7d95c: #949, kind=species step 3, a NEUTRAL segment B0→B1 (K4 IDENTICAL).
  - Open segment after B1: none yet. #950 (doc-only) rides it.

- 2026-11-18, OWNER #715 6971915608:
  - CLOCK REVIEW LINE for every M1 PR, starting now (wording by rpg-designer):
    > **Clock rule (M1 review line, until docs/engine/time_semantics.md lands).** Every read of time names its clock. Domain-time meaning (calendar dates and conversions, day vs night, time of day, ages, and biological or social durations such as gestation, maturity, hunger or sleep) is read ONLY through the authoritative calendar helpers (`src/core/calendar`: is_night, the day bands, the tick-per-day constants). No raw `world_time` arithmetic or copied constants outside them. Explicitly tick-based operations stay valid when their unit and intent are stated where they're used: cadences (`tick % cadence`), keyed draws, cooldowns, windows and timeouts counted in kernel ticks, all on the absolute kernel tick (`state.tick`), never on `world_time` or a wrapped or derived time. A reviewer flags: a domain-time meaning computed from raw ticks or `world_time`; a tick-based rule whose unit isn't named; and two readers of the same meaning using different clocks. This isn't a ban on tick arithmetic, only on competing readings of time.
  - BOUNDARY PERF: the run-1 / Phase 1 boundary read (15 plain runs) also reports wall time and peak RSS per cell against the previous boundary: same config, sequential, pinned, report-only. Flag a median move larger than that boundary's own run-to-run spread. No new runs.
  - 2026-11-19, OWNER #715 6997605774, a BAR-DESIGN RULE (standing, every M1 measurement):
    - Every pre-set check (rule (a) predictions, HARD bars, non-vacuous floors) states its event's EXPECTED PERIOD, in ticks and in calendar time at 2400 ticks/day.
    - It confirms that the run window covers several periods.
    - If the window doesn't cover them, the check is declared UNTESTABLE IN THAT WINDOW. It is never read as a pass.
    - This is rpg-designer's lesson from the births 2000t S9.
    - Companion: the tick-constant inventory (TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS scope 7).
    - A long-run checkpoint read was NOT approved.
  - 2026-11-19, OWNER (relayed by lead-planner-u24), a SETTINGS-IN-DATA RULE (standing, every M1 plan and review). The owner's words: "you should have the instinct that the other similar settings or configurations should stay under data files".
    - NEW: any new numeric tuning value in src (timers, rates, thresholds, prices, radii) goes to data/, validated at load, unless the plan states why it is a code invariant and not a setting. Reviewers (planner review comment; the lead's S10 diff review) flag every new tuning literal in src.
    - EXISTING: these are listed by the temporal audit (scope 7) and moved in stages under TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE's conditions: the same values first, a hash-equal proof, the loaded values in the run identity, and a source-scan guard. A value change is always a separate behaviour step.
  - 2026-11-19, OWNER HUNGER RULE (rpg-designer's rescoped bars, #715 6999218200 and the following lead comment): individual starvation is OK; a population must not collapse from hunger. Fed-to-dead takes about 2.9-3.3 days, so collapse is UNTESTABLE in a 5000t window.
    - #781 (D73): P0-P3 in full at W = 24,000t (on its ticket).
    - EVERY OTHER FOOD-TOUCHING PR (N10-like, births, hunting, needs, diet, services): the per-in-world-day rows plus the early-warning crossing rows at 5000t.
      - The per-day rows are: starvation deaths / hunger-bearing living; starving-line (95) crossings; weakened (>= 85) body-days; the 10% one-day flag.
      - An UNRESOLVED crossing (reaches 95 and never eats) that the base doesn't match is a FINDING before merge.
    - PER-CHECKPOINT W READ, part of the Phase 1 boundary-read spec:
      - Cells: 3 worlds, s42, W = 24,000t, plain twin. Base = the previous checkpoint head, built fresh the first time. 7 cells the first time, 4 after.
      - Escalation to seeds 43/44 on a flag or a near-line.
      - It needs a NEW starvation/population spy kit, approved at a sha and with positive controls, before the first checkpoint.
      - The first W read is at the next recorded boundary, with the previous boundary's head as base (named after the boundary reconcile).
  - 2026-11-19, THE INTELLIGENCE.PY PACKAGE (owner via lead-planner-u24). Open tickets that name src/systems/strategic_systems/intelligence.py are worked as ONE planned package, not meeting conflicts one at a time as F1 did. This is a DRAFT order: the grouping comes from ticket titles and Related Code Areas (inspected), and each ticket's place is confirmed at dispatch against the post-split file map. One lane holds intelligence.py at a time, and each PR rebases onto the last.
    - K0: TCK-20261117-SPLIT-INTELLIGENCE-PY-BELOW-ITS-LINE-CEILINGS, Group 1 (the blocker lifecycle). Hash-equal, no behaviour change.
    - K1: F1, TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK (rpg-stalemate-nav, rebased onto K0). Then F2, TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON (P1, relabelled from P0 by the owner, #715 7003889137), stacked on F1. Each is its own behaviour segment.
    - K2, blocker lifecycle (lives in the Group 1 module after K0): TCK-20261117-A-NAVIGATION-FAILURE-REASON-IS-NEVER-CLEARED-AND-KEEPS-FEEDING-BLOCKER-INFERENCE; TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER; TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH; TCK-20261101-A-CONGESTION-BLOCKER-RESOLUTION-SENDS-A-SUBJECT-TO-THE-TOWN-CENTRE; TCK-20261117-EVALUATE-ALL-STRATEGIC-INTENTS-IS-DEAD-CODE-THAT-SKIPS-THE-SUSPENSION-EXPIRY.
    - K3, project lifecycle: TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH; TCK-20261021-A-READMITTED-NEED-RESUMES-ITS-LIVE-PROJECT; TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS; TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS; TCK-20261031-DEATH-CLOSES-NO-PROJECT.
    - K4, food and hunger (after #781, under the hunger rule): TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT; TCK-20261103-TWO-UNOWNED-V3-STARVATIONS-APPEARED-ON-MAIN-WITH-THE-RETREAT-FIX; TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER; TCK-20261020-PARKED-HUNGER-SAFE-ROUTE-STEP-AFTER-V1; TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED.
    - K5, movement and places: TCK-20261115-THE-GO-TO-TOWN-STEP-RESETS-THE-WALK-TARGET-ON-A-TOWN-TILE; TCK-20261101-A-LODGER-DECISION-PATH-AUDIT; TCK-20260914-REGION-DANGER-SEEN-TWO-DEAD-PRECONDITIONS.
    - Outside the package: TCK-20261101-FUSED-STRATEGIC-PASS-RESTRUCTURE (re-read after K0; later split groups may supersede it); the next-generation-engine epic and spec; TCK-20260920-VALUE-DIFFERENTIAL-VERIFICATION-INSTRUMENT-GAP.
    - PR sharing: only no-behaviour tickets ride (dead code, audits, ticket notes), and only when the ride-along rule allows. Each behaviour change is its own PR and measurement segment, with rpg-designer's bars set before data.
  - EVIDENCE LABELS in every S9 packet: inspected / executable / executed / validated. Kit preflight: TCK-20261118-A-DIAGNOSTIC-KIT-PREFLIGHT-CHECKS-EACH-KIT-ON-BOTH-FROZEN-TREES-BEFORE-ITS-RUN.

## Test Summary
No test run by this close. The one run cited is the content-alone probe in CI run 51783980390.

## Files Changed
docs/plans/systemic_world/m1_disclosure.md, docs/plans/systemic_world/roadmap.md, ticket files.

## Completion Summary
Milestone 1 closed 2026-12-25 by the owner (#1093 8066747749) on record commit e5ba1823ee29baf9bee12a31e16d0d753d82d4c0; rpg-planner signed the disclosure rows (#1389, 8066391850). The acceptance criteria are not all met. What is not met, not measured or still open is disclosed in docs/plans/systemic_world/m1_disclosure.md and accepted by the owner; it is not claimed as met. Open child tickets stay open and are not moved.
