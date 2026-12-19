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

# M1 item 2, PR1: power bands in data (S0) and the `judge_power` seam (S1). Plan v2 (design review A-H and designer rulings folded in)

Parent ticket: TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL.

Code was read in this branch after merging origin/main ca6a3f470 (merge 5198f94c7). Nothing was run that imports `src`; the import closure below is a static AST walk of top-level, non-TYPE_CHECKING imports.
Sources: `rpg-designer-item2-build-order.md`; `rpg-designer-item2-pr1-rulings.md`; `rpg-planner-item2-pr1-design-review.md` (A-H); `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md` item 2.
Marks: **[I]** inspected in source, **[F]** inferred (not verified).

## Facts that shape the plan
- [I] `PROPERTY_BANDS` has 3 values (`content/schema.py:72`); the power scale has 4 (extreme = 3). Do not widen `PROPERTY_BANDS`.
- [I] `true_power` = atk + 0.5 def + 0.1 max_hp. `believed_danger_rank` returns 0..3, unknown = 1.
- [I] `src.engine` is above `src.domains`, so the seam lives in `src/engine/` (Q3, accepted).
- [I] **Import cycle (review A), wider than reviewed.** PR2 makes `appraisal.can_overcome` and `tactical_threat.present_threat_terms` call `judge_power`. The seam needs `perceives`, `can_eat`, `faction_hostile` and `perceived_neighbours`, which today reach `appraisal`, `tactical_threat` or `hostility` three ways: directly; through `attacked_me_recently`; and through `perceived_neighbours -> cognition -> world_dynamics -> hostility` (one constant, `HAZARD_GROWTH_TRAUMA_THRESHOLD`). Moving only the verdict functions leaves the third path.

## Steps

### 0. Break the cycle first (own commit; moves code only)
| new leaf module | moved into it | old home |
|---|---|---|
| `src/engine/observed_acts.py` | `attacked_me_recently`, `ATTACKED_RECENTLY_WINDOW_TICKS`, `closed_the_distance`, `coming_for` and their Manhattan helper and range | `tactical_threat` |
| `src/engine/body_verdicts.py` | `perceives`, `source_identity`, `can_eat` with the food-taboo block it needs (`facts`, the taboo caches, `species_pair`, `refuses_body`, `refuses_body_kind`), `is_wild_creature`, `is_engaged`, `faction_hostile` | `appraisal`, `hostility` |
| `src/engine/region_trauma.py` | `HAZARD_GROWTH_TRAUMA_THRESHOLD` (same value) | `world_dynamics` |
- The old modules import the names back, so every current `from ... import` keeps working. `cognition` and `perceived_neighbours` import from the leaves.
- Neither leaf imports `appraisal`, `tactical_threat` or `hostility`. Bodies are moved byte for byte.
- A moved function reads its new module's globals, so test monkeypatches must follow: `test_food_taboos_read_by_the_diet_check.py` (`perceives`, `source_identity`, `get_kind_properties`), `test_perc02a_senses_signals_night.py` (`get_perception_gate`), `test_attacker_outranks_group_target.py` (the window). Patch target only; no expected value changes. [F] there may be more; the run finds them.
- `registries/mechanisms.yaml` cites `tactical_threat.py::coming_for`, `hostility.py::is_engaged`, `appraisal.py::perceives`: repoint those three. rpg-planner owns that content, so approving this plan covers them.

### 1. Settings family (S0)
- New `data/content/strategy/power_settings.yaml`, one record: `band_cuts: [16, 32, 64]` (PLACEHOLDER, Q1), `band_step: 1.5` (PLACEHOLDER), `basis_confidence: {observed: 0.7, fought: 0.9, kind_belief: 0.4}` (PLACEHOLDER, no M1 reader), `condition_fraction: 0.5`, `company_radius_tiles: 4`, `company_min_bodies: 2`.
- `PowerSettingsDefinition` in `content/schema.py`: exactly 3 finite, positive, strictly increasing cuts; `band_step` > 1; confidence keys exactly the three bases in [0, 1]; radius and min bodies ints >= 1.
- `content/repository.py` family spec, dict and lookup map; `content/matrix.py` entry with `evidence_tests`; `_registries_by_kind`; one row in `docs/mechanics/content_usage_matrix.md`.
- `content/power_settings.py`: frozen `PowerSettings`, `power_settings(catalog=None)`, `PowerSettingsError`, `band_of(power, cuts)`; no code default (pattern: `content/pursuit_settings.py`).
- (G) The company radius has one home, the data record; `THREAT_RANGE` is not reused. Distance is Manhattan.
- The "under half hp" line is data (`condition_fraction`, N3), not a constant in the seam.

