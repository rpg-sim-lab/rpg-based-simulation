---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-07"
---

> Copied verbatim from rpg-designer's draft v7 (main checkout .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v7.md, sha256 f850b94bf1f2b8baa41b89ab68ec66aebcb2baa2a48eece970c9cca61e4cca6b) by rpg-planner on 2026-12-07. Owner answers: #1045 7471998475, 7472032053, 7472081222. Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202 (blocker 2 resolved; blocker 1 resolved except the registry-test coverage, which is carried as acceptance conditions on the C0 ticket). Milestone placement: roadmap §12.3. Edit only through a new reviewed version.

# Cognition milestone: design draft from brief §4.B (B1-B7), v7

v7 is a narrow fix of v6 (0c03ece8, kept unchanged) for the reviewer's re-check of v6's two blockers (both PARTLY; rpg-planner's latest #1045 comment). Only §15.1 and §15.2 changed, plus the matching sub-id numbers and LeadKind wording in the body. The map is §17. No owner-answered item changes.

v6 adds §15-§16 and edits the body to match. It answers the independent architecture review of v5 (/mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md, sha f915cd04; #1045 7472263969, verdict NEEDS_CHANGES). v1 to v5 are kept unchanged (v5 79e0b246). v5 itself answered the independent spec review of v4 (/mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md, sha 6796b1c8; #1045 7472119320) and two lead notes relayed by rpg-planner. v1 to v4 are kept unchanged (v4 e6ec958a). The finding → change map is §14.

**v6 changes touching owner answers:** none in direction. Q4.1 layer (b), "a strong orc looks different", is now read from a declared visible `physique_band` set at build (15.9), not from the body's rolled attributes. That is the owner's intent made KNOW-02-safe. Every new behaviour ships behind its own default-OFF flag (15.6). The ambition → directive hop is dropped (15.4); it wasn't an owner answer.

**v5 changes touching owner answers (unchanged in v6):**
- **The 12 types (Q1.3, plus survive and hunt):** the set is unchanged. Two eligibility details changed:
  - hunt now also requires a diet that includes meat, so a plant-eater can't hold it;
  - kin requires a reproduction profile or a group.
  Both follow Q1.1's "kind-natural" intent; neither changes which kinds the owner's examples name.
- **Vectors (Q1.2):** the substance is unchanged. v4's "strength" weight factor is renamed "intensity" (to avoid a clash with the strength ambition) and given a range and initial value. HELD ambitions count toward the 4. A zero-vector rule is added.
- **The three information layers (Q4.1):** unchanged in kind and order. v5 puts them on one power scale, defines layer (c)'s estimator as the existing OpponentModel, and gives values.
- **Drive data (lead's direction, a data change, not an owner answer):** new drive keys strength, mastery and standing with levels per profile. Every existing key is mapped in data (aggression → none).

**Evidence: INSPECTED.**
- Code facts are from origin/main 40f51a393 (v4/v5 additions also read: pressure_resolver.py, body_models.yaml, enums.py Domain, lifecycle.py death path, cognition_profiles.yaml, drive_profiles.yaml, species.yaml, combat_engagement power.py and schema.py, and the TCK-20261122 power-seam ticket), read with git show / git grep, by me and by three read-only search agents.
- I re-checked the key "no writer / no reader" claims myself: AmbitionProfile, directives in src/ai, CommittedIntention(, and attribute/aptitude writers.
- Nothing was run. Line numbers are on 40f51a393.

B1-B5 are full designs. B6 and B7 give the rule and the measure definitions only: their values wait for the A3 trials and the A2 baseline, and I don't fill them early.

---

## 0. Where we are, in one table

| Layer | State on main | Where |
|---|---|---|
| Ambition | `AmbitionProfile(strategic_value_targets)`: no writer, no reader | core/cognition.py:389-395 |
| Values | `ValuePreferenceProfile` deleted; MotivationModel has no values | cognition.py:367-370 |
| Directives | Written: group objective (live), avenge on in-group attack (rare). **No goal scorer reads them** | groups.py:245-273, appraisal.py:400-449 |
| Goal choice | Utility argmax over 14 goal kinds; ties go to the earlier name; floor 20 + needs a target. Lock is t+10 on almost every path (the "50" is a cap nothing reaches); switch margin = interruption_resistance × resistance_multiplier (9 at the defaults) | intelligence.py:1306-1313, :1424; project_switch_rules.py:43-49 |
| Pause | **Exists.** An escalated need suspends the current project | intelligence.py:796-803, project_switch_rules.py:31 |
| Resume | **Missing as a rule.** Only by winning scoring again, or by a detour ending (which resumes the FIRST suspended project, not the interrupted one). Suspended projects die after 200 ticks | intelligence.py:1053-1055, strategic.py:552-558 |
| Multi-step plans | CommittedIntention (≤3) has a reader but **no producer and no completion**. The progression planner's goal_queue has **no tick-loop caller** | strategic.py:707, builder.py:505; campaigns/progression_plan.py:137 |
| Beliefs | Leads (live, max 8), concerns (live; only DANGER source is region trauma), KNOW-04 priors (live), combat risk (live), grudges/trust (live). SpatialMemory: OFF and no reader. known_places: M1 item 4, in progress | strategic.py:387-399; known_places (branch) |
| Telling | **No body-to-body telling.** Propagation is region-level and its event has no reader | faction_decision.py:256 |
| Self-model | OFF; rebuilt every tick when ON; `capabilities` empty | self_model_phase.py:27-75 |
| Turning points | Writers have no caller or can't be reached; near_death / first_kill are never written; bias keys mostly match no goal kind | intelligence.py:824-870, learning.py:13-45 |
| Individuality | Every body spawns with all 9 attributes at 5 and all aptitudes at 1.0. Births combine the parents' genetics (`_combined_genetics`, builder.py:86, called at :710), but `apply_genetic_profile` (genetics.py:54) has no caller, so genetics never reach stats. Personality is 4 traits drawn per body (live), newborns not inherited | builder.py:124-125, genetics.py:54, content_semantics/personality.py:102-105, compiler.py:763-766 |

The lead's correction holds, but only for adventure routes: decision_trace_writer.py:118-137 records runner-ups **for adventure routes only**. Ordinary goal choices put their runner-ups only in `logger.debug` (intelligence.py:1316-1322). So A4's gap for goal choice is real.

---

## 1. Design principles (apply to every part)

1. **Properties, not names.** Code reads properties declared in data: drives, plan templates, trait ranges. Kinds are treated equally; no person class. Animals, monsters, undead and people all use the same machinery with different data (fantasy kinds have their own origins and drives).
2. **Strategy owns direction, tactics own execution.** Ambition and plans are strategic state. They don't work by piling more bias onto the goal scorer (the Strategic/Tactical rule). The goal scorer stays the immediate chooser; a plan sets what it chooses between.
3. **Bounded and believed.** A body acts on what it perceived, remembered or was told (KNOW-02). Every memory has a bound K in data.
4. **Typed durable state.** Every new thing that survives a tick gets a typed model, a lifecycle, a writer through the authoritative apply path, visibility, and tests. Nothing goes in metadata, `properties[...]` or reason strings.
5. **Event-driven, not per tick.** Ambition, self-model and plan revision run on events (a turning point, a level, a plan step ending, a failure), not every tick. Each step reports its tick cost as a flag; no engine optimisation.
6. **Values in data.** Bounds, weights, windows and catalogues go in data/.
7. **Retire before adding.** Where a dead structure overlaps a new one (CommittedIntention, goal_queue, SpatialMemory, AmbitionProfile), the design replaces it, not sits beside it.
8. **Bible first.** Every law change names its chapter (04 mostly; 01 for individuality) and its parity entry in the same ticket.

---

## 2. B1: the ambition layer

### What an ambition is
A lasting life goal. It has two parts:
- a **measurable target** on the body's own state or standing, which decides when it is achieved;
- a **direction vector** in a shared space of drive axes, which decides what serves it.

It lasts from hundreds to thousands of ticks and changes only at turning points.

### Model (v5, review B1)
`Ambition(ambition_id: str, kind: str, target: AmbitionTarget, vector: Tuple[float, ...], intensity: float, rank: int, status: AmbitionStatus, origin: AmbitionOrigin, origin_tp_id: Optional[str], adopted_tick: int, progress: float)`
- **kind:** an ambition kind id from the data catalogue.
- **target:** a typed threshold, `AmbitionTarget(measure, op, value, subject_id | None)`. Example measures: level, power_band, gold, home_range_quality, group_size_led, recipe_known, nemesis_dead, places_known, days_alive_fed, prey_band_killed.
- **vector:** copied from the catalogue at adoption, in `ambition_axes` order.
- **intensity** (v5 renames v4's "strength", so it isn't confused with the strength ambition): 0..1.
  - Initial value = the candidate's draw weight ÷ the largest eligible weight for this body, clamped to [`ambition_intensity_min`, 1] (data; first value 0.2).
  - The revision table (§5) adds or subtracts deltas, clamped to 0..1. Below `ambition_drop_floor` (data; first value 0.1) the ambition is ABANDONED.
- **rank:** 1 = top priority.
- **status:** ACTIVE / HELD / ACHIEVED / ABANDONED.
- **Weight** `w = intensity × rank_factor[rank]`, with rank_factor in data (first values 1.0, 0.7, 0.5, 0.35). HELD ambitions have w = 0.
- **Home:** `StrategicComponent.ambitions: Tuple[Ambition, ...]`, beside directives and projects.
  - It replaces `MotivationModel.ambition` / `AmbitionProfile` (cognition.py:389-395, no reader), which is retired.
  - The strategic component was chosen because it already has typed add/update/remove plus capacity enforcement.
- **Update fields:** `StrategicUpdate.ambitions_add_or_update` and `ambitions_remove`, applied in patches.py beside directives (:572). The bound `ambition_max` (data; first value 4) is enforced in capacity_enforcement, which evicts the lowest weight, then the highest ambition_id. HELD ambitions count toward ambition_max.
- **Writers:** only the ambition service, at the events in "How an ambition is chosen" and in §5.

### The ambition space: drive axes (owner Q1.2, "each one is a vector")
- One fixed, ordered axis list in data (`ambition_axes`): safety, territory, hunt, kin, duty, wealth, standing, strength, mastery, curiosity, purpose.
- **Each drive key in drive_profiles.yaml maps to exactly one axis, or to `none`.** The mapping is a data table, and a content check fails on an unmapped key (review 2).
  - First mapping: safety → safety, fear → safety, territory → territory, hunger → hunt, pack_bonding / group_belonging / social_belonging → kin, duty → duty, wealth / trade → wealth, dominance → standing, curiosity → curiosity, faith / purpose_fixation / secrecy → purpose.
  - aggression → none: it is a fight disposition read by tactics, not a life goal.
- **New drive keys (lead's direction):** `strength`, `mastery` and `standing` are added to drive_profiles.yaml with a level per profile. They map 1:1 to their axes; they aren't mapped from existing keys by name. First levels (data, for review):

| drive_profile | strength | mastery | standing |
|---|---|---|---|
| cautious_commoner | low | medium | low |
| territorial_predator | none | none | none |
| opportunistic_raider | medium | low | medium |
| disciplined_protector | medium | medium | medium |
| profit_seeker | low | medium | medium |
| ritual_fixated | low | high | medium |
| undead_purpose_bound | none | none | none |
| cautious_forager | none | none | none |

  An existing dominance → standing mapping and the new standing key both feed the standing axis; the higher of the two is used (max, as pressure_resolver merges needs and drives).
- **Level scale in data (review 14, and a defect):** one ordinal scale in data, cited by every reader: none 0, very_low 0.1, low 0.3, low_medium 0.45, medium_low 0.5, medium 0.6, medium_high 0.75, high 0.9, very_high 1.0.
  - Today the scale is hard-coded twice: pressure_resolver.py:25-34 and world/perception/gate.py:37. The pressure_resolver copy **has no medium_low entry**, and unknown values read as 0.0. No need or drive profile uses medium_low today, but cognition_profiles and attribute_tendencies do, so the new ambition readers would hit it (latent defect D-j, §10).
  - Unknown values fail the content check.
- **Ambition kind vectors** are in data. For example: strength = strength 1.0, hunt 0.4, standing 0.3; wealth = wealth 1.0, safety 0.3; territory = territory 1.0, safety 0.5, kin 0.3.
- **Step and goal-kind contribution vectors `c`** are in data. For example, hunting prey of the next band = hunt 1.0, strength 0.6, plus kin 0.4 when the body has dependants.
- **The body's direction:** `A = Σ w_i · vector_i` over ACTIVE ambitions. Coherence = |A| / Σ w_i (reported only, M9).

### Alignment, reinforcement and opposition
- **A step serves an ambition** when `cos(c, a_i) > 0`. Its value to the body is `c · A`, so one step can serve several ambitions at once.
- **Opposed:** two ambitions are opposed when `cos(a_i, a_j) < −ambition_opposition_threshold` (data; first value 0.3).
  - Of an opposed pair, the one with the worse rank is HELD.
  - It returns to ACTIVE when the blocker is ACHIEVED or ABANDONED, or when a revision gives the held ambition the better RANK of the two (review 10: "it" is rank).
- **Zero vectors (review 13):**
  - if |c| = 0 or |a| = 0, the cos is 0 and the pair counts as neither serving nor opposed;
  - if Σw = 0, then A = 0, coherence = 0, and plan choice falls back to the tie-breaks in §3.
- **Achievement stays per ambition:** its own target decides ACHIEVED.
- **Determinism:** sums run in axis order; ties break by rank, then ambition_id.

### Who can hold what: abstraction by an intelligence PROPERTY (owner Q1.1)
- **The property:** `cognition_profile.abstraction`, declared per kind through `species.cognition_profile` in data/content/living/cognition_profiles.yaml. It is overridable by the archetype, like drive_profile (resolver.py:483).
- **Band edges** are in data (`ambition_abstraction_bands`), on the level scale above:
  - concrete [0, 0.45), middle [0.45, 0.6), abstract [0.6, 1.0]: half-open (15.12).
  - So low is concrete, low_medium and medium_low are middle, and medium and above are abstract.
  - abstract ≥ medium (0.6).
  On main today: instinctive_animal very_low; undead_fixated low; opportunistic_humanoid medium_low; practical_humanoid, disciplined_guard and trade_pragmatist medium; arcane_scholar very_high.
- **Rule:** each ambition kind declares `min_band`. A body may hold it when its band ≥ min_band, OR when it is kind-natural. Kind-natural means the body's drive profile has one of the ambition's main axes at level ≥ `kind_natural_level` (data; first value high, 0.9).
- **Extra property gates** (review 8): an ambition kind may also declare `requires` (data), checked against body properties.
  - hunt requires `diet` to include meat (body_models.yaml diet), so a plant-eater can't draw "take prey" whatever its hunger drive.
  - kin requires the kind to have a reproduction_profile, or to be in a group.
- The owner's example holds: a wolf (very_low, territorial_predator) holds survive, hunt and territory. It never holds strength: middle band, and no wolf drive names strength.

### Catalogue (data)
The owner approved the 10 types of v1 (#1045 7472032053). survive and hunt are added from the owner's Q1.1 words; that addition is with the owner as a yes/no (7472070826).
| Ambition | Target measure | Main axes | min_band | requires | base_weight |
|---|---|---|---|---|---|
| survive | days_alive_fed ≥ N | safety | concrete | none | 1.0 |
| hunt | prey_band_killed ≥ X | hunt | concrete | diet has meat | 1.0 |
| territory | home_range_quality ≥ X | territory, safety | concrete | none | 1.0 |
| kin | young raised / group alive N days | kin, duty | concrete | reproduction_profile or group | 1.0 |
| dominion | the kind's fixation (site held, own kind spread, ritual done) | purpose, standing | abstract | none | 0.5 |
| vengeance | nemesis_dead(subject) | strength, standing | middle | a nemesis exists | 1.0 |
| hoard | notable items ≥ N | wealth | middle | none | 0.7 |
| strength | level ≥ N or power band | strength, hunt | middle | none | 0.8 |
| wealth | gold or goods ≥ X | wealth, safety | abstract | keeps coin | 0.8 |
| standing | group_size_led ≥ N or reputation ≥ X | standing | abstract | none | 0.6 |
| mastery | recipe_known / skill rank X | mastery | abstract | none | 0.6 |
| discovery | places_known ≥ N / a far region | curiosity | abstract | none | 0.6 |

- base_weight lets an eligible ambition be drawn even when no drive names its axes (review 2).
- Today's data gives:
  - goblins (medium_low) hold wealth, through drive wealth high;
  - undead (low) hold dominion, through purpose_fixation very_high;
  - a wolf holds survive, hunt and territory.
- Code never names a kind.

### How an ambition is chosen (generation)
- **When:** at coming of age, at a turning point (§5), when an ambition is achieved or abandoned, and once at world build for adults.
- **Eligible set:** min_band or kind-natural, plus requires.
- **Weight** = base_weight × (1 + Σ main-axis drive levels) × trait_fit × history_fit.
  - trait_fit and history_fit are data tables (first values in §12). For example: greed → wealth ×1.3; bravery → strength and vengeance ×1.3; curiosity → discovery ×1.5; nemesis → vengeance ×2; kin lost → kin ×1.5; admired body's ambition kind ×1.3.
- **Draw:** without replacement, until ambition_max or until the eligible set is empty. RNG: `Domain.STRATEGIC`, tick = the event tick, entity id, `sub_id = AMBITION_DRAW + k` from the sub-id registry, AMBITION_DRAW 1090-1093 of a block of 8 (15.1). Draw order gives the rank.
- **Opposed candidates:** a candidate opposed to a better-ranked one is adopted as HELD.
- **Targets:** relative to the body now, from data ratios (first values in §12).

### How it feeds behaviour, change and end
- Ambitions → plan (§3), directly through A. v6 drops the directive hop (15.4); existing directives (group objective, avenge) stay inputs. No goal scorer reads ambitions directly.
- **ACHIEVED** when the target holds. A turning point is written, and the slot is refilled by generation.
- **ABANDONED** at intensity < ambition_drop_floor, or after plan_fail_limit failed re-plans.
- **Death of the holder:** its ambitions are cleared in the death's own update, with no turning point for the dead body.

### Owner answers (B1)
- Q1.1, Q1.2 and Q1.3 are answered (#1045 7471998475, 7472032053).
- survive and hunt are with the owner as a yes/no (7472070826).

---

## 3. B2: plan chains, where survival pauses a plan instead of out-scoring it

### Model (one model; retires CommittedIntention and the progression goal_queue)
`Plan(plan_id: str, ambition_ids: Tuple[str, ...], template_id: str, steps: Tuple[Step, ...], cursor: int, status: PlanStatus, pause_cause: Optional[PauseCause], paused_tick: Optional[int], failures: int, step_project_id: Optional[str])`
- **status:** ACTIVE / PAUSED / DONE / FAILED.
- **ambition_ids:** the source ambition plus every ACTIVE ambition its steps serve (cos > 0), recorded at choice.
- **step_project_id:** the live ProjectState carrying the current step, if any.
- `Step(goal_kind, target_spec: TargetSpec, done_when: DoneTest, max_attempts, attempts, est_cost)`. TargetSpec and PauseCause are typed (15.4).
  - target_spec is resolved from beliefs at step start (§4), never from the true map.
  - est_cost comes from the template (data, in ticks), adjusted by the remembered distance to the resolved target, using the known place's position.
- **Bounds (data):** `plan_max_steps` 8 (owner Q2.2); `plans_max` 2, i.e. one ACTIVE plus one PAUSED. There is no "held plan" (review 11); HELD applies only to ambitions.
- **Candidate plans are transient:** they are built from templates and scored at choice time, and are never stored. Only the chosen one becomes a Plan.
- **Home:** `StrategicComponent.plans`, written by `StrategicUpdate.plans_add_or_update` and `plans_remove` (patches.py, beside projects), with plans_max enforced in capacity_enforcement.

### Where plans come from
Plan templates are in data, per ambition kind, with prerequisite steps. For example:
- **strength:** buy or craft a better weapon if gold allows → hunt prey of the next band → return and rest.
- **wealth:** harvest the known best node → carry it to a known buyer → sell.
- **mastery:** gather the inputs → reach a workshop → craft.
- **territory:** find a free range from beliefs → go there → hold it.

A failing prerequisite inserts a sub-step, up to plan_max_steps.

### Which plan is active
- It is the candidate with the highest `Σ_steps (c_step · A) / est_cost_step`.
- Ties break by the best rank among its ambitions, then by template_id.
- It is re-chosen only when a plan ends or fails, or when A changes at a turning point.

### Plan ↔ Project (v5, review B3): each step runs as an ordinary project
A plan is the layer above projects. **The current step is carried by one ordinary ProjectState** (kind from the step's goal_kind), so tactics, objectives, locks, the switch rule and suspension are all reused unchanged.
- ProjectState gains a typed back-reference, `plan_ref: Optional[PlanStepRef(plan_id, step_index)]`.

| Event | Plan transition | Project transition | Writer (phase) |
|---|---|---|---|
| plan chosen | (none) → ACTIVE, cursor 0 | step project created ACTIVE with plan_ref | plan service, in the strategic update (intelligence, at the existing project-materialise point) |
| step's done_when holds | cursor + 1; the next step's project is created | step project → COMPLETED | plan service, checked in the strategic update each time the body is strategic-dirty, and on that project's completion |
| last step done | → DONE | — | plan service; feeds ambition progress (§2) |
| Tier 1 preempts | → PAUSED, pause_cause = PauseCause(NEED or THREAT, …) | step project → SUSPENDED (existing path, intelligence.py:796-803) | plan_transition (15.4), called by the existing switch and suspend code: one writer for both records |
| Tier 2 opportunity wins by margin | → PAUSED, pause_cause = PauseCause(OPPORTUNITY, project_id) | step project → SUSPENDED | same |
| the pause cause clears (need back under its start line; threat gone for the existing clear window; opportunity project ended) | → ACTIVE (guaranteed resume, owner Q2.1) | if the step project is still SUSPENDED: resume_project (intelligence.py:808); if it expired by the 200-tick TTL: a fresh step project is created at the same cursor | plan service, next strategic update |
| step attempt fails (target gone, refused, unreachable, or step utility < 20, below) | attempts + 1; at max_attempts: re-plan from the template, failures + 1 | step project → ABANDONED | plan service |
| failures > plan_fail_limit | → FAILED; the ambition's intensity is lowered (§5), or it is ABANDONED | — | plan service |
| PAUSED longer than plan_pause_limit | re-check: re-resolve targets; drop the plan (FAILED, with no intensity penalty) if every ambition in ambition_ids is ACHIEVED, ABANDONED or HELD (review 20) | — | plan service |
| holder dies | plans cleared in the death update | projects as today | death update |

- **The project state machine is unchanged:** a SUSPENDED step project still expires at its TTL. The plan persists anyway and recreates the step, so the TTL no longer kills the plan.

### Arbitration: two tiers
- **Tier 1, pressing needs and present danger:** hunger or fatigue past the existing escalation line, flee/retreat under a present threat, recover at low HP. These preempt: the plan is PAUSED, never out-scored or abandoned.
- **Tier 2, everything else:** the step project is the **incumbent** under the existing switch rule (project_switch_rules.py). A challenger must beat it by the existing margin (interruption_resistance × resistance_multiplier, from the body's cognition profile; review 21).
  - **The step's score (review 4)** is its own goal-kind scorer's utility at the step's resolved target, with no added plan bias (principle 2).
  - If that utility is below the existing floor of 20, or there is no target, the attempt counts as failed (row "step attempt fails"). The plan is not kept alive by a flat score, unlike CommittedIntention's 50.
- **Guaranteed resume:** per the table. This changes Bible ch04 (04:268, divergence 2.228).

### What happens to existing pieces
- **CommittedIntention:** retired, along with its reader (intelligence.py:1266-1291).
- **Progression goal_queue and plan_advance_bonus:** folded in.
- **Detour resume:** defect D-b; it resumes the interrupted project.
- **Lock length:** unchanged.

### Owner answers (B2)
Q2.1, Q2.2 and Q2.3 are answered yes (#1045 7471998475).

---

## 4. B3: beliefs about bodies, places and opportunities

### Places (built in M1 item 4)
- known_places (K per place key, seen_state, refresh window) is the place layer.
- B3 extends seen_state with what a plan needs: "sells X", "buys Y", "workshop for recipe Z", "den, occupied". It stays observable only.

### Bodies: new `BodyBelief` (v5 rename, review 7 and the lead)
`BodyBelief(subject_id, subject_kind, last_seen_place, last_seen_tick, band_seen, facts, source_id, certainty, salience)`
- It covers **any body of any kind equally**: a wolf's belief about a goblin uses the same model as a merchant's belief about a guard. Nothing branches on whether the subject is a "person".
- **disposition** (trust, grudge, fear) is read from SocialComponent, not duplicated.
- **facts:** a typed set from data, e.g. LEADS_GROUP, SELLS, TEACHES, KILLED_KIN_OF_ME, BEAT_ME, IS_NEMESIS, DEAD.
- **band_seen:** the last layer-(b) power band seen, with last_seen_tick (review 22: kept; it is the stored half of layer (b), and judge_power reads it when the subject is out of sight).
- **Bound:** K_bodies (data; first value 12). Eviction by lowest salience, then oldest last_seen_tick, then lowest subject_id.
- **Lifecycle end:** when the holder learns the subject is dead (it sees the corpse, or is told), fact DEAD is added and the belief stays, evicted normally; a dead nemesis still matters for vengeance achieved. On the holder's death the whole set is cleared.
- **Written** on perception, on interaction (trade, fight, group) and on being told.
- **Readers:** plan steps (find a buyer or teacher, target a nemesis), the standing and kin ambitions, judge_power layers (a) and (b), and role models (§7).
- This replaces SocialMemory (an empty shell, cognition.py:332-337).

### Opportunities: unify with leads
- `Opportunity(opportunity_id, kind, where, certainty, value_seen, source_id, seen_tick, expires_tick)`. Kinds come from data: ore vein, bounty, prey herd, lair, work offered, good price.
- LeadState keeps its class name and the "leads" canonical key. Opportunity kinds extend the existing LeadKind enum; value_seen and expires_tick are appended, omitted while None (15.2). Nothing is renamed.
- **Bound:** the existing derived max_leads (4 + perception // 3, cognition_capacity.py:26) is kept, with the existing certainty-weighted eviction (capacity_enforcement.py:203).
- `where` follows item 4 spec 4.

### Telling (body to body)
- **When:** two bodies share an existing interaction (inn, market, group, a social goal; owner Q3.1).
- **What:** the teller offers up to `tell_max` (data; first value 2) beliefs the listener lacks or holds at lower certainty. It picks the highest salience first, then the newest seen_tick, then the lowest subject_id or opportunity_id (review 9).
- **Certainty drops one grade per hop.** source_id = the teller.
- **Acceptance is a threshold, not a draw:** the listener accepts when SocialComponent.trust(teller) ≥ `tell_accept_trust_min` (data; first value 0.3). There is no RNG.
- **No truth is injected.** Honest rumours only; lies are out (owner Q3.2: a lie needs a motive or profit model, so it is a later subsystem).
- Region-level propagation: B6. GuildAction.visit becomes a guild that tells what it was told.

### Owner answers (B3)
Q3.1 and Q3.2 are answered yes (#1045 7471998475).

---

## 5. B4: the growth loop

**The loop:** an event → a turning point → the self-model → ambition revision → a new plan.

### Turning points (reuse `TurningPointState`, strategic.py:685; review 5)
- **Storage:** the existing `strategic.turning_points` through `StrategicUpdate.turning_points_add`. Its cap max_turning_points (today a code default of 20, strategic.py:727; enforced at patches.py:580) moves to data.
- **Kinds** are in data: first_kill and near_death (written at the combat outcome), level_up (EvolutionSystem), great_victory and loss (at plan DONE / FAILED, replacing process_project_outcome, which has no caller), kin_lost (at a bonded body's death), ambition_achieved and ambition_abandoned, and betrayal (make the contracts branch reachable, or cut it).
- **The old turning-point goal bias** (learning.get_goal_biases → score_modifiers.py:30, intelligence.py:724) stacks bias onto the goal scorer, and only its `social` key matches a goal kind. It is **cut in C5** (review 15), replaced by ambition revision (principle 2). D-a's fix covers the personality keys only.

### Self-model (rework; event-driven)
- It is rebuilt only on a turning point or a level change, read through a typed `built_tick` (15.3).
- **capabilities:** level, own power band, best weapon, known recipes, and a **"can beat" table keyed by opponent power band** (small/medium/large, PROPERTY_BANDS; review 16). The table has at most 3 entries, from the body's own fights won and lost per band. Code never branches on a kind.
- **Readers:** ambition targets, plan template gates (hunt the next band only if "can beat" holds), and Tier 2.

### Judging another body's strength: three layers, weak to strong (owner Q4.1; v5 adds units and values, review 12)
- **One scale:** all layers estimate **power units of `true_power`**: atk + def × TRUE_POWER_DEF_WEIGHT + max_hp × TRUE_POWER_MAX_HP_WEIGHT (power.py:46-55; the weights move to data). The uncertainty u is relative (a fraction of the estimate).
- **"Nominal power"** of a kind = true_power of its stat_profile at level 1, computed once from data.

| Layer | e | u (first values, data) | Stored where |
|---|---|---|---|
| (a) common sense and rumour (weakest) | nominal power of the subject's kind × the KNOW-04 danger band factor, × told-fact multipliers (data, e.g. LEADS_GROUP ×1.5) | u_prior 0.5; each concurring told source × 0.9, floored at u_told_min 0.3 | KNOW-04 facts and learned ratings, read through `believed_danger_rank` (never `facts` directly); told facts on BodyBelief |
| (b) observation (middle) | nominal power × visible cue multipliers: size band, visible gear tier, the visible physique_band (15.9; not the rolled attributes), and the condition factor (power.py:58-72's wounded and critical multipliers, kept) | `gap_uncertainty(gap, observer perception)` (power.py:89: it takes the power gap and perception, not distance; v4's wording corrected). Its constants (power.py:34-43) move to data. Noise reuses `deterministic_observation_noise` (power.py:75) | computed at perception; the last band is cached in BodyBelief.band_seen |
| (c) fight history with that body (strongest) | OpponentModel.estimated_power for "entity.<id>", updated by the existing post-outcome correction (04 §13.6) | u_c(t) = u_fight + (u_prior − u_fight)·(1 − 2^(−Δt / history_half_life)); u_fight 0.1, never below u_fight_min 0.05; history_half_life 2400 ticks (1 day) | the existing OpponentModel in memory.combat.opponent_stats (live under ENABLE_COMBAT_ENGAGEMENT) |

- **Combine** by inverse-variance: `E = Σ(e_k / u_k²) / Σ(1 / u_k²)`, `U = (Σ 1/u_k²)^(−1/2)`. Summed in the fixed order a, b, c. A missing layer drops out. Each u is > 0 by its floor, so there's no division by zero.
- **Never guaranteed:** (b) reads cues, not true stats. Disguise later just changes cues.
- **Finding:** today's apparent_power = true_power × condition, which reads the subject's true stats (KNOW-02). In C5 it becomes layer (b). It is a measured behaviour change.
- **The seam:**
  - TCK-20261122 routes every caller through judge_power, with today's internals.
  - B4 owns the internals, built in C5. That answers its scope item 2: "later, C5".
  - TCK-20260915's mismatch becomes a pre-registered error read (M11), reported, not tuned. I haven't re-read that ticket.

### Ambition revision rules (data table: turning point × ambition kind → effect on intensity, rank or replacement)
For example:
- near_death while holding strength → strength's intensity −0.3; survive or territory rank +1;
- first_kill → strength +0.1, hunt +0.1;
- kin_lost → adopt vengeance (subject = the killer, if known) or kin;
- ambition_achieved → escalate the target (× the data ratio), or a new draw.

### Skills, recipes, progression conversion
- A mastery plan has "learn recipe X" steps, from a teacher (a BodyBelief with TEACHES) or a workshop.
- Progression conversion's options become plan steps; the per-tick pass is cut (B6).

### Owner answers (B4)
Q4.1 and Q4.2 are answered yes (#1045 7471998475).

---

## 6. B5: individuality (also design input to W2)

### Attributes and aptitudes
- Today every body has 9 × 5 and aptitude 1.0. Proposed: each kind's data declares a **mean and spread per attribute and per aptitude**. The existing unread `attribute_bias` (schema.py:194) becomes this.
- At build, each body rolls within the spread, clamped. RNG: `Domain.WORLD`, tick 0, entity id, sub_ids from the registry, ATTRIBUTE_ROLL 1010-1018 and APTITUDE_ROLL 1020-1030, 11 aptitudes (15.1). This is a W2 data job plus a small builder change.
- **Births:** the parents' genetics are already combined (`_combined_genetics`, builder.py:86, called at :710), but `apply_genetic_profile` (genetics.py:54) has no caller, so nothing reaches stats. v5 applies it: child = 0.6 × parent mean + 0.4 × own roll (data; it matches the existing blend). The md5 path (genetics.py:78) moves onto DeterministicRNG: `Domain.SPAWN`, the birth tick, child id, INHERIT_ATTRIBUTE 1050-1058 / INHERIT_APTITUDE 1060-1070 from the registry (15.1). Births already use SPAWN (births.py:74/177).
- Level-up gains use the body's aptitudes (evolution.py:98-119 already multiplies by apt). With rolled aptitudes they diverge with no new code.

### Personality: 4 traits are not enough for B1-B4
Add three, each with a named reader, or don't add it:
| Trait | Reader in this design |
|---|---|
| curiosity | discovery draw weight; a lower switch margin for explore challengers; tell_max + 1 (15.10: margins and eligibility, never utility) |
| drive | intensity at adoption; a higher switch margin against a plan step; plan_fail_limit + 1 (15.10) |
| loyalty | standing and kin ambitions; group objective uptake (today a 0.3 trust gate); betrayal threshold |

- The existing four stay.
- **Fix:** the dead bias keys combat, flee, loot, trade and crafting (personality.py, learning.py) match no GoalKind. Remap them or delete them, a defect filable now.
- Traits are drawn per body (live), with per-kind means in data (owner Q5.2). The new traits use `Domain.WORLD` sub_ids 1000-1002 from the registry; v5's 14-16 collided with class choice at compiler.py:772 (15.1).
- Newborns inherit: 0.6 × parent mean + 0.4 × own draw, on `Domain.SPAWN` with INHERIT_TRAIT 1080-1086 from the registry. Today they get a fresh draw (archetype_factory.py:214).

### History as individuality
Turning points, scars and achieved ambitions make two same-kind bodies different over time. That is B4's loop, measured in B7 as divergence.

### Owner questions (B5)
- **Q5.1** Add curiosity, drive and loyalty: **answered yes.**
- **Q5.2** Spreads per kind only: **answered yes.**

---

## 7. B6: fate of each dormant layer (rule now, verdicts after A3)

**Rule** (it applies the brief's "keep and switch on, rework, or cut"):
- **Switch on:** the layer has a reader in this design that changes decisions, A3 shows no crash or defect, and its tick cost is reported.
- **Rework:** this design needs the layer's job, but its shape is wrong (per tick, no reader, wrong level).
- **Cut:** no role in this design, and A3 shows nothing it would lose.

**Provisional mapping from the design alone. Not verdicts; A3 decides:**
| Flag / layer | Provisional | Why |
|---|---|---|
| ENABLE_SELF_MODEL_COGNITION | rework | B4: event-driven, capabilities filled |
| ENABLE_MEMORY_UPDATE (SpatialMemory) | cut, superseded | known_places (item 4) plus B3 |
| ENABLE_HABIT_BIAS_ACTION_STYLE | open, A3 decides | style only; no conflict with B1-B5 |
| ENABLE_ROLE_MODEL_IMITATION | rework | a reader: an admired body's ambition kind adds history fit (§2); today it has no reader |
| ENABLE_INFORMATION_INTENT_EXECUTION | rework | into B3 plan steps |
| ENABLE_INFORMATION_HUB_ACCUMULATION | rework or cut | region-level, no reader; B3 telling replaces it |
| ENABLE_PROGRESSION_EVOLUTION | rework | options become plan steps (§5) |
| ENABLE_LIFE_ARC_CAMPAIGNS, ENABLE_ADVENTURE_ROUTING | open | overlap with Plan; architecture review decides merge vs keep |
| World, records, reproduction flags | W1, not cognition | outside B |

~~Also: flags read through `state.feature_flags` don't see the manager's defaults.~~ VOID (v3): Kernel seeds them (kernel.py:105-121). A real trap for A3/W1 runs instead: calibrate_simq ignores "OFF" overrides (:259-267), so an ON-default flag can't be switched off on that path. rpg-planner is filing it. A3 group runs must not rely on that path to switch flags off.

---

## 8. B7: success measures (definitions now, targets after A2)

Each measure is per body, summarised per kind and per world. Targets are set from the A2 baseline, pre-registered as a file plus sha before the first cognition-milestone run, and never lowered after data.
| Measure | Definition |
|---|---|
| M1 ambition share | ticks on a plan step / awake ticks not in Tier 1 |
| M2 resume rate | paused plans resumed / paused plans (excluding deaths) |
| M3 chain depth | steps completed per plan; plans with ≥ 3 steps done |
| M4 ambitions achieved | per body per day, by ambition kind |
| M5 goal variety | distinct goal kinds per body; entropy of time per goal kind (A2's measure, reused) |
| M6 within-kind divergence | distance between same-kind bodies' life summaries (ambition kinds, time shares, level, place set) |
| M7 belief reach | share of chosen targets that came from told beliefs; beliefs per body |
| M8 cost | tick-time delta per slice (flag only) |
| M9 coherence | per body \|A\| / Σ w_i (Q1.2: how much the active ambitions reinforce each other) |
| M10 alignment | mean cos(c_step, A) over executed plan steps |
| M11 judgement error | per judge_power layer and combined: \|E − true power\| / true power; the share of fights started that were lost when E said "can win" |
| Guard rails | starvation and exhaustion deaths per day must not rise beyond a set margin (Tier 1 must still win); hunger rows per the 11-19 rule |

---

## 9. Proposed build order (cognition milestone slices; rpg-planner files them)
1. **C0 defects and cleanup** (no new behaviour): dead personality keys (D-a), detour resume (D-b), the CommittedIntention retirement plan (D-c), the SocialMemory canonical bug (D-f), the level scale moved to data with medium_low (D-j), and the power constants moved to data.
2. **C1 individuality data** (W2 jointly): attribute and aptitude spreads, genetics applied, the three new traits with their readers stubbed off. It moves every compiled world and gate baseline (rpg-planner has told the owner).
3. **C2 Plan model, the two tiers and guaranteed resume, with stubs:**
   - a **stub A** = the body's drive-profile vector, normalised (no ambitions yet);
   - **stub resolvers** that read only known_places (item 4) and today's leads;
   - template gates that need "can beat" use today's judgement until C5.
   Bible ch04 change.
4. **C3 ambition generation:** the Ambition model, data catalogue, drive mapping and new drive keys. It replaces C2's stub A.
5. **C4 beliefs:** BodyBelief, Opportunity (lead migration), telling. It replaces C2's stub resolvers.
6. **C5a growth loop** (ENABLE_COG_GROWTH_LOOP): turning-point writers, the event-driven self-model with the can-beat table, the revision table, and cutting the old turning-point goal bias.
7. **C5b layered judge_power** (ENABLE_COG_LAYERED_JUDGE_POWER): needs C1's physique_band and C4's BodyBelief. It includes the apparent_power behaviour change, measured.
8. **C6 W1 verdicts** from A3, then W3. Each of C1-C5b has its own default-OFF flag and its revert (15.6).

Each slice gets its own plan (review 22). Each slice has a works/doesn't signal and a revert path. Balance doesn't block it.

## 10. Defects found while reading (for rpg-planner to route; not design)
- D-a: personality bias keys combat, flee, loot, trade and crafting match no GoalKind (ai/personality.py; learning.py:13-45).
- D-b: a detour's end resumes the first SUSPENDED project, not the interrupted one (intelligence.py:1053-1055).
- D-c: CommittedIntention has a reader but no producer, and an "active" head never completes (strategic.py:707; intelligence.py:1266-1291, 1499).
- D-d: directives are written but no scorer reads them. That is expected until C3, but the group objective is "live" and does nothing.
- ~~D-e~~ VOID (v3): the claim came from a stale comment. Kernel seeds state.feature_flags from the manager defaults (kernel.py:105-121, TCK-20260913 done).
- D-f: SocialMemory.to_canonical_dict checks `hasattr(self, "SocialMemory")` (cognition.py:~325).
- D-g: `apply_genetic_profile` (genetics.py:54) has no caller, so genetics never reach stats (`_combined_genetics` IS called, builder.py:710; v4 conflated the two). `attribute_bias` is unread; veterancy has no producer.
- D-j (new in v5, latent): the level scale is hard-coded twice (pressure_resolver.py:25-34, perception/gate.py:37). The pressure_resolver copy lacks `medium_low` and maps unknown values to 0.0 silently. No need or drive profile uses medium_low today, so nothing is wrong yet. The fix is one data scale and a content check (C0).
- D-h: process_project_outcome and record_turning_point have no caller; the contracts betrayal branch is unreachable (pipeline_phases/contracts.py:95 always passes success=True).
- D-i: goal-choice runner-ups exist only in the debug log; the decision trace covers adventure routes only. A4 stands for goal choice.

## 11. Owner questions: all answered
Q1.1, Q1.2, Q1.3, Q2.1, Q2.2, Q2.3, Q3.1, Q3.2, Q4.1, Q4.2, Q5.1 and Q5.2 are answered (#1045 7471998475, 7472032053). One confirm-on-review item: survive and hunt as the 2 catalogue additions (§2).

## 12. Model table (v5, review 5): one row per durable model

| Model | Location | Update field (apply path) | Bound (data) | Lifecycle end | Visibility | Test file (planned) |
|---|---|---|---|---|---|---|
| Ambition | StrategicComponent.ambitions | StrategicUpdate.ambitions_add_or_update / ambitions_remove (patches.py, beside directives) | ambition_max 4 | ACHIEVED / ABANDONED → removed; holder death → cleared | to_canonical_dict and hash; cognition_export; replay inspector | tests/unit/strategic/test_ambition_model.py, test_ambition_generation.py |
| Plan (+ Step) | StrategicComponent.plans | StrategicUpdate.plans_add_or_update / plans_remove | plans_max 2, plan_max_steps 8 | DONE / FAILED → removed; holder death → cleared | same | tests/unit/strategic/test_plan_model.py, test_plan_project_transitions.py |
| PlanStepRef on ProjectState | ProjectState.plan_ref | the existing project add/update | — | with its project | same | test_plan_project_transitions.py |
| BodyBelief | StrategicComponent.body_beliefs (beside leads/concerns) | StrategicUpdate.body_beliefs_add_or_update / body_beliefs_remove | K_bodies 12 | evicted by salience; holder death → cleared; subject death → fact DEAD | same | tests/unit/strategic/test_body_belief.py |
| Opportunity (migrated LeadState) | StrategicComponent.leads (name and key kept) | the existing leads fields; new fields appended | max_leads (derived, existing) | expires_tick / existing eviction | same | existing lead tests migrated + test_opportunity.py |
| TurningPointState (reused) | strategic.turning_points | turning_points_add (existing) | max_turning_points 20 (moves to data) | existing cap eviction | existing | tests/unit/strategic/test_turning_point_writers.py |
| Self-model capabilities | self_model.capabilities | self-model rebuild on event (existing phase, reworked) | can-beat table ≤ 3 (one per power band) | rebuilt on event | existing | tests/unit/cognition/test_self_model_events.py |
| OpponentModel (reused, layer c) | memory.combat.opponent_stats | existing | existing salience-bounded | existing; decays through u_c(t) | existing | tests/unit/domains/combat_engagement/test_judge_power_layers.py |
| KnownPlace (M1 item 4) | SpatialMemory.known_places | item 4 | K per place key 8 | item 4 | item 4 | item 4 |

Death clearing for Ambition, Plan and BodyBelief happens in the holder's death update (LifecycleSystem death path), the same way pregnancy is cleared today (lifecycle.py:155-160).

## 13. First values for every new data value (v5, review 17)
All of these go in data. "A2/A3" marks a value to be re-set from measured evidence before the cognition runs, pre-registered.

| Key | First value | Note |
|---|---|---|
| ambition_max | 4 | HELD counts toward it |
| rank_factor | 1.0, 0.7, 0.5, 0.35 | |
| ambition_intensity_min / ambition_drop_floor | 0.2 / 0.1 | |
| ambition_opposition_threshold | 0.3 (cos < −0.3) | |
| kind_natural_level | high (0.9) | |
| ambition_abstraction_bands | concrete [0, 0.45); middle [0.45, 0.6); abstract [0.6, 1.0] | on the data level scale |
| ambition target ratios | level +2; gold ×3; places_known +5; prey band +1; days_alive_fed 2 | escalation on achievement × 1.5; A2/A3 |
| trait_fit | greed→wealth 1.3; bravery→strength, vengeance 1.3; curiosity→discovery 1.5; drive→all ×(0.8 + 0.4·drive); loyalty→kin, standing 1.3 | |
| history_fit | nemesis→vengeance 2.0; kin_lost→kin 1.5; admired kind 1.3 | |
| plan_max_steps / plans_max | 8 / 2 | owner Q2.2 |
| plan_pause_limit | 1200 ticks (half a day) | A2/A3 |
| plan_fail_limit | 3 re-plans | drive trait: ±1 |
| step max_attempts | 3 | per template default |
| K_bodies | 12 | |
| tell_max / tell_accept_trust_min | 2 / 0.3 | |
| u_prior / u_told_min / told factor | 0.5 / 0.3 / ×0.9 | A2/A3 via M11 (judgement error) |
| u_fight / u_fight_min / history_half_life | 0.1 / 0.05 / 2400 ticks | A2/A3 via M11 |
| told-fact multipliers | LEADS_GROUP ×1.5; BEAT_ME ×1.3 | |
| level scale | none 0 … very_high 1.0 (§2) | replaces pressure_resolver.py:25-34 and perception/gate.py:37 |
| new traits' effects | curiosity: discovery ×1.5, explore opportunities +; drive: intensity ×(0.8 + 0.4·drive); loyalty: group objective trust gate 0.3 → 0.3 − 0.2·loyalty | |
| attribute and aptitude spreads | per kind: mean from stat_profile / attribute_tendencies; spread ±20% | W2 sets per kind |
| inheritance weight | 0.6 parent mean + 0.4 own roll | matches genetics.py:106-139's existing blend |
| max_turning_points | 20 | moved from code |
| power constants | TRUE_POWER weights, gap_uncertainty floor/ceiling, condition multipliers | moved from power.py, same values |

## 14. Review finding → change (v5)
| # | Change |
|---|---|
| B1 | §2 Ambition signature, home StrategicComponent.ambitions, update fields, intensity (renamed from "strength") with its initial value and range, rank_factor table |
| B2 | §2 every drive key mapped in data (aggression → none); new drive keys strength, mastery and standing with levels per profile (lead's direction); base_weight per ambition kind |
| B3 | §3 Plan ↔ Project table: each step runs as one ordinary ProjectState with plan_ref; writers and phases per transition; a TTL-expired step project is recreated on resume |
| 4 | §3 the step's score = its own goal scorer's utility, no bias; below the floor of 20 = a failed attempt |
| 5 | §12 model table; turning points reuse TurningPointState with the cap moved to data; death clearing; BodyBelief subject death; Opportunity bound |
| 6 | §9 build order with stubs |
| 7 | PersonBelief → BodyBelief everywhere, "covers any body equally" |
| 8 | hunt requires diet including meat (a `requires` gate) |
| 9 | RNG domains and sub-ids named (§2, §6); telling tie-break; acceptance is a threshold; layer (b) reuses deterministic_observation_noise |
| 10 | "drops below it" = rank; HELD counts toward ambition_max |
| 11 | no held plans (HELD is ambitions only); candidate plans transient; est_cost from the template plus remembered distance |
| 12 | one power scale (true_power units); layer estimators defined; u floors; told factor value; gap_uncertainty wording corrected; power constants to data |
| 13 | zero-vector rule |
| 14 | one level scale in data (replacing both code copies). New latent defect D-j: medium_low is missing from pressure_resolver's copy |
| 15 | turning-point goal bias cut in C5 |
| 16 | can-beat keyed by opponent power band (≤ 3 entries) |
| 17 | §13 first values |
| 18 | kin: by requires (reproduction_profile or group), not "pack kinds by band" |
| 19 | measures renumbered M9-M11 (no gap) |
| 20 | re-check drop rule: all source ambitions ACHIEVED, ABANDONED or HELD |
| 21 | the margin is cited as interruption_resistance × resistance_multiplier |
| 22 | YAGNI: M10's "share serving ≥ 2" dropped; the band_seen cache kept (judge_power reads it out of sight); each C slice gets its own plan |
| code claim 4 | gap_uncertainty takes the gap and perception (fixed §5) |
| code claim 6 | `_combined_genetics` IS called (builder.py:710); it's `apply_genetic_profile` (genetics.py:54) that has no caller (fixed §0, §6, D-g) |

## 15. Architecture additions (v6, architecture review of v5)

### 15.1 RNG: one sub-id registry (review blocker 1, finding 14; v7 re-sized and widened)
- **One module**, `src/platform/rng_sub_ids.py`, declares every sub-id use as a typed `SubIdBlock(domain, key_shape, base, count, size)`:
  - count = the draws actually made;
  - size = the reserved slots.
  Single constants are blocks of size 1. Call sites import names; no literals remain.
- **New cognition blocks (v7 layout).** Counts come from the record's field count: AttributeComponent 9, AptitudeComponent 11 (state.py:646-662), PersonalityComponent 4 + 3 new = 7.

| Block | Domain | Key | base | count | size (reserved) |
|---|---|---|---|---|---|
| TRAIT_ROLL (curiosity, drive, loyalty) | WORLD | (0, entity) | 1000 | 3 | 10 |
| ATTRIBUTE_ROLL | WORLD | (0, entity) | 1010 | 9 | 10 |
| APTITUDE_ROLL | WORLD | (0, entity) | 1020 | 11 | 20 |
| PHYSIQUE_NOISE | WORLD | (0, entity) | 1040 | 1 | 10 |
| INHERIT_ATTRIBUTE | SPAWN | (birth tick, child) | 1050 | 9 | 10 |
| INHERIT_APTITUDE | SPAWN | (birth tick, child) | 1060 | 11 | 20 |
| INHERIT_TRAIT (all 7 traits) | SPAWN | (birth tick, child) | 1080 | 7 | 10 |
| AMBITION_DRAW | STRATEGIC | (event tick, entity) | 1090 | ambition_max (4) | 8 |

- **Existing uses, registered as they are (no value changes, so no hash moves):**

| Block | Domain | Key | sub_ids | Source |
|---|---|---|---|---|
| PLACE_XY | WORLD | (0, id) | 0, 1 | compiler.py:636-637, 670-671, 712-713; generator.py:228-233 (0-2) |
| NODE_PLACEMENT | WORLD | (0, node_id) | 2·attempt, 2·attempt+1, so 0-127 | compiler.py:145-146; attempt < RESOURCE_PLACEMENT_ATTEMPTS = 64 (compiler.py:128) |
| PERSONALITY | WORLD | (0, entity) | 10-13 | content_semantics/personality.py:102-105, compiler.py:763-766 |
| CLASS_CHOICE | WORLD | (0, entity) | 14 | compiler.py:772 |
| SPAWN_COLLISION_REROLL | WORLD | (0, entity) | 100-123 (base 100, 12 rerolls × 2: x at the computed sub_id, y at sub_id + 1) | compiler.py:122-123, 241-258 |
| PARAM_DRAW | WORLD | (0, generator index i) | p_idx, with 0 ≤ p_idx < 10 asserted (the param-spec count read from data) | worldgeneration/generator.py:568-581 |
| RISE_DRAW / BIRTH_DRAW / LITTER_DRAW | (as declared) | (as declared) | 13 / 7 / 11 | risen.py:27, births.py:43-44 |
| QUEST_ANGLE / QUEST_RADIUS | QUEST | (tick, level) | 1, 2 | quests/generator.py:168-170 |
| TACTICAL_DEST_X / _Y | TACTICAL | (tick, id) | 0, 1, **positional** | tactical_destinations.py:93-94 |
| GUILD_LEAD_PICK, others found by the scan | (as found) | (as found) | (as found) | registered at C0 |

- **Known pre-registry overlaps are listed, not fixed** (fixing them would move hashes):
  - NODE_PLACEMENT 0-127 spans PERSONALITY, CLASS_CHOICE and SPAWN_COLLISION_REROLL, but with a node_id key. That is a collision only if node ids and entity ids share values.
  - PLACE_XY 0/1 and PARAM_DRAW 0-9 overlap only if generator index i and entity ids share a namespace.
  These go on a frozen allow-list with a note, and C0 adds a check that compiled node, building and entity ids are disjoint. A new block may never overlap, and every new block sits at ≥ 1000, above all of them.
- **Tests** (tests/unit/platform/test_rng_sub_id_registry.py):
  1. Per Domain and key shape, blocks don't overlap: `base + size ≤ next base`, except the frozen allow-list.
  2. Each block's `count ≤ size`, with count computed live from `dataclasses.fields` of AttributeComponent, AptitudeComponent and PersonalityComponent (cache fields excluded), so adding a field fails the test before it overflows.
  3. `ambition_max` (data) ≤ AMBITION_DRAW.size.
  4. 2 × RESOURCE_PLACEMENT_ATTEMPTS ≤ 1000 (the first new base); the PARAM_DRAW param count < 10; SPAWN_COLLISION_REROLL's 100 + 2 × 12 ≤ 1000.
  5. **Source scan (AST):** every call to DeterministicRNG get_float / get_int / choice passes its sub_id as a registry name, whether by keyword or **positionally**:
     - get_float's 4th positional argument;
     - get_int's 6th;
     - choice's 5th.
     Computed forms are allowed only when built from a registry name (`BLOCK.base + k`). There is no other allow-list.

### 15.2 Checkpoint and canonical migration (review blocker 2; v7 corrected)
- **The rule** (checkpoint_fields.py): the checkpoint is a pickle. A new field is **appended LAST** to its frozen slots record and gets a FieldRule row: a fill that is a pure function of the loaded state, or a typed refusal.
  - `fill_missing_fields` runs on **every** restore (scenario_checkpoint.py:91, checkpoint_fields.py:157-167), whatever the flags. So **no row may depend on a flag** (v7 removes v6's "refuse unless C1 is off").
  - A new field's canonical entry is omitted while it holds its fill value, so a restored state and a flag-off run hash exactly as on main.
- **Removed fields keep their canonical entries EXACTLY (v7, (c)):** `committed_intentions` stays emitted as today (state.py:862, `[asdict(ci) ...]`, i.e. `[]`), and so does `MotivationModel.ambition` (cognition.py:450). They are deprecated, always-empty slots with no writer and no reader. Omitting them would move every hash, so v6's "omitted while empty" is withdrawn for these two.
- **LeadState (v7, (a) and (d)):**
  - LeadState already has `kind: LeadKind` (strategic.py:388), so v7 **extends the LeadKind enum** (str values: bounty, prey_herd, lair, work_offered, good_price; existing values unchanged) instead of adding a field. It keeps its class name and the "leads" canonical key.
  - The appended fields are only `value_seen: Optional[float]` and `expires_tick: Optional[int]`.
  - **Serializer change:** the leads entry (state.py:854) moves from `asdict(v)` to `v.canonical_dict()`, which returns `asdict(v)` minus `value_seen` and `expires_tick` while they are None. That's the same pattern as ProjectState.canonical_extra.
  - Hashes: unchanged for every lead that doesn't use the new fields, which is every lead until C4's flag is on. A golden test hashes a main-shape lead before and after.
  - A lead with a new LeadKind value or a set field changes hashes only under C4.

| New field | Record | FieldRule fill | Canonical | Hash with flag off / old checkpoint |
|---|---|---|---|---|
| ambitions | StrategicComponent | () | omitted while () | unchanged |
| plans | StrategicComponent | () | omitted while () | unchanged |
| body_beliefs | StrategicComponent | () | omitted while () | unchanged |
| tp_watermark | StrategicComponent | **−1** (v7, (e); v6's "max existing TP tick" would have emitted a value) | omitted while −1 | unchanged |
| plan_ref | ProjectState | None | in canonical_extra, omitted while None | unchanged |
| value_seen, expires_tick | LeadState | None, None | omitted while None (serializer change above) | unchanged |
| curiosity, drive, loyalty | PersonalityComponent | **None, "not drawn"** (v7, (b)) | omitted while None | unchanged |
| physique_band | the visible appearance field | **None, "not drawn"** | omitted while None | unchanged |
| built_tick | SelfModelBundle | −1 | omitted while −1 | unchanged |
| committed_intentions, MotivationModel.ambition | existing | existing | **emitted exactly as today** | unchanged |

- **Meaning of "not drawn" (None):** every reader treats it as neutral.
  - curiosity, drive or loyalty None → the effect formulas in 15.10 use no adjustment (margin ×1, intensity ×1, trust gate 0.3, tell_max unchanged).
  - physique_band None → "normal".
  - A body built with C1 on gets drawn values. A body restored from an old checkpoint stays "not drawn": nothing is drawn retroactively, because the per-kind means come from content, which a checkpoint doesn't carry (the "beds" precedent).
- **tp_watermark −1, first use (v7, (e)):** when the ambition service first runs for a body whose watermark is −1, it sets the watermark to the current tick − 1 **without consuming** the stored turning points, so old events aren't replayed. With the flag off the service never runs, the field stays −1 and is never emitted.
- **Tests:**
  1. Restore a main-shape checkpoint with all cognition flags off → state hash equals main's.
  2. Restore it with each flag on → no exception.
  3. A golden lead hash.
  4. committed_intentions and ambition entries are byte-identical to main.

### 15.3 Writer phases against the real order (review 3, nit 19)
Order on main: self_model :196 → … combat :324 → evolution :383 → strategic :400 → lifecycle :416 → capacity :429.

| Writer | Phase | Reads | Writes | Same-tick note |
|---|---|---|---|---|
| first_kill, near_death turning points | combat :324 (the outcome's own update) | the outcome | turning_points_add | consumed by strategic :400 the same tick |
| level_up turning point | evolution :383 | the level change | turning_points_add | same tick |
| kin_lost turning point | lifecycle :416 (the bonded death) | the death | turning_points_add on the survivor | consumed NEXT tick (strategic already ran) |
| ambition service | strategic :400, per body | turning points with tick > tp_watermark; coming-of-age events | ambitions_add_or_update / remove; tp_watermark = the max consumed tick | event-driven by the watermark, not per tick |
| plan transition function (15.4) | strategic :400 | plan, step project, ProjectEnd, PauseCause | plans and project records in ONE StrategicUpdate | — |
| great_victory, loss, ambition_achieved / abandoned TPs | strategic :400 (written by the plan/ambition service) | — | turning_points_add | consumed next strategic pass (they're > watermark) |
| telling | a new phase `belief_exchange`, after the service/economy phases and before strategic :400 (exact slot at plan time) | co-present pairs at an existing interaction, in (min id, max id) order | body_beliefs and leads of the listener | — |
| BodyBelief from perception | the item 4 place-perception step's cadence | perceived bodies | body_beliefs | — |
| self-model rebuild | self_model :196 | level and turning points; built_tick | the bundle, built_tick = tick | rebuilds when level ≠ the built level or the latest TP tick > built_tick; sees the previous tick's TPs |
| death clearing (15.5) | lifecycle :416 | stored + staged | ambitions, plans and body_beliefs removed | overlays the same tick's staged adds |
| bounds | capacity :429 | — | evictions | existing |

### 15.4 One plan↔project transition function (review 5, 6, 7)
- **Typed fields replace v5's strings:**
  - `PauseCause(kind: PauseKind{NEED, THREAT, OPPORTUNITY}, need: Optional[str], threat_id: Optional[int], project_id: Optional[str])`, exactly one ref set per kind. It is validated in `__post_init__`, the same way TCK-20261002 removed ObjectiveState's overload.
  - `Ambition.origin: AmbitionOrigin{WORLD_BUILD, COMING_OF_AGE, TURNING_POINT, REFILL}` plus `origin_tp_id: Optional[str]`.
  - `Step.target_spec: TargetSpec(kind: TargetKind{PLACE_KEY, BODY_FACT, OPPORTUNITY_KIND, SELF}, key: str, band: Optional[str])`.
- **One function**, `plan_transition(plan, step_project, cause) -> (Plan, List[ProjectState])`, is the only writer of both. The existing switch and suspend code calls it whenever the affected project has a plan_ref, instead of "mirroring". Both records go out in the same StrategicUpdate.
- **Rule per ProjectEnd of a step project:**

| Project end | Plan effect |
|---|---|
| COMPLETED (none, THREAT_CLEARED, BLOCKER_CLEARED) | evaluate done_when: holds → cursor + 1; else the attempt failed |
| SUPERSEDED_BY_TARGET by a project with the same plan_ref (re-resolved target) | none |
| SUPERSEDED_BY_TARGET by any other project | PAUSED, PauseCause(OPPORTUNITY, project_id) |
| SUSPENSION_EXPIRED | none; the step is recreated on resume |
| BLOCKER_TIMEOUT, WAY_CLOSED, DESTINATION_GIVEN_UP | the attempt failed (attempts + 1) |
| capacity trim (ended_by None, ABANDONED) | none (not the plan's fault); the step is re-proposed. Bounded by plan_pause_limit |
| DEATH | the plan is cleared by 15.5 |

- **Step project entry (review 7):** a plan with no live step project proposes its step as an **ordinary candidate** each strategic pass, scored by its own goal scorer. It goes through route_live_record → evaluate_project_switch and the capacity gate like any winner, so it may lose to a live project. There is no side door.
- **The directive hop is dropped (review 8).** Ambitions feed plan choice directly through A.
  - Existing directives stay external inputs: a GROUP_OBJECTIVE directive becomes a transient candidate plan from a "group objective" template, scored by projection on A (its steps' c carry duty and kin).
  - An avenge directive raises or adopts a vengeance ambition through history_fit.
  - D-d is then resolved by C3.

### 15.5 Death clearing (review 4)
`end_cognition_on_death(stored, staged, removed, tick)` is a pure function like `end_live_on_death` (strategic.py:572). It overlays the same tick's staged ambitions, plans and body_beliefs (a staged record wins by id) minus the removed ids, then removes all of them in the lifecycle death update. A record staged by strategic :400 in the death tick can't survive the death.

### 15.6 Flags, revert and slices (review 15)
**Replaced by the owner on 2026-12-24 (#1093 8024911069): the cognition slices ship without off switches.** No ENABLE_COG_* flag is built. Revert means a git revert of the slice's PR. The table below is history.

Each behaviour slice ships behind its own default-OFF flag in feature_flags.py. Revert = the flag off. Each flag is switched ON on main only by the owner, after its measured read.

| Slice | Flag (default OFF) | Revert |
|---|---|---|
| C0 cleanup | none (no behaviour change; hash-neutral checks) | git revert |
| C1 individuality data | ENABLE_COG_INDIVIDUAL_VARIATION (spreads read as 0 when off; old checkpoints restore under any flag, with traits and physique "not drawn" = neutral, 15.2) | flag off |
| C2 plans, tiers, resume | ENABLE_COG_PLANS | flag off (CommittedIntention reader stays retired) |
| C3 ambitions | ENABLE_COG_AMBITIONS (off → C2's stub A) | flag off |
| C4 body beliefs and telling | ENABLE_COG_BODY_BELIEFS (off → C2's stub resolvers) | flag off |
| C5a growth loop (TP writers, self-model, revision, bias cut) | ENABLE_COG_GROWTH_LOOP | flag off |
| C5b layered judge_power (incl. the apparent_power change) | ENABLE_COG_LAYERED_JUDGE_POWER | flag off (today's internals) |
| C6 | W1 verdicts | per flag |

### 15.7 Bible and parity map (review 13)
Ids are from the ledgers on 40f51a393. The plan for each slice confirms them before writing.
| Change | Chapter | Ledger id(s) | Divergence |
|---|---|---|---|
| Guaranteed resume of a paused plan step | ch04 §4 (04:268) | STRAT-078/087-089 (resume rows), STRAT-354 | amends 2.212 and 2.143; supersedes 2.228's "measured, not guaranteed"; class Intentional Gameplay Change |
| CommittedIntention retired (deprecated slot) | ch04 | STRAT-256, STRAT-257 | new; Unified |
| Plans and ambitions (new law) | ch04 new § | new STRAT rows | new; Intentional Gameplay Change |
| Turning-point writers and kinds; old bias cut | ch04 | STRAT-069, STRAT-075, STRAT-268, STRAT-285 | new; Bug Fix (dead writers) plus Intentional (bias cut) |
| apparent_power → layered judge_power | ch04 §13.6; KNOW-02 | the combat-engagement perception rows (find at plan time) | new; Enforced (KNOW-02) |
| Attribute and aptitude rolls, genetics applied, new traits, inheritance | ch01 | PROG-028, PROG-029, PROG-044 (genetics/aptitude), PROG-031, PROG-033 (personality) | new; Intentional Gameplay Change |
| Telling | ch04 (knowledge), ch07 | new rows | new |
| Level scale in data (D-j) | ch01 / content | — | none (no behaviour) |

### 15.8 BodyBelief vs the existing untyped beliefs (review 9)
- `StrategicComponent.beliefs: Dict[str, Any]` (strategic.py:754) holds BeliefEntry records, e.g. combat_risk.
- BodyBelief **does not go in it**: untyped storage is what the Durable State Rule forbids. It gets its own typed field, body_beliefs (15.2).
- C4 also types the existing dict as `Dict[str, BeliefEntry]` (values unchanged; hash-neutral). That's a small refactor with a test that every current writer passes a BeliefEntry.

### 15.9 Layer (b) cues (review 10, nits 17-18)
- The "build" cue no longer reads rolled attributes. At build (C1), each body gets a typed visible `physique_band` (slight / normal / heavy), set from its strength roll vs the kind mean plus independent noise (PHYSIQUE_NOISE), with thresholds in data. Observers read only physique_band, size band, visible gear tier, and the visible condition, quantised to healthy / wounded / critical.
- Disguise (later) edits these visible fields, never the truth.
- **Noise:** layer (b) keeps the existing `deterministic_observation_noise` (power.py:75-81, sha256-keyed, deterministic). Moving it onto DeterministicRNG would move every engagement hash for no gain, so it's out of scope; the registry test lists it as the one documented non-RNG source.
- **Summation order** in the combine is fixed: layers a, b, c, then the division.

### 15.10 Trait readers as margins and eligibility, never utility (review 11)
| Trait | Effect (data) |
|---|---|
| curiosity | discovery ambition draw weight (generation only); Tier 2 switch margin for a discovery/explore challenger × (1 − 0.3·curiosity); telling: tell_max + 1 if curiosity > 0.7 |
| drive | ambition intensity × (0.8 + 0.4·drive) at adoption; Tier 2 switch margin against a plan step × (1 + 0.5·drive); plan_fail_limit + 1 if drive > 0.7 |
| loyalty | group-objective trust gate 0.3 − 0.2·loyalty (eligibility); kin and standing draw weight |

None adds to a goal's utility.

### 15.11 Turning-point kinds (review 12)
TurningPointKind stays a code enum, extended with: level_up, kin_lost, ambition_achieved, ambition_abandoned, great_victory and loss (existing), first_kill and near_death (existing). Kinds are written by code events, so they are code. The revision table in data is keyed by these values, and a content check rejects an unknown key.

### 15.12 Abstraction bands as half-open intervals (nit 16)
concrete [0, 0.45), middle [0.45, 0.6), abstract [0.6, 1.0], on the data level scale.

## 16. Architecture finding → change (v6)
| # | Change |
|---|---|
| B1 RNG | 15.1 registry, free range 1000-1099, uniqueness and source-scan test; traits moved off 14-16; AMBITION_DRAW non-zero |
| B2 checkpoint | 15.2 FieldRule and canonical table; removals become deprecated slots; LeadState name and "leads" key kept; plan_ref in canonical_extra |
| 3 phases | 15.3 phase table; tp_watermark; self-model built_tick |
| 4 death | 15.5 overlay function |
| 5 types | 15.4 PauseCause, AmbitionOrigin, TargetSpec |
| 6 transitions | 15.4 one function, rule per ProjectEnd |
| 7 entry | 15.4 ordinary candidate through the switch and capacity gate |
| 8 directives | hop dropped; existing directives as inputs (15.4) |
| 9 beliefs dict | 15.8 |
| 10 build cue | 15.9 physique_band visible cue |
| 11 bias creep | 15.10 margins and eligibility only |
| 12 TP kinds | 15.11 |
| 13 Bible/parity | 15.7 |
| 14 coming-of-age key | 15.1 |
| 15 flags | 15.6; C5 split into C5a and C5b |
| 16-19 nits | 15.12; 15.9 noise and order; 15.3 built_tick |
| citation | personality drawn at content_semantics/personality.py:102-105 and compiler.py:763-766 (§0 and §6 fixed) |

## 17. v7 re-check map (the 7 points only)
| Point | Change |
|---|---|
| RNG (a) | 15.1 blocks sized from field counts (aptitudes 11 → APTITUDE_ROLL 1020-1030 in a size-20 block; INHERIT_APTITUDE 1060-1070, size 20; INHERIT_TRAIT covers all 7 traits). Tests: count from `dataclasses.fields` ≤ size; base + size ≤ next base; ambition_max ≤ AMBITION_DRAW.size (8) |
| RNG (b) | 15.1 the AST scan covers positional sub_ids (get_float 4th, get_int 6th, choice 5th; e.g. tactical_destinations.py:93-94). Registered: SPAWN_COLLISION_REROLL 100-123 with the computed +1 (compiler.py:122-123, 241-258); PARAM_DRAW p_idx < 10 asserted (generator.py:568-581); NODE_PLACEMENT 0-127 (64 attempts, compiler.py:128). Known overlaps are on a frozen allow-list, and C0 adds a disjoint-id check |
| Checkpoint (a) | extend LeadKind; no new kind field |
| Checkpoint (b) | curiosity, drive, loyalty and physique_band fill None = "not drawn", read as neutral; no flag-dependent refusal |
| Checkpoint (c) | committed_intentions and MotivationModel.ambition are emitted exactly as today |
| Checkpoint (d) | leads serializer → LeadState.canonical_dict() omitting value_seen and expires_tick while None; hashes unchanged until C4 sets them; golden test |
| Checkpoint (e) | tp_watermark fill −1, omitted while −1; the first service run initialises it to tick − 1 without replaying; never emitted with the flag off |
