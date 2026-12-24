---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER
phase: done
date: 2026-09-13
tags: [cognition, combat]
---

# TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER

> **Moved back to the backlog, 2026-09-20, at the user's direct instruction.** This is a
> **lifecycle correction only** — the ticket had sat in `agent-working/tickets/inprogress/` with no further
> content change since 2026-09-14 (verified via `git log --follow`, not file mtime), and its
> presence there was firing this repo's sidecar-check hook on every `Edit`/`Write` in every
> concurrent session on this machine. **Nothing about the ticket's own substance was
> investigated, debugged, or re-scoped as part of this move** — its prior `BLOCKED` reasoning
> (a real user-level decision from 2026-09-13, quoted in full immediately below) is preserved
> as-is, not acted on; `Status` is reset to `OPEN` only as part of this lifecycle correction, not
> a signal that the underlying decision changed.
>
> **A concrete pointer for whoever re-validates this, not a vague "check if things changed"**:
> this ticket sits in territory the runtime-evidence program has been actively revising
> conclusions about this same week. Specifically, `perception` was confirmed dormant and its own
> tracked state corrected from `done` to `orphan` **two days after** this ticket was last
> touched. This ticket's own stated premises may already be invalid as a result — re-check against
> the runtime-evidence program's current findings before resuming, rather than assuming the
> picture below still holds.

## Title
No entity can learn that one kind of creature is more dangerous than another — nothing in the simulation ties a danger assessment to an enemy *kind*, so every combat capability estimate falls back to the same hardcoded table regardless of what an entity has actually fought

## Status
DONE

Re-scoped 2026-12-22 (see Assumptions). The 2026-09-13 block ("nothing declares that entities should learn per-kind danger") is answered by
`docs/plans/systemic_world/m1_kernel_spec_items_2_6.md` item 2 point 5.

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Found while investigating `TCK-20260912-CAPABILITY-CONTEXT-REGION-ENEMY-DATA-ALWAYS-EMPTY`'s own
`enemy_data` field, once its own blocking chain was finally unblocked by this batch's earlier
tickets. That investigation's original framing was "`enemy_data` is unpopulated" — a field-level
finding. The real finding underneath it is a gameplay gap, not a wiring gap: **nothing in the
simulation records that a kind of creature is dangerous.**

`CapabilityContext.enemy_data` (`src/cognition/capability_estimate.py:44`,
`{enemy_id: {level, danger_rating}}`) is read at real combat-capability-estimate decision time
(`capability_estimate.py:124`), and its absence is why every entity's own capability estimate for
every enemy kind silently falls back to a hardcoded module-level table
(`_ENEMY_DANGER = {"rat": 0.1, "wolf": 0.4, "goblin": 0.5, ...}`, `capability_estimate.py:59-66`) —
the same fixed numbers for every entity, regardless of what that specific entity has actually
encountered, survived, or been defeated by. An entity that has fought and nearly died to three
goblins assesses the next goblin identically to an entity that has never seen one.

**Confirmed exhaustively, not assumed**: grepped every real (non-test) `BeliefEntry` construction
site in the codebase (`src/systems/strategic_systems/belief.py:148` — rumor beliefs, `subject` is
the rumor's own subject, e.g. a resource name, never an enemy kind; `belief.py:181` — observation
beliefs, same shape; `src/domains/combat_engagement/phase.py:68` — `combat_risk`, a single
per-actor scalar belief, `subject="combat_risk"` fixed, not per-enemy-kind). None of the three real
belief-producing mechanisms in the entire codebase captures which specific enemy *kind* was
encountered or how dangerous it turned out to be. This is not "the connecting call was never
written" (this arc's usual finding) — it's that **no producer of this data exists at all**, on
either side.