### 2. Kind fields (S0)
- `SpeciesDefinition`: optional `danger` (small/medium/large/extreme; absent = the kind's `power`), `speed` (small/medium/large), `temperament` (timid/steady/aggressive), `group_habit` (solitary/group/pack), each validated.
- `data/content/living/species.yaml`: the designer's Q2 table, all 14 species. `danger` is written only where it differs from `power` (spider medium, dragonkin extreme).
- After filling, add `speed`, `temperament`, `group_habit` to `_missing_kind_properties` (CAT-PROP-001).

### 3. Level-1 band list (S0; per ruling Q1)
- **A one-time script replaces the `CAT-BAND-001` validator rule** of v1: the ruling counts compiled bodies only, and a rule inside `validate()` would also change assembly warning counts.
- A script under `/mnt/data2/rpg-measure/power-bands/` (not in the repo), own host slot, compiles the 7 gate worlds and lists: declared power band per kind; each archetype's level-1 `true_power`; t0 min/median/max by kind per world. Mismatches go to rpg-designer; none is a failure. Expected: spider, human commoners.
- The 7 worlds are [F]: the 7 with `merchant_caravan` (investigation.md); the script prints the list.

### 4. Typed shapes (S1), `src/engine/power_judgement.py`
```python
class PowerBasis(str, Enum): OBSERVED, FOUGHT, KIND_BELIEF
@dataclass(frozen=True, slots=True)
class PowerJudgement:
    perceived_band: int      # 0..3
    own_band: int            # 0..3
    can_overcome: bool
    basis: PowerBasis
    confidence: float
    base_band: int = 0             # (B) the logged inputs: the verdict can be recomputed from them
    condition_delta: int = 0
    company_count: int = 0
    own_base_band: int = 0
    own_condition_delta: int = 0
def judge_power(observer, other, state, *, settings: Optional[PowerSettings] = None,
                perceived: Optional[Sequence[EntityState]] = None) -> PowerJudgement   # (H); perceived = N5, the caller's uncapped set
```
Not stored, not serialised: no new durable state.

### 5. Logic (S1), pure read
- `seen = perceives(observer, other, night=is_night(state.world_time), tick=state.tick)`, computed once.
- `wits_ok`: species `wits` is medium or large; undeclared is not ok.
- Basis, in order: FOUGHT if `wits_ok` and the observer's own `OpponentModel` for this individual has any outcome (FLED included; a witness never writes one, [I] investigation.md); else OBSERVED if `wits_ok` and `seen` and that entry exists, **written at any tick** (D, Q4); else KIND_BELIEF.
- `base_band`: OBSERVED/FOUGHT = `band_of(true_power(other))`, read only inside that branch; KIND_BELIEF = `believed_danger_rank`.
- (C) `condition_delta` = -1 only if `seen` and `other.combat.hp < max_hp * condition_fraction`.
- Company, only if `seen` (an unperceived body's position is not read either): bodies, not the observer and not `other`, among the observer's perceived neighbours, within `company_radius_tiles` of `other`, with the same `(faction_hostile(observer, x), can_eat(x, observer))` pair as `other`, **and** sharing `other`'s faction id or species (Q5). No `relation()` call. +1 if `company_count >= company_min_bodies`.
- (E) Determinism: call `perceived_neighbours(observer, state, max_targets=len(state.entities))`, so no saliency cap applies and the count does not depend on order. Its radius stays the default 10 tiles from the observer. **For the designer check:** this counts every perceived body, not the 5 most salient.
- `perceived_band` = clamp(base + condition + company), clamped once. `own_band` = clamp(own base - 1 if own hp under half). `can_overcome = own_band > perceived_band`.
- Move `opponent_subject_key` from `combat_engagement/phase.py` to `memory_store.py` and re-export it.
- Module imports: the leaves, `perceived_neighbours`, `domains.combat_engagement` (`power`, `memory_store`), `cognition.common_knowledge`, content and core. Never `appraisal`, `tactical_threat`, `hostility`.

### 6. Register and ticket
Entry beside D-11 in `docs/plans/deferred_tuning_decisions_register.md`: cuts, step, confidences and the Q2 kind values (BALANCE). No Bible chapter, parity or divergence edit: no behaviour changes; parity rows land with PR2.

### 7. PR body and gates
PR body states the Q4 limit (OBSERVED needs only perception now plus any earlier entry; a typed first-seen record is C5b's) and the moved functions. Gates: test_plan.md. `graphify update .` is skipped in a worktree.

## Scope guards
- No caller of `judge_power`. The decision functions that PR2 changes keep their bodies; step 0 only moves code.
- No KindExperience, no `OpponentModel` field, no new durable state.
- No edit to `apparent_power`, `OpponentPerceptionService` or the self estimate.
- No faction, species or `kind` name test inside the seam.
- The wolf-vs-wounded-person strict xfail stays.

## Known PR2 risk (not solved here)
`can_overcome`, `appraise` and `present_threat_terms` take no `state`; PR2 has to pass it down to them.

## PR2 open decisions (PR1 fresh-eyes review, rpg-planner ruling)

Decide each in the PR2 plan, with a test on a real contextual pair, not a monkeypatched `faction_hostile`.

1. Company uses `faction_hostile`, which depends on engagement and distance: for a contextual threat or intruder pair the other body reads hostile once engaged while its idle pack does not, so the company bonus can vanish in the fight and `can_overcome` can change when a target is picked.
2. `perceived_neighbours` includes a body that recently hit the observer even when the sense gate fails; `judge_power` uses `perceives` only, so that attacker is judged unseen and a felt-hit companion is not counted.
3. A FLED outcome alone gives the FOUGHT basis, so the true band is read while the other is unperceived (the plan includes FLED).
4. `perceived=` is not checked: callers must pass an uncapped perceived list.

Designer rulings on 1-3 (via rpg-planner); they are PR2 decisions, not PR1 code:
- D1 (point 1): one context for every body counted, the target included: `combat_engaged=False`, at the target's distance from the observer (a `faction_hostile` form taking an explicit context). Test: the same scene judged before and after the observer picks the target gives the same `company_count`.
- D2 (point 2): a felt-only body is not observed: no OBSERVED, condition or company. Exclude it explicitly by "passes `perceives`", not by relying on `faction_hostile`. An unseen felt-hit attacker still gets KIND_BELIEF; an "unknown kind" belief is C5b.
- D3 (point 3): FLED alone as FOUGHT is intended (designer 12-17 Q6); keep 0.9, no new condition. The base reads the current `true_power`, not a remembered one; a remembered snapshot is C5b's typed record.
None changes a band or a data value.

PR2 also binds `judge_power` under `combat_engagement`, splits predation pairs and avoid reasons by human role (merchant, blacksmith; expect more flight from them), checks that a goblin warlord is underrated until observed, and accounts for levels moving bands. `goblin_warlord` sharing `warlord_base` stays as it is (designer fyi).

## Acceptance criteria -> tests
| criterion | tests |
|---|---|
| cuts and step live in data, validated, no code default | C1-C6 |
| every placed kind declares its bands | K1-K3 |
| level-1 mismatch is a list, not a failure | the script output (step 3) |
| a tie is no; spec cases | J1-J5 |
| wits and exposure gate the true band | J6-J9 |
| company, condition, logged inputs | J10-J17 |
| no cycle | I1-I2 |
| the seam writes nothing, no caller, no hash move | A1-A4, hash run |
The ticket's "appraisal reads only bands" is PR2, not PR1.

## Reuse
`power.true_power`; `common_knowledge.believed_danger_rank`; `perceived_neighbours`; the moved verdicts; `calendar.is_night`; `species_of`; `behavior_consumers.get_kind_properties`; the settings pattern of `content/pursuit_settings.py` and its test.
