---
status: authoritative
layer: mechanics
authority: P1
audience: agent
last_verified: 2026-08-26
tags: [attribute-progression, xp, leveling, derived-stats, skill-scaling, breakthrough]
related_chapter: 01_entity_anatomy.md
---

# Attribute Progression Contract

Companion sub-contract to `01_entity_anatomy.md`. That chapter covers the biological and physical foundation of entities; this doc gives the exact XP threshold formula, level-up execution steps, derived stat recalculation order, skill advancement scaling, and breakthrough bonus-application rules needed to safely implement or modify progression logic.

---

## Purpose

Define the complete attribute progression law: how entities accumulate XP, when and how level-ups fire, how derived stats are recalculated, how skills scale with attributes, and how breakthrough attribute bonuses are applied.

---

## RPG Meaning

Entities grow through experience. XP is earned by surviving fights, by killing (a bonus on top) and by completing quests. Each level requires progressively more XP (power law). On level-up, entities gain attribute points that are spent at once (each body places its points on strength, vitality, endurance, agility, perception and spirit by its own life) and learn each offered skill whose requirements they meet, whatever their role. All derived stats (HP, ATK, DEF, evasion, readiness_speed, move cost, tactical role) are recalculated deterministically whenever attributes or equipment change.

---

## Inputs

| Field | Type | Description |
|---|---|---|
| `entity.identity.evolution_points` | `int` | Accumulated XP |
| `entity.identity.evolution_level` | `int` | Current level (1–100) |
| `entity.identity.unspent_ap` | `int` | Unspent attribute points |
| `entity.combat.attributes` | `AttributeAspect` | STR, AGI, VIT, INT, WIS, SPI, END |
| `entity.equipment` | `EquipmentAspect` | Equipped items by slot, with durability |
| `entity.identity.learned_skills` | `List[SkillId]` | Known skills |

---

## Core Rules