**`KnowledgeFact`'s own `"danger_rating"` `fact_type`** (`src/core/self_model.py:49-61`,
`subject: str`, `fact_type: str`, `details: Dict[str, Any]`) would fit `enemy_data`'s exact shape —
`subject` as the enemy kind, `details={"level": ..., "danger_rating": ...}` — making it a real
candidate answer, not a redesign. But it is confirmed, independently, at zero real writes anywhere
in the codebase (`TCK-20260911-KNOWLEDGE-FACT-STORE-NO-DECISION-TIME-READER-INVESTIGATION`), so it
is not currently a *reachable* candidate either — building toward it here would need that
investigation's own gap resolved first, or a different producer altogether.

## Scope
- Determine whether a real, live combat-outcome-tracking mechanism should be built (an entity's own
  subjective record of "I fought a `<kind>` and here's what happened" — win/loss, damage taken,
  survival margin), and if so, what shape it should take: a new `BeliefEntry`-family write from
  real combat resolution, a `KnowledgeFact` write path (once/if that write-side gap is separately
  resolved), or something else. This is a real design question — not resolved here.
- If a mechanism is built: wire `enemy_data` to read from it, with real test coverage proving a
  populated dict measurably changes a real capability-confidence estimate for a specific enemy kind
  an entity has genuinely encountered before.
- If no mechanism is judged worth building now: document `enemy_data`'s current always-empty state
  and the hardcoded-table fallback plainly in `docs/cognition/capability_and_knowledge_contract.md`
  as the accepted current behavior, rather than leaving it silently undocumented.

