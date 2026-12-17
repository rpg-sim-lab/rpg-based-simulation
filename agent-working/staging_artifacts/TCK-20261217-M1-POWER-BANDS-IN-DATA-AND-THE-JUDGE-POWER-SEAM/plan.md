---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
date: 2026-12-17
tags: [combat, cognition, content]
---

# M1 item 2, PR1: power bands in data (S0) and the `judge_power` seam (S1). DRAFT plan

Ticket: TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL (build order at 437635391). Code read in `/mnt/data2/rpg-wt/places-s3` (HEAD 7f6680fb8, PR #1154). Nothing was run that imports src.
Marks: **[I]** inspected in source, **[F]** inferred (not verified).
Sources: `rpg-designer-item2-build-order.md`; `rpg-designer-perceived-power-which-model-governs-v2.md` + amendment1; `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md` item 2.

## Facts that shape the plan
- [I] `PROPERTY_BANDS` has 3 values (`content/schema.py:71`); the power scale has 4 (extreme = 3). Do not widen `PROPERTY_BANDS`; the scale is the ordinal `COMMON_KNOWLEDGE_DANGER_LEVELS` index 0..3.
- [I] `true_power` = atk + 0.5 def + 0.1 max_hp (`domains/combat_engagement/power.py:46`). `believed_danger_rank` already returns 0..3, unknown = 1 (`cognition/common_knowledge.py`).
- [I] Layer order (`codebase/structure/importlinter.toml:47`): `src.engine` is above `src.domains`. The seam needs `perceives`, `perceived_neighbours` and the hostility verdict, all in engine. So it cannot sit next to `OpponentPerceptionService` without a new violation.
- [I] No state records how long a body has been perceived. `OpponentModel` has only `last_updated_tick` (rewritten on every evaluation, `phase.py:140-175`), at most 8 entries.
- [I] `hostility.relation()` calls `appraise()`, which calls `can_overcome()`. PR2 routes that into `judge_power`, so a seam that calls `relation()` for company would recurse.

## Steps
1. **Settings family (S0).**
   - New `data/content/strategy/power_settings.yaml`, one record:
     ```yaml
     - id: "power_settings"
       display_name: "Power settings"
       schema_version: "powersettings.v1"
       band_cuts: [16.0, 32.0, 64.0]   # true_power >= cut moves up one band; PLACEHOLDER (Q1)
       band_step: 1.5                  # PR2 posture scaling; PLACEHOLDER
       basis_confidence: {observed: 0.7, fought: 0.9, kind_belief: 0.4}   # no M1 reader; PLACEHOLDER
       company_radius_tiles: 4
       company_min_bodies: 2
     ```
   - `content/schema.py`: `PowerSettingsDefinition(CatalogBaseDefinition)`. Validator: exactly 3 cuts, finite, > 0, strictly increasing; `band_step` > 1; confidence keys exactly the three bases, each in [0, 1]; radius and min bodies ints >= 1.
   - `content/repository.py`: `ContentFamilySpec("strategy.power_settings", ...)` plus the dict and the lookup map (same places as `perception_settings`).
   - New `content/power_settings.py`: frozen `PowerSettings` + `power_settings(catalog=None)` + `PowerSettingsError`; no code default. Copy `content/pursuit_settings.py`. Add `band_of(power: float, cuts) -> int` here (pure).
   - Condition thresholds "under half hp" are the rule's own text, not tuning: one named constant in the seam.
2. **Kind fields (S0).**
   - `SpeciesDefinition`: optional `danger` (scale words; absent = the kind's `power`), `speed` (small/medium/large), `temperament` (timid/steady/aggressive), `group_habit` (solitary/group/pack), with field validators like `validate_band`.
   - `species.yaml`: fill from the designer's table (Q2). No values invented by the implementer. Once filled, add the three required ones to `_missing_kind_properties` (CAT-PROP-001, `validator.py:141`).
3. **Level-1 band check (S0).** Pure function in `content/validator.py`, `kind_band_mismatch_issues(repo, settings)`, severity INFO, rule `CAT-BAND-001`: archetype stat profile -> `band_of` vs `species.power`. Never an ERROR. Before using archetype stats, confirm compiled level-1 bodies carry the same atk/def/max_hp ([F]; `worldassembly` resolves stats around line 745); that confirmation needs a host slot.
4. **Typed shapes (S1).** New `src/engine/power_judgement.py` (Q3):
   ```python
   class PowerBasis(str, Enum): OBSERVED, FOUGHT, KIND_BELIEF
   @dataclass(frozen=True, slots=True)
   class PowerJudgement:
       perceived_band: int   # 0..3
       own_band: int         # 0..3
       can_overcome: bool
       basis: PowerBasis
       confidence: float
   def judge_power(observer: EntityState, other: EntityState, state: AuthoritativeState) -> PowerJudgement
   ```
   Not stored, not serialised: no new durable state.
5. **Logic (S1), pure read.**
   - `wits_ok` = the observer's species `wits` is medium or large (undeclared = not ok).
   - Basis, in order: FOUGHT if `wits_ok` and `OpponentModel[f"entity.{other.id}"].outcomes` is non-empty; else OBSERVED if `wits_ok` and `_has_watched(observer, other, state)` (Q4); else KIND_BELIEF.
   - Base: OBSERVED/FOUGHT = `band_of(true_power(other))`; KIND_BELIEF = `believed_danger_rank(observer, other)`. `true_power(other)` is read **only** inside the gated branch.
   - Condition: -1 if `other.combat.hp * 2 < max_hp`.
   - Company: +1 if >= 2 bodies (not the observer, not `other`) among `perceived_neighbours(observer, state)` stand within 4 tiles (Manhattan, as `THREAT_RANGE`) of `other` and get the same verdict as `other` (Q5).
   - Clamp once, after all modifiers. `own_band` = `band_of(true_power(observer))`, -1 if own hp under half, clamped. `can_overcome = own_band > perceived_band`.
   - Move `opponent_subject_key` from `phase.py:30` to `memory_store.py` and re-export it, so the seam does not import the phase.
6. **Register and ticket.** Entry beside D-11 in `docs/plans/deferred_tuning_decisions_register.md` (cuts, step, confidences; BALANCE). No Bible, parity or divergence edit: no behaviour changes, and X1 point 9 says Bible 13 is amended with the behaviour change (PR2).
7. **Gates**: see the test plan. `graphify update .` is skipped in a worktree.

## Scope guards
- No caller of `judge_power`. `appraisal.can_overcome`, `tactical_threat.py:93-94`, CombatPosture, risk evaluator, selector and `capability_estimate` stay byte-identical.
- No KindExperience, no `OpponentModel` field, no new durable state.
- No edit to `apparent_power`, `OpponentPerceptionService` or the self estimate.
- No faction, species or `kind` name test inside the seam.
- No kill-reward, hostility-name or ally-strength work.
- The wolf-vs-wounded-person strict xfail stays.

## Acceptance criteria -> tests (ids in the test plan)
| criterion | tests |
|---|---|
| cuts and step live in data, validated, no code default | C1-C6 |
| every placed kind declares its bands | K1-K3 (blocked on Q2) |
| level-1 mismatch is a list, not a failure | K4 |
| a tie is no; spec cases | J1-J5 |
| wits and exposure gate the true band (B1 shape) | J6-J9 |
| company and condition | J10-J15 |
| the seam writes nothing, no caller, no hash move | A1-A4 |
The ticket's "appraisal reads only bands" is PR2, not PR1.

## Reuse
`power.true_power`; `common_knowledge.believed_danger_rank`; `appraisal.perceives` / `can_eat`; `perceived_neighbours`; `hostility.faction_hostile`; `calendar.is_night`; `species_of`; `behavior_consumers.get_kind_properties`; settings pattern of `content/pursuit_settings.py` and its test.

## Open questions for rpg-planner
- **Q1. Cut points.** By hand from archetype YAML (not compiled bodies): humans 12.5-27.5, goblins 12.5-15 (warlord 40), wolf 18, spider 21, orc 35.5-40, troll 58, dragon cult champion 73, small grazer 5.5. No cuts fit every declared kind band. **Recommend:** ship [16, 32, 64] as a placeholder and send rpg-designer the mismatch list; he fixes cuts or kind bands before PR2.
- **Q2. Values for `danger` / `speed` / `temperament` / `group_habit`.** I found none in the rulings or spec. **Recommend:** ask rpg-designer for one table now (14 species). If late, ship the schema with fields optional, so S1 is not blocked.
- **Q3. Seam location.** The build order says next to `OpponentPerceptionService`; the layer contract forbids it. **Recommend:** `src/engine/power_judgement.py`, beside `appraisal.py`; tell rpg-designer.
- **Q4. "Perceived >= 1 strategic cadence" has no record.** **Recommend:** OBSERVED = perceived now (gate) and an `OpponentModel` for it exists with `last_updated_tick < state.tick`. No new state. It is narrow: entries are written only by the engagement phase, so hunting will mostly read KIND_BELIEF. rpg-designer should confirm before PR2; the alternative (a typed first-seen record) moves the hash.
- **Q5. Company verdict without recursion.** **Recommend:** verdict = the pair (`faction_hostile(observer, x)`, `can_eat(x, observer)`); both power-free. Consequence: for a wild observer, neutral bystanders beside a neutral target also count. rpg-designer to confirm.
- **Q6. Which outcomes mean "has fought it"?** `FLED` is an outcome too. **Recommend:** any non-empty `outcomes`; first confirm in `learning.py` / `learning_outcome.py` that a witness entry never gets one.
- **Q7. Parity row for an unwired seam?** **Recommend:** none in PR1; all rows land with PR2.

Related note: A2 (a remembered band on `OpponentModel`) is not built; the build order says M1 reads the current band.


## Designer rulings (override the draft's recommendations)

# rpg-designer rulings on item 2 PR1 (plan 084d4f3f70a7e7a3), relayed verbatim in substance by rpg-planner 2026-12-17
Q1: placeholder band_cuts [16,32,64] OK for PR1 (no reader). The INFO list counts only from COMPILED bodies (gate-world compiler path), not archetype YAML. Per kind: declared power band; each archetype's level-1 true_power from the compiler path; t0 min/median/max true_power by kind in the 7 gate worlds. Expected mismatches (not errors, owner A): spider (small declared, 21 -> medium), human commoners 12.5 (small). Designer sets the final cuts within one round of the compiled list.
Q2 (danger / speed / temperament / group_habit; danger defaults to power unless shown; BALANCE values, go in the register; CAT-PROP-001 may require the other three):
human medium/medium/steady/group; wolf medium/large/steady/pack; goblin small/medium/timid/group; spider medium/medium/aggressive/solitary (danger above power); orc large/medium/aggressive/group; elf medium/large/steady/group; dwarf medium/small/steady/group; undead medium/small/aggressive/group; troll large/small/aggressive/solitary; lizardfolk medium/medium/steady/group; dragonkin extreme/large/steady/solitary (danger above power); slime small/small/steady/solitary; spirit medium/medium/steady/solitary; small_plant_eater small/large/timid/group.
Q4: OBSERVED = observer perceives the other NOW and holds an OpponentModel entry for this individual at any tick. Do NOT test last_updated_tick < state.tick (rewritten every evaluation; phase-order flip). PR body states the limit; a typed first-seen record is C5b's.
Q5: Company = bodies within 4 tiles of the other with the same (faction_hostile toward observer, can_eat observer) verdict as the other AND sharing the other's faction id or species. No relation() call.
Q6: any outcome in the observer's OWN OpponentModel entry, FLED included, counts as fought. Confirm in learning.py / learning_outcome.py that a witness never writes an outcome; if one does, witness entries don't count.
wits_ok: species wits medium or large; undeclared = not ok (per-individual wits is C5b's).
Q3 src/engine/power_judgement.py and parity row with PR2: fine.