The numbers in rules 2, 5 and 6 and in the XP Gain Sources table (the curve's base 100, exponent 1.5 and level-0 value 100; the skill unlocks; the combat XP values: fight_xp_base, fight_quiet_ticks, fight_xp_max_opponents, fight_xp_max_factor_sum, kill_xp_bonus, the level and band factor clamps and the band weights) are data: `data/content/progression/progression_settings.yaml`, read through the warmed catalog by `src/content/progression_settings.py`, with no code default (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA). So are the attribute gains (3, 3, 2, 2, 1, 1 x aptitude, their sum the general number of points a level; a kind may have its own, on its species row) and the numbers of the choice (`level_up_choice`). The cap in rule 3 is code.

1. **XP accumulates in `identity.evolution_points`.** It is granted via the authoritative conservation path (`source_kind="COMBAT"` or `"QUEST"`) as an `IdentityUpdate(evolution_points_delta=xp_reward)`.

2. **Level threshold formula:**
   ```python
   XP_required_to_reach_next_level = int(100 * (level ** 1.5))
   ```
   Edge case: `level <= 0` returns 100.

3. **Level cap is 100**, in the evolution phase, which is the one place that grants levels. (This rule stated 99, which only the removed second path enforced.)

4. **Level-ups chain.** The evolution phase grants every level the accumulated XP pays for in one evaluation; XP applied outside it is only counted.

5. **Attribute points per level** are the kind's `points_a_level`, or the general number 12 (the sum of the gains), plus the extra points of the body's birth rank (`01_entity_anatomy.md` "Birth talent"), times aptitude, spent as given (`unspent_ap` is unchanged). The body places all of them itself on strength, vitality, endurance, agility, perception and spirit (base weights 3, 3, 2, 2, 1, 1), by its kind, temperament, taste, remembered fights and flights, recorded wounds and chance, scaled by its wits (`01_entity_anatomy.md` "Level Up Rewards"; divergences 2.326, 2.348, 2.350, 2.351, 2.352, 2.332 and 2.333). No role or kind name is read.

6. **Skills are offered by level and learned by requirement** (`01_entity_anatomy.md` "Level Up Rewards"; divergence 2.331). Any body that meets the skill row's `requires` learns it at a level-up at or above the offering level:
   - From level 2: `power_strike` (medium wits, strength 7)
   - From level 5: `swift_reflexes` (medium wits)
   - From level 10: `fireball` (medium wits, trait `magic_sensitive`)

7. **Stat recalculation is triggered** whenever attributes or equipment change (level-up, AP spend, item equip/unequip, durability break).

8. **Biological pressures are combat-only modifiers** — they do not alter base stat values in `recalculate_combat_stats()`.

---

## Formula / Decision Logic

### XP Gain Sources

| Source | XP Grant |
|---|---|
| Fight survived | `fight_xp_base` (40) × min(Σ factor(opponent, self) over the first `fight_xp_max_opponents` (3) opponents, `fight_xp_max_factor_sum` (1.5); null = no cap), with the levels and bands of the fight's first blow; to a body alive at the start of the tick its fight closes (`FIGHT_XP` transfer, `FightRecordPhase`) |
| Kill (any legal kill) | `kill_xp_bonus` (8) × factor(victim, killer), no cap, at the killing blow (`KILL_REWARD` transfer); on top of the killer's fight XP |
| Quest reward | `evolution_points_delta` from `QUEST` source kind in conservation path |

`factor = clamp(opp_level / own_level, 0.25, 3.0) × clamp(band_weight[opp] / band_weight[own], 0.25, 3.0)`, band weights small 1.0 / medium 1.5 / large 2.25 from the kind's species `power` (1 when undeclared). Rounded half up once per grant, at least 1 when above 0; a base of 0 pays nothing. No role, faction or kind name is read (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; `01_entity_anatomy.md` §5). The values (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL; owner #1045 7407486804 "Land fix, pause pace"): fight_xp_base 40, kill_xp_bonus 8, fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40 (were 25, 50, no cap, 40). A fight grant recomputes as round_half_up(min(Σ base × factor, cap × base)) from its terms and `XpGrant.factor_sum_cap`. Known pace limits (level 3-4 in 5 of 10 crowded and frontier gate cells; survivors at level 2+ 0.783 / 0.738 / 0.302): docs/engine/known_limitations.md, paused until TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK; urban fight supply: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3.

Each combat XP transfer carries its terms (`ResourceTransferIntent.xp_grant`: per opponent the level, band, both factors and the base), so every point traces to a grant. The role-keyed reward classification and its two `CombatUpdate` trace keys were deleted (`TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE`).

### XP Threshold Table

| Level → Next | XP Required |
|---|---|
| 1 → 2 | 100 |
| 2 → 3 | 283 |
| 3 → 4 | 520 |
| 5 → 6 | 1,118 |
| 10 → 11 | 3,162 |
| 20 → 21 | 8,944 |
| 50 → 51 | 35,355 |
| 99 → 100 | 98,503 |

### Level-Up Execution (`EvolutionSystem.evaluate`)

```
1. while level < 100 and points >= XP_required(level): points -= XP_required(level); level += 1
2. growth = choose_level_up_growth(body, settings, world_seed, levels_gained)   # totals by attribute and reasons (rule 5)
3. attribute deltas = int(total x aptitude)
4. the body learns each offered skill whose requirements it meets, asked with the attributes after step 3 (rule 6)
5. the identity update carries level_growth, which the level_up event reports
```

No health is written here. The apply step raises current health by the rise of maximum health and refills stamina (`01_entity_anatomy.md` "Level Up Rewards").

### Attribute Point Allocation Gates

AP spend is validated across two layers, not uniformly "in the apply path" — each gate's actual
current enforcement location (see `DEV-004`, `docs/guidelines/intentional_divergences.md`):
1. `PROG-067`: entity has sufficient unspent AP — enforced in the domain-handler layer,
   `core_actions.py::execute_allocate_ap`, not the apply path.
2. `PROG-068`: attribute name is valid — **not enforced on the live path** (see the corrected
   `PROG-068` entry in `docs/parity_ledger/progression.yaml`).
3. `PROG-069`: aptitude multiplier applied (entity class/species may modify AP efficiency) — **not
   enforced on the live path** (see the corrected `PROG-069` entry in
   `docs/parity_ledger/progression.yaml`).
4. `PROG-070`: attribute value cap of 100 enforced in the apply path, `AttributePatch.apply`
   (`src/engine/patches.py:570-585`).

### Derived Stat Recalculation Order

`LevelingService.recalculate_combat_stats()` executes the following steps in strict order. When
called via `SkillScalingService.get_effective_stats()` (the live apply-path entry point), the
`attributes` argument it receives is **already breakthrough-bonus-adjusted** —
`get_effective_stats()` calls `BreakthroughService.apply_bonuses(active_breakthroughs, attributes)`
first and passes the result in. `recalculate_combat_stats()` itself has no breakthrough awareness;
Step 1 below reads whatever `attributes` it is given.

**Step 1 — Base Attributes:**

The amounts per point for health, attack, defence and dodge are rows in the attribute uses table (Mechanics Bible 01, derived combat stats); the values below are that table's values. Health is cut to a whole number once; attack and defence hold fractions.

```python
max_hp          = base_hp + int((vitality * 2) + (endurance * 0.5))
atk             = base_atk + (strength * 0.5)
def_stat        = base_def + (vitality * 0.3)
evasion         = base_evasion + 0.01 * max(0, agility - 5)      # base_evasion: the data's first chance, 0.05; agility adds at most 0.35
readiness_speed = 10.0 * min(2.0, 1 + p / (p + 49))              # p = max(0, agility - 5)
atk_range       = 1  # default
```

**Step 2 — Equipment Bonuses (non-broken slots only, `durability > 0`):**
```python
atk       += item.properties["atk_bonus"]
def_stat  += item.properties["def_bonus"]
max_hp    += item.properties["hp_bonus"]
evasion   += item.properties["evasion_bonus"]
atk_range  = MAIN_HAND.properties["range"]   # overrides default if present
total_weight += item.weight
```

**Step 3 — Evasion Skill Bonuses (skills whose `effect` is `evasion`):**
```python
for skill_id in sorted(learned_skills):
    if skill.effect == evasion:    # today: swift_reflexes
        evasion += skill.power
```

**Step 4 — Limit of the graze chance:**
```python
evasion = clamp(evasion, 0.0, 0.40)             # after gear and skills
```

**Shares, then wounds (done by `get_effective_stats()` on the sum above):** permanent health earned near death is in the sum; then a share on a stat (a birth trait's, Mechanics Bible 01 "Birth talent") multiplies attack, defence or largest health by 1 plus the share, at most one share a stat, health rounded to a whole number half up; wounds and scars come off after it and are not multiplied.

**Step 5 — Movement Cost:**
```python
move_cost = 10.0   # read by nothing; stays until the saved form changes. Walking time: ch02 section 8
```

**Step 6 — Tactical Role Derivation (with hysteresis):**
```python
scores = {VANGUARD: strength, SKIRMISHER: agility, PROTECTOR: vitality}
new_role = max(scores, key=scores.get)
# Hysteresis: only switch if new_role_score > current_role_score + 5
if scores[new_role] > scores[current_role] + 5:
    current_role = new_role
```

---

## Skill Advancement Scaling

What a skill's strength is before the defence it meets (the blow itself: `02_combat_laws.md` section 1, "Skill Blows"):

| Skill Type | Strength before defence | Defence it meets |
|---|---|---|
| `PHYSICAL` | `atk * skill.power` | `def_stat` |
| `MAGICAL` | `magic attack * skill.power` | magic defence |
| effect `evasion` (swift_reflexes) | never a blow: adds `skill.power` (0.05) to the chance to be only grazed (`02_combat_laws.md` section 1) | none |

A skill's type above is its row's `category`; the rows are `data/content/progression/skills.yaml`. Neither number is cut to a whole number. Magic attack is the body's own magic (the `own_magic` of its stat profile: 8 by default; 11 for a full magic user, 12 for a spirit, 22 for a dragonkin) plus 0.5 per point of intelligence and magic defence 2 plus 0.3 per point of spirit, both from the attributes in effect (class and breakthrough gifts count); neither is stored (Mechanics Bible 01, derived combat stats).

---

## Biological Pressure Interaction with Progression

Biological pressures affect combat multipliers but do **not** alter base stat values in `recalculate_combat_stats()`:

| Pressure | Effect |
|---|---|
| `sleep_debt > 80.0` | `atk_mult *= 0.80` in combat resolution only |
| Hunger = 100.0 (starvation) | 5 damage per tick — no stat reduction on attributes |
| Out of breath (stamina below 10, until 30) | No stat or attack change; a slower step and no skills (ch02 section 8) |

---

## Breakthroughs

`BreakthroughService.REGISTRY` defines 3 breakthroughs:

| Breakthrough | Bonuses |
|---|---|
| `iron_will` | +2 spirit, +2 wisdom |
| `fleet_foot` | +3 agility, +0.05 flat evasion |
| `titan_grip` | +4 strength |

**Current status:** `apply_bonuses(breakthrough_ids, current_attributes) -> AttributeComponent` is
implemented (`src/progression/breakthroughs.py`). It is a pure function: given a set of
breakthrough IDs and a base `AttributeComponent`, it sums each active breakthrough's
`attribute_bonuses` and returns a new `AttributeComponent` via `dataclasses.replace()`. Unknown
IDs are ignored; an empty ID set returns `current_attributes` unchanged.

It is wired into the live effective-stats path: `SkillScalingService.get_effective_stats()`
(`src/engine/rpg_depth.py`) takes an `active_breakthroughs` parameter, calls `apply_bonuses()` on
it before calling `recalculate_combat_stats()` (see Derived Stat Recalculation Order above), and
`ApplyPath._apply_entity_update_to_dict()` (`src/engine/apply.py`) passes the entity's
post-patch `identity.active_breakthroughs` into that call.

**Known gap:** `fleet_foot`'s `evasion_flat: 0.05` bonus is **not applied** — it targets the
derived evasion stat directly rather than `attribute_bonuses`, and `apply_bonuses()`'s signature
(`Set[str], AttributeComponent -> AttributeComponent`) has no channel for a derived-stat bonus.
Only `fleet_foot`'s `attribute_bonuses: {agility: 3}` portion is applied. This is a scoped,
intentional gap (TCK-20260824-BREAKTHROUGH-BONUS-APPLICATION), not a defect.

**Separately unimplemented:** nothing in production/gameplay code constructs
`IdentityUpdate(breakthroughs_add=[...])` — the mechanic that grants a breakthrough (populating
`identity.active_breakthroughs`) is fully wired end-to-end (`IdentityUpdate` → `IdentityPatch` →
state) but is never invoked outside tests (see `TCK-20260808-TRAIT-EXPRESSED-PRODUCER-INVESTIGATION`).
Bonus *application* (this section) is independent of bonus *granting* and does not require it.

---

## Lifecycle

Progression evaluation runs in the **lifecycle systems phase** after combat resolution:
- XP grants are emitted as `IdentityUpdate(evolution_points_delta=...)` from combat/quest resolution
- The evolution phase (`src/engine/evolution.py`) evaluates accumulated XP against the threshold; no other place grants a level
- `recalculate_combat_stats()` is triggered by the apply path (`ApplyPath._apply_entity_update_to_dict`'s `stats_dirty` gate) after any `IdentityUpdate` that modifies `evolution_level`, `attributes`, equipment, `learned_skills`, `traits_add`/`traits_remove`, `breakthroughs_add`, or `class_id_set` (TCK-20260831-CLASS-TIER-BRANCHING — `class_id_set` mutates `class_id` via `IdentityPatch.apply()`, and `ClassTierService.apply_bonuses()` live-recomputes any matching class-tier `attribute_bonuses` on every `get_effective_stats()` call, mirroring `BreakthroughService.apply_bonuses()`)

---

## Mutation Rules

**What changes on level-up:**
- `identity.evolution_level` (raised by one for each threshold crossed)
- `identity.evolution_points` (carry-over XP only)
- Strength, vitality, endurance, agility, perception and spirit (the split of rule 5, times aptitude)
- `identity.learned_skills` (new unlocks appended)
- All derived combat stats (via `recalculate_combat_stats()`)

**What does not change on level-up:**
- `identity.unspent_ap` (no points are granted; points a saved body already holds stay)
- Equipment (unchanged by level-up)
- Biological pressure accumulators (hunger, sleep_debt, stamina)

---

## Edge Cases

| Scenario | Behavior |
|---|---|
| Entity at level cap (100) gains XP | No level-up fires; the evolution phase keeps no XP above the cap |
| XP carry-over meets next threshold | Level-ups chain: every threshold crossed is granted in the same evaluation |
| Attribute reaches cap (100) + AP spend attempted | Gate PROG-070 rejects; unspent AP unchanged |
| Equipment breaks during combat | `durability <= 0` → stat contribution zeroed on next `recalculate_combat_stats()` call |
| Passive skill (`swift_reflexes`) equipped before level-up | Evasion bonus applies in Step 3 of recalc on the next stat recalculation |
| Role score tie (e.g. VANGUARD and PROTECTOR equal) | `max()` returns first matched key — tie-breaking is implementation-defined by dict iteration order |
| Entity has `active_breakthroughs` populated | `apply_bonuses()` sums matching registry `attribute_bonuses` and applies them before `recalculate_combat_stats()` runs |
| `active_breakthroughs` is empty or `None` | `apply_bonuses()` returns `current_attributes` unchanged (no-op) |
| Unknown breakthrough ID in `active_breakthroughs` | Ignored, no error raised |
| `fleet_foot` active | Its `agility +3` is applied; its `evasion_flat: 0.05` is not (unwired, see Breakthroughs section) |

---

## Examples

### Level 3 → 4 level-up

```
Current XP: 523, current_level=3
Threshold for level 4: int(100 * 3**1.5) = int(100 * 5.196) = 519

523 > 519 → level-up fires
new_level = 4
rem_xp = 523 - 519 = 4 XP carry-over
growth = strength 3, vitality 3, endurance 2, agility 2, perception 1, spirit 1 (here: no reason moves a point), times aptitude
offered = power_strike (from level 2 on): learned here if this body lacks it and meets its requirements

IdentityUpdate(evolution_level_set=4, evolution_points_delta=4-523=-519, level_growth=growth)
AttributeUpdate(strength_delta=3, vitality_delta=3, endurance_delta=2, agility_delta=2, perception_delta=1, spirit_delta=1)   # aptitude 1.0
```

### Stat recalculation after leveling STR to 20 (vitality=15, agility=10, endurance=8)

```
Step 1 (base attributes):
  max_hp = 80 + (15*2) + int(8*0.5) = 80 + 30 + 4 = 114
  atk = 10 + 20*0.5 = 10 + 10.0 = 20.0
  def_stat = 5 + 15*0.3 = 5 + 4.5 = 9.5
  evasion = 0.05 + (10-5)*0.01 = 0.10
  atk_range = 1

Step 2 (equipment — iron sword MAIN_HAND durability=100, atk_bonus=5, range=1):
  atk += 5 → 25
  atk_range = 1 (no change from weapon range property)
  total_weight += 3.0

Step 3 (evasion skills — swift_reflexes power=0.05):
  evasion += 0.05 → 0.15

Step 4 (limit):
  evasion = 0.15, inside 0..0.40

Step 5 (movement cost):
  move_cost = 10.0

Step 6 (role — STR=20, AGI=10, VIT=15 → VANGUARD leads):
  scores = {VANGUARD:20, SKIRMISHER:10, PROTECTOR:15}
  new_role = VANGUARD; if VANGUARD_score > current_role_score + 5 → switch
```

---

## Source Areas

| Module | Role |
|---|---|
| `src/progression/leveling.py` | `LevelingService` — threshold formula, XP accounting |
| `src/content/skills.py`, `src/content/requirements.py` | `level_offers`, `learnable`, `meets` — which skills a level offers and whether a body meets what they require |
| `src/engine/evolution.py` | The evolution phase: the one place that grants levels |
| `src/engine/level_up_choice.py` | `choose_level_up_growth` — where the points of the levels gained go, and why |
| `src/engine/rpg_depth.py` | `SkillScalingService` — attribute-driven skill power scaling |
| `src/progression/breakthroughs.py` | `BreakthroughService` — registry + `apply_bonuses()` (implemented) |
| `src/progression/class_tiers.py` | `ClassTierService` — `CLASS_TIER_REGISTRY` lookup + `apply_bonuses()`, live-recomputed from `class_id` every `get_effective_stats()` call (mirrors `BreakthroughService`) |
| `src/progression/evolution.py` | Entity evolution on level cap events |
| `src/systems/lifecycle_systems/` | Lifecycle systems |

---

## Regression Tests

| Test / Group | Verified Law |
|---|---|
| `tests_v2/parity/test_progression_parity.py` | XP threshold formula, level cap, AP grants |
| COMB-082 `test_attribute_synergy_xp_mult` | Wisdom/Intelligence XP multiplier |
| COMB-081 `test_well_rested_effect_application` | Well-Rested buff affects max HP |
| Parity ledger `progression.yaml` | `xp_threshold_formula` (verified), `level_cap_enforced` (verified) |
| Parity ledger `progression.yaml` PROG-067–PROG-070 | AP allocation gates |
| `tests/unit/combat/test_magic_attack_and_defence.py` | A physical skill uses attack and defence, a magic one magic attack and magic defence |
| `tests/unit/progression/test_breakthroughs.py` | `apply_bonuses()` sum/empty/unknown/mixed-ID behavior; parity ledger PROG-024 |
| `tests/unit/core/test_rpg_depth.py` | `active_breakthroughs` wiring through `get_effective_stats()` and the apply path's `stats_dirty` gate |
| `tests/unit/progression/test_class_tiers.py` | `CLASS_TIER_REGISTRY` branching options; `class_id_set` apply-path wiring (`is_noop()`/`merge()`); tier bonus survives a subsequent unrelated `stats_dirty` event; parity ledger PROG-122 |
| `tests/integration/combat/test_class_tier_win_rate.py` | Tier bonus does not decrease average combat win-rate vs. a fixed opponent roster (AC #4) |
| `tests/unit/core/test_rpg_depth.py::TestEffectiveStats::test_readiness_speed_derives_from_agility_two_values` | `readiness_speed` derives from agility, direction-checked (not just inequality) |
| `tests/unit/core/test_rpg_depth.py::TestEffectiveStats::test_readiness_speed_reference_agility_backward_compatible` | Reference/baseline agility (`5`) still yields `readiness_speed == 10.0` |
| `tests/unit/combat/test_readiness_regen.py::test_readiness_speed_survives_apply_path_replace` | PH8 `replace(new_com, ...)` no longer silently drops the derived `readiness_speed`; parity ledger `COMB-318` |

---

## Extension Rules

To add a new skill unlock:
1. Add the level and skill ID to `skill_unlocks` in `data/content/progression/progression_settings.yaml`
2. Add the skill's row to `data/content/progression/skills.yaml` with its `effect` (`blow` or `evasion`) and its `requires` (`[]` for none); a new effect is a new word of `SkillEffect` and the code that reads it, a new sort of requirement a new word of `BodyRequirement`
3. An `evasion` row needs no code: Step 3 of `recalculate_combat_stats()` reads the effect
4. A `blow` row needs no code either; a new `category` formula goes in `SkillScalingService`
5. Add regression tests covering: unlock fires at correct level, stat contribution applies, scaling formula verified
6. Update this doc and `01_entity_anatomy.md` if the skill changes progression gameplay

To add a new breakthrough:
1. Register the ID in `BreakthroughService.REGISTRY` (`src/progression/breakthroughs.py`) with
   an `attribute_bonuses` dict keyed by `AttributeComponent` field name
2. If the bonus targets a derived stat rather than a base attribute (like `fleet_foot`'s
   `evasion_flat`), it will **not** apply automatically — `apply_bonuses()` only sums
   `attribute_bonuses` onto `AttributeComponent`; a derived-stat bonus needs its own wiring
   (currently unimplemented, see the Breakthroughs section's Known gap above)
3. Update the Breakthroughs section's registry table above and `01_entity_anatomy.md`
   Section 5's Breakthroughs subsection
4. Add or update parity ledger entries in `progression.yaml` with a real `test_path`