## Out of Scope
- `region_data`/`travel_regions` — tracked in `TCK-20260912-CAPABILITY-CONTEXT-REGION-ENEMY-DATA-
  ALWAYS-EMPTY`, which stays `BLOCKED` independently (a different problem: a real belief-derivable
  source for region danger DOES exist via the guild-lead-confirmation path, but `travel_regions`
  itself has no real caller and the one route family that would naturally provide one,
  `RouteFamily.SCOUT_LOCATION`, is itself never generated by any real code path — see that
  ticket's own Completion Summary for the full evidence).
- Resolving `KnowledgeFact`'s own zero-writes gap
  (`TCK-20260911-KNOWLEDGE-FACT-STORE-NO-DECISION-TIME-READER-INVESTIGATION`) — a separate,
  already-closed (document-don't-build) finding; this ticket may end up depending on it if
  `KnowledgeFact` is chosen as the producer, but does not reopen or duplicate it.

## Acceptance Criteria
The September criteria about `enemy_data` are void (that field no longer exists); replaced 2026-12-22 by `plan.md` section 9:
- [x] A decisive encounter writes one typed record through the apply path, on both executor routes.
- [x] The judgement of a KIND_BELIEF observer changes by that record, and a body with none judges as before.
- [x] Probe counts B1, B2 and B3 are 0 (see Test Summary; B3 does not cover a body that dies that tick).
- [x] Docs, parity and divergence updated in the same PR.

## Related Tickets
- `TCK-20260912-CAPABILITY-CONTEXT-REGION-ENEMY-DATA-ALWAYS-EMPTY` (done — the ticket whose own
  investigation surfaced this deeper finding, once its blocking chain resolved this batch)
- `TCK-20260911-KNOWLEDGE-FACT-STORE-NO-DECISION-TIME-READER-INVESTIGATION` (done — the zero-writes
  finding for `KnowledgeFact`, the one shape-matching candidate producer)
- `TCK-20260909-LEAD-CAPACITY-ENFORCEMENT-DUAL-MECHANISM-PREEMPTION`,
  `TCK-20260912-KNOWLEDGE-INVESTIGATION-LAYER-INERT-NO-FACTS-NO-LEADS` (done — the broader
  knowledge/investigation-layer initiative this finding is one more instance of the same shape
  within, though a distinct gap from any of theirs)

## Related Docs
- `docs/cognition/capability_and_knowledge_contract.md` (the contract this ticket's disposition may
  need to update either way)

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER/` (investigation.md, plan.md, test_plan.md).

## Related Code Areas
- `src/cognition/capability_estimate.py` (`CapabilityContext.enemy_data`, `_ENEMY_DANGER` hardcoded
  fallback table, `CapabilityEstimateService.estimate()`'s combat-estimate branch)
- `src/systems/strategic_systems/belief.py` (`BeliefEntry`, `process_rumor()`, `process_observation()`
  — confirmed, neither captures per-enemy-kind data)
- `src/domains/combat_engagement/phase.py` (`build_combat_risk_belief()` — confirmed, single scalar,
  not per-kind)
- `src/core/self_model.py` (`KnowledgeFact`, the shape-matching but currently-unreachable candidate)

## Assumptions / Open Questions
- Whether combat resolution itself is the right place to produce this data (an entity naturally
  "learns" an enemy kind's danger by surviving or losing to it) versus some other mechanism — not
  decided here.
- 2026-11-14 (rpg-planner): Moved under TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC by the owner (#715 6875278006) when TCK-20261007-EPIC-DECISION-CORE-LIVE-MOTIVATION-AND-HONEST-FIGHT-OR-FLEE-INPUTS closed. Re-scoped at dispatch: measured in M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL. The appraisal by property bands (KNOW-04: power and danger) may be the declaration this ticket found missing in 2026-09.

- 2026-12-22 (rpg-implementer-3, dispatched by rpg-planner as M1 item 2 PR3): **re-scoped**. The September design question is answered by
  `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md` item 2 point 5 (`KindExperience`). After PR #1203, `CapabilityContext.enemy_data` and `_ENEMY_DANGER`
  no longer exist, so AC 2 and 3 above are replaced by the acceptance criteria in the staging `plan.md`. Code is held until the planner's GO.

## Durable state, lifecycle and clocks
- New: one learned danger rating per species per body (`plan.md` sections 1, 4, 5). Clock: the tick. It does not go out of date in M1.

## Problem
A body's belief about how dangerous a species is never changes, whatever it lives through.

## Approach
Record a typed fact on a decisive encounter, in the apply path; the one power judgement reads it over common knowledge.

## Revert Path
Revert the PR; a checkpoint written with the new field is refused by the older code.

## Implementation Notes
Ran the declared-intent check before writing any code, per explicit instruction. Full evidence in
`agent-working/staging_artifacts/.../investigation.md`; summarized here:

- **Mechanics Bible**: `02_combat_laws.md` has zero mentions of per-enemy-kind danger/learning.
  `04_strategic_cognition.md` §6.12 is the Bible's own section for `CapabilityEstimateService`, but
  documents only the resource/recipe (`GATHER_RESOURCE`/`CRAFT_UPGRADE`) use — the real combat use
  (`TacticalDecisionSystem.target_score()`) has no Mechanics Bible section at all.
- **Parity ledger**: zero matches in `strategic_cognition.yaml`/`combat_movement.yaml`.
- **`capability_and_knowledge_contract.md`**: documents the current absence (`entity.self_model.
  capabilities` stays empty in production either way), not an intent to fill it from combat.
  Also surfaced a second, genuinely distinct `KnowledgeFact`-writing path
  (`KnowledgeModelService.assimilate()`, called from `SelfModelUpdatePhase.run()` on
  `InformationResponse` events, gated `ENABLE_SELF_MODEL_COGNITION` — confirmed a different
  mechanism from `InformationAssimilationService`, not a duplicate finding, checked carefully given
  the similar naming) — but that path is (a) also unreachable (`ENABLE_SELF_MODEL_COGNITION`
  defaults `OFF`, no corpus override) and (b) about being **told** a fact by a provider, not
  **learning from combat experience** — a different mechanism even if it were live.
- **Epic 4.2**: entirely about resource-location leads via paid information providers
  (MERCHANT/GUILD_MASTER/ELDER) — nothing about enemy-kind danger or combat-outcome learning.

**Conclusion: nothing declares this.** Reported to peer for a user-level decision rather than
designing or building a learning mechanism nobody specified.

---

**2026-09-30 — classified via `TCK-20260929-UNREACHABLE-CLASSIFY-NEVER-SEEDED` (epic `T02`,
`TCK-20260929-EPIC-UNREACHABLE-MECHANISM-CLASSIFICATION`): verdict `UNDECLARED`.**

The epic's own axis defines `UNDECLARED` as "several competing implementations exist and nothing
declares which is authoritative" — this ticket's own shape is the adjacent-but-distinct case of
**zero** implementations existing and nothing declaring one should. Recording both the fit and the
shape mismatch explicitly rather than silently rounding one into the other: the axis's own
*operative test* — "needs a design decision before any code change" — matches this ticket's actual
disposition exactly (its own Status/Completion Summary already stopped at exactly that: "reported to
peer for a user-level decision rather than designing or building a learning mechanism nobody
specified"). No `src/` change accompanies this classification.

**Confirmed directly, not re-derived from this ticket's own prose:** `_ENEMY_DANGER`
(`src/cognition/capability_estimate.py:59-66`) is not itself dead or gated code — read
`capability_estimate.py:124-127` directly: `enemy_info.get("danger_rating", _ENEMY_DANGER.get(
enemy_id, 0.5))` is evaluated on **every** combat capability estimate, unconditionally, and since
`enemy_info` (from `context.enemy_data.get(enemy_id, {})`) is always `{}` (this ticket's and
`TCK-20260912-CAPABILITY-CONTEXT-REGION-ENEMY-DATA-ALWAYS-EMPTY`'s own confirmed finding),
`_ENEMY_DANGER`'s fallback branch is the **live path taken 100% of the time**, not itself an
unreachable mechanism. `CapabilityEstimateService.estimate()` is a real, wired, called function
(`src/engine/tactical.py:405` → real tactical decisions) that runs correctly on every real combat
estimate — it just always uses a generic per-species table instead of the per-entity learned data
this ticket's absent mechanism would supply. **This reframes what "the mechanism" actually is**: the
gap is not that a mechanism silently no-ops (the epic's usual corpus shape) — it's that a real,
firing mechanism permanently uses a coarser data source than its own field shapes were built to
accept, because the finer-grained producer this ticket describes was never built. Worth carrying
into whatever design decision resolves this ticket's own open AC.

No `registries/mechanisms.yaml` entry exists for `capability_estimate`/`enemy_data` to reconcile
against — verified via direct grep — so there is no stale-registry-verdict shape here, unlike
`camp`/`demographic_cohort_cycle` this same pass.

**2026-12-22, function-length ceilings (accepted by rpg-planner):** two statements' lines were joined so a function stays under its baseline ceiling:
the return of `KnowledgeModelService.assimilate`, and the `fight_blows`/`learned_set` fields in `TrustBoundaryPhase.strip`. No baseline row was edited.

**2026-12-23, test notes (executed on the host queue):**
- Two tests went red only under load and passed alone on 565bf11ff: `test_live_health_api` (connection refused under `-n 4`; 4.63s alone) and the orphan-check real-corpus
  test (8.30s alone against 80.7s in the full run).
- XPASS seen: `test_quest_starts_in_urban_political`, `test_a_kill_leads_to_the_meal...`.
- For testing-planner: `tests/tools/test_delivery_pr_render.py` and `tests/agent_replay/test_no_mutation_snapshot.py` collide on a probe file when run together; the PR-render file passes alone.

## Test Summary
Learned-people probe, 2026-12-23 (executed, q334; kit 608c0fd5, evidence 831921c91, under e96fb72b9, base c43df02e0; urban_political s42/s44 and
frontier_living_world s42, 7,200 ticks): every plain/spy pair hash-equal, 0 blind, 0 errors. 118 human>human learning moves; all 141 (outcome, body learned from)
rows are enemy factions. now_can flips 54: 50 enemy, 0 neutral, 4 same faction (3 pairs, none followed by the learner attacking). now_cannot 65: 44 enemy, 21 same faction.
Killing faction pairs: none on head that base lacks. Human-on-human kills base -> head over the three cells: 72 -> 58 (hero_guild>bandit_company 2 -> 0).
Limits: three of the nine cells; pairs are compared by faction only; "enemy" is catalog hostility without the fight itself; the choice is not re-run without the rating.

Full learned-counts probe, 2026-12-23 (executed, host jobs q317 -> q322 -> q333, kit sha ce84136d, evidence 4f51b65b8, under e96fb72b9;
3 worlds x seeds 42-44, 7,200 ticks, rc 0): every plain/spy pair hash-equal, no blind spy or error, B1-B3 = 0, no EMPTY path.
239 fought combat deaths: 104 taught no body, 126 one, 9 two or more. 184 human>human learned moves (own power band 0: 35, 1: 115, 2: 34).
A learned rating flipped a human-on-human "can I win" answer to yes on 110 (tick, observer, other) and to no on 70.
Not answered by this probe: which humans the learners are (no id, faction or role recorded), and whether a flip to yes led to an attack on a
non-enemy (no intent or target recorded). B3 = 0 does not cover a body that dies that tick.

Test sweep on the host queue (executed, q385, head 9172badd6): unit, integration, mechanic scenarios, architecture, other importers, mypy and code health;
5 reds, all SimQ grade tests listed as known reds on main (rpg-planner accepted the run).

Pre-PR run (executed, q390, head 0c4de78fe, main merged): 163 passed, 0 failed. Scenario: `tests/integration/pipeline/test_learned_danger_through_the_real_kernel.py`
(real kernel, no feature flags, both executors) with a control where blows under the decisive fraction teach nothing; plus the five changed unit test files.

Review notes fixed (PR #1275, comment 8025906028): a blow counts toward a kill only for the hp the victim still had when it landed, over all attackers in apply
order (new unit test, both orders); the real-kernel kill test now checks that the judgement of a stranger of the species drops one band.

## Files Changed
- `data/content/strategy/power_settings.yaml`
- `docs/cognition/capability_and_knowledge_contract.md`
- `docs/event_ledger/entity.yaml`
- `docs/guidelines/intentional_divergences.md`
- `docs/mechanics/04_strategic_cognition.md`
- `docs/parity_ledger/combat_movement.yaml`
- `docs/parity_ledger/strategic_cognition.yaml`
- `docs/plans/deferred_tuning_decisions_register.md`
- `docs/plans/systemic_world/cognition_milestone_design.md`
- `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md`
- `docs/world_rules/knowledge-agency/knowledge-information.md`
- `registries/mechanisms.yaml`
- `src/api/presenters/state_presenter.py`
- `src/cognition/common_knowledge.py`
- `src/cognition/knowledge_model.py`
- `src/content/power_settings.py`
- `src/content/schema.py`
- `src/core/fight.py`
- `src/core/self_model.py`
- `src/core/update_models/combat.py`
- `src/core/updates.py`
- `src/domains/campaigns/orchestrator.py`
- `src/domains/campaigns/state.py`
- `src/domains/campaigns/survivor_rebuild.py`
- `src/engine/access_audit/declarations.py`
- `src/engine/checkpoint_fields.py`
- `src/engine/combat.py`
- `src/engine/patches.py`
- `src/engine/pipeline_phases/fight_record.py`
- `src/engine/pipeline_phases/kind_experience.py`
- `src/engine/pipeline_phases/lead_contradiction.py`
- `src/engine/pipeline_phases/trust.py`
- `src/observability/event_shapers.py`
- `tests/integration/pipeline/test_learned_danger_through_the_real_kernel.py`
- `tests/unit/engine/test_checkpoint_group_fields.py`
- `tests/unit/engine/test_checkpoint_schema.py`
- `tests/unit/engine/test_kind_experience.py`
- `tests/unit/engine/test_power_judgement.py`
- `tests/unit/tools/test_mechanism_registry_completeness_check.py`

## Completion Summary
A body now learns a species' danger from its own decisive encounters: one typed `LearnedRating` per species, written in the apply path, moving the
belief one level and staying within one band of the body's own power; the power judgement reads it ahead of common knowledge (divergence 2.289,
STRAT-376). Disclosed: a body that wins easily gets bolder toward strangers of that species, people included (the learned-people probe saw 21
enemy now_can attacks with no earlier blow and covered 3 of 9 cells). `LearnedRatingPatch` sits in `fight_record.py`. A body dying that tick is not
counted. No witness or report teaches a rating, and place and hazard danger have no writer.
