---
status: authoritative
layer: mechanics
authority: P0
audience: developer
last_verified: 2026-08-28
---

# Chapter 1: Entity Anatomy

This chapter defines the biological, physical, and developmental laws that govern every actor within the simulation. 

---

## 1. Core Attributes
Every entity possesses nine core attributes that scale from **1 to 99**. These attributes are the foundation for all derived combat and survival stats.

| Attribute | Impact |
| :--- | :--- |
| **Strength (STR)** | Physical damage and carrying capacity. |
| **Agility (AGI)** | The chance to be only grazed (evasion) and quickness (readiness a tick). It does not change walking speed. |
| **Vitality (VIT)** | Maximum Health (HP) and Physical Defense. |
| **Endurance (END)** | Maximum Stamina and HP scaling. |
| **Intelligence (INT)** | Magic attack; mana/skill efficiency. |
| **Spirit (SPI)** | Magic defence and magical recovery. |
| **Wisdom (WIS)** | Healing quality and tactical decision-making. |
| **Perception (PER)** | World discovery: how far the senses reach. |
| **Charisma (CHA)** | Social influence and trade prices. |

---

## 2. Derived Combat Stats
Combat stats are recalculated whenever attributes or equipment change.

### Primary Formulas

**Source of the amounts:** what an attribute point gives in health, attack, defence and dodge is a row in the attribute uses table, one content file read through the warmed catalog with no amount in code. A row names the attribute, what it changes and how. The one way today, "adds", gives the amount per point for the points above where counting starts (0 or 5), and at most the row's limit if it has one. A wrong name or number stops the load. Health is cut to a whole number once, after its rows are summed; attack and defence hold fractions. The amounts below are the table's values.

```python
# Health & Stamina
Max_HP = base_hp + (vitality * 2) + int(endurance * 0.5) + gear_hp
Max_Stamina = 100.0 + 5.0 * max(0, endurance - 5)

# Offense & Defense
Attack = base_atk + (strength * 0.5) + gear_atk
Defense = base_def + (vitality * 0.3) + gear_def
Evasion = clamp(base_evasion + 0.01 * max(0, agility - 5) + gear_evasion + skills, 0, 0.40)   # chance to be only grazed (ch02 section 1)
Readiness_Speed = 10 * min(2, 1 + p / (p + 49)) / pace   # p = max(0, agility - 5); pace: of the body's normal attack

# Movement: nothing reads Move_Cost any more; it stays in the saved form until a later change of that form. Walking time is the walking clock (ch02 section 8).
Move_Cost = 10.0

# Reach
Range = with a worn, unbroken MAIN_HAND weapon: the reach of the normal attack's row, else the weapon's; with none: base_range
```

**The order of bonuses**, each line working on the result of the one before:

1. the base of the body's kind, the attribute amounts and the gear;
2. permanent health earned by surviving near death;
3. **a share on a stat**: attack, defence or largest health is multiplied by 1 plus the share (today only a birth trait gives one; see "Birth talent"). Until gear gives shares too, two shares on one stat are refused. Attack and defence keep their fractions; health is rounded to the nearest whole number, halves up. Attack and health never fall below 1; a defence of 0 stays 0;
4. wounds and scars, whose amounts are therefore never multiplied.

**Normal attack rows** (which row a body strikes with, and what it does: chapter 02, "The ordinary blow"). A row holds an id and a display name; the weapon types it is for (a basic row one, a special row one or more; `none` is the bare body); whether it is special; its sort; an optional reach; strength; pace; and damage tags, which are a mark with no effect. An archetype names its special attack or none, and nothing about it is stored on a body.

**The senses** (divergence 2.350; owner #1093 8171585807). One more row of the same table, from perception above 5; it takes nothing away:

```python
Sense_Reach = 1 + min(0.25, 0.01 * max(0, perception - 5))     # the senses divide a distance by this before the fall-off; touch keeps the real distance
```

At perception 5 or below a body senses exactly as before. At night a person sees another at 6.5 tiles at perception 5, 7.2 at 15 and at most 8.1. The ten tiles anybody looks around for a place do not grow.

**Magic attack and magic defence** are not stored: they are worked out when a blow is chosen and when it lands, from the attributes in effect (the body's own plus what its class and breakthroughs give).

```python
Magic_Attack = own_magic + (intelligence * 0.5)     # no strength, no weapon
Magic_Defense = 2 + (spirit * 0.3)          # no vitality, no armour
```

The amounts per point are rows of the attribute uses table. `own_magic` is the body's own magic: a field of the stat profile its archetype names (8 for most; 11 for a full magic user, 12 for a spirit, 22 for a dragonkin), looked up when asked and never stored on a body. A body without an archetype, or whose archetype names no stat profile, starts from the first magic attack of the numbers of a blow (8). That number and the first magic defence are one content record of the numbers of a blow; a missing or wrong number, there or in a stat profile, stops the load. Which blow uses which: chapter 02, section 1.

Attack, Defense and their two base terms hold fractions: nothing on the way from the attributes to the damage sum cuts them, so a point of strength is
always 0.5 more attack and a point of vitality 0.3 more defence. Only the final damage is cut to a whole number (ch02 section 1). The derivation ends
with one rounding to six decimals against computer noise. Health stays whole. Pages and the hit report show one decimal at most; the review record keeps the full number.

`base_range` is the body's own reach, written at spawn beside the base terms below and taken from the rows again at
every recompute of the derived numbers: the reach of its normal attack's row for the empty hand. Only a body without
an archetype keeps the one it has (at spawn, the reach its stat profile declares, 1 if none). A worn weapon's reach
replaces it only while worn; taking it off, or the weapon breaking, gives the own reach back. It is left out of the
canonical dict when it is 1. A state restored from before the field takes the row's reach, 1 for a body without an
archetype, and its reach and readiness speed are worked out again once, as a change of gear does.

**Putting on carried gear.** A worn slot is a reference to an item in the bag, so wearing adds and removes no item. A body with nothing to
compare (no danger, no chosen fight in view) and no meal at hand puts on the one carried weapon or armour that gains most over what is worn
there, one item per act (reflex `EQUIP_CARRIED`; no goal bids on it). It takes time (divergence 2.369): the row its item names
(`put_on_weapon` 5 ticks, `put_on_armour` 20, quicker with agility, `data/content/actions/action_rows.yaml`), the piece is worn after the last
tick, a hit of 10 points or over 5% of health stops it with nothing lost, it does not begin under blows (a skill's longer range and a wall
between are not looked at), and it neither needs nor empties the readiness bar. By the words of its row a new plan does not stop it
(`stopped_by` leaves out `new_plan`), a call for help does, and it is not begun on land that takes health (`not_begun: harmful_land`); the
body also begins nothing while it answers a danger report. Stamina comes back meanwhile. Who can is the body model's `equipment_slots`;
the gain must exceed its `wear_min_gain` (`data/content/living/body_models.yaml`). An empty slot scores 0, so equal items never trade places.
A broken slot takes nothing, because durability belongs to the slot. The change is applied only if the item is in the bag at apply, and a slot
is cleared when the last unit of its item leaves the bag.

**What a weapon is worth** in that score is what the body's normal attack with it would do: the Atk of the row's sort (with the weapon's own
Attack, if physical) times strength over pace, less the same number for the empty hand. A plain weapon is so worth its Attack. A weapon whose
reach is shorter than the longer of the body's own reach and its special attack's loses the body model's `wear_reach_loss` per tile lost,
carried or worn alike: at 6, a reach-3 body leaves a plain sword worth 12 or less in the bag. A longer reach earns nothing.

`base_hp`, `base_atk`, `base_def` and `base_evasion` are per-entity durable state on the combat
component, written once at spawn and never mutated afterwards. A stat profile declares the FINAL
spawned stat, so for a profile-spawned entity each base is the residual `spawned stat - attribute
contribution` (it may be negative); entities built without a profile keep the generic baseline
`100 / 10 / 5 / 0.05`. `base_evasion` is no residual: it holds the first graze chance of the data, and agility counts from birth. Near-death hardening (surviving a combat hit at or below 10% of max HP) adds its permanent max-HP grant to a separate
`permanent_max_hp_bonus` accumulator, which enters `Max_HP` as a plain additive term. The recalculation
is the sole definition of the four derived stats; the formulas above are unchanged. The recalculation
is currently unreachable in corpus play and must not be activated before spawn and derivation agree on
`Move_Cost`, attack range, readiness speed and tactical role (see parity ledger `PROG-127`).

Limits (TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH): attack range now agrees between spawn and recalculation.
`Move_Cost` agrees too, at 10.0; a saved body may hold an older derived value until its next recalculation.
A campaign survivor is rebuilt from a carry-forward record that holds no reach, so it comes back with reach 1
unless a weapon it wears states another.

### Tactical Role Selection
An entity's `TacticalRole` is derived from its highest attribute. To prevent "flickering" between roles, a **5-point hysteresis** is applied.
*   **VANGUARD**: Derived from **Strength**.
*   **SKIRMISHER**: Derived from **Agility**.
*   **PROTECTOR**: Derived from **Vitality**.

---

## 3. Class Registry
Base stats for the standard entity classes.

| Class | ID | Base HP | Base ATK | Base DEF | Starting Gear |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Novice** | `NOVICE` | 100 | 10 | 5 | None |
| **Warrior** | `WARRIOR` | 150 | 15 | 10 | Iron Sword, Leather Armor |
| **Mage** | `MAGE` | 80 | 20 | 2 | Wooden Staff |
| **Rogue** | `ROGUE` | 100 | 12 | 5 | Iron Dagger |

---

### Identity Fields: Kind, Occupation, Role (M1, TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD)
An entity names what it is and what it does in three separate fields:
- **`EntityState.kind`** is the species id (an id in `data/content/living/species.yaml`). It is set once at build and is never renamed in a run.
- **`IdentityComponent.occupation`** (optional string) is the role label of the body (`worker`, `guard`, `merchant`, `world_boss`). It is a display label (owner decision 50: role names stay as display labels only). The end state is the label the content gave the body, with none for a newborn; step 2 holds the end state back (below).
- **`IdentityComponent.role`** (`EntityRole`) is the coarse legacy enum. It is unchanged and is being retired.

Step 2 (this change) adds `occupation`. Every writer sets it to the exact string it writes to `kind` (so, on the classic world compiler's path, the role string; on the archetype path, the species), which lets step 3 move the label readers onto it without changing behaviour. It is carried by the campaign survivor rebuild and the entity copies and shown next to `kind` by the presenter; `species_of(entity)` is the one way to read a species. The true labels (the archetype's role or profession id, none for a newborn or a camp offspring) arrive in step 4, together with `kind` becoming the species on every path. Step 3 moves every reader's label compare off `kind` onto `occupation`, with the same literal (the hero, boss, lair-occupant, stronghold, goblin_raider and party-role labels, the spawn-cadence and boss label sets, and the territory-rate table), so step 3 changes no behaviour. A body without a label leaves `occupation` out of its canonical form.

Step 4 (the behaviour step; divergence 2.208) makes `kind` the species id on every build path and writes the label into `occupation`. The classic compile (with a content context) writes the population's declared species and its role label; the archetype and `WorldEntitySpawner` paths write the archetype's `role_id` (else `profession_id`); a newborn inherits the parents' species and has no occupation; a camp spawn writes the camp's species and its spawn label; a boss body is the named non-living kind `world_boss`. A writer that has no species to declare is refused (`SpeciesNotDeclaredError`), never defaulted, and `species_of(entity)` reads `kind`. Humanoids pair and inherit by species. The context-less classic compile keeps the legacy path (kind = the role label) until stage 4b.

A body's occupation follows its work during a run (item 8 stage 8a; divergence 2.282, parity STRAT-375). A job change (`CHANGE_OCCUPATION`) and coming of age write `IdentityUpdate.occupation_set` with a content role id, and `role_set` with the `legacy_engine_role` that same role declares, never the other way round. The role is the one that declares `open_job: true` in `data/content/social/roles.yaml` for the chosen legacy role (`shopkeeper`, `worker` and `guard`; read through `open_job_of`, `src/content/open_job.py`). Two open jobs for one legacy role are a content error (CAT-REL-021), and neither is picked. With no open job, neither field is written. Nothing else of the body changes: no stats, inventory or cognition profile comes from the new role.

---

## 4. Biological Laws (Decay & Needs)
The simulation tracks biological "Pressures" that degrade over time.

### Passive Decay Rates
| Need | Decay (per tick) | Max Value | Penalty Threshold |
| :--- | :--- | :--- | :--- |
| **Hunger** | `+0.1` base per tick, scaled by the kind's need profile (`humanoid_survival` is "low": `+0.05`, owner decision 33) | 100.0 | **85.0**: Weakened (stamina and readiness recover at half rate, attack x0.8). **95.0**: Starving (1 HP lost every `round(6000 / max_hp)` ticks, so a full-health body dies about 6000 ticks, 2.5 days, after the line) |
| **Sleep Debt** | `+0.05` (scaled by the kind's need profile) | 100.0 | **80**: Weakened (recovery at half rate, attack x0.8). **98**: Collapse (the subject falls asleep where it stands, takes no action until its debt is below the wake line, and loses no health: owner decision 41) |
| **Stamina** | `-1.0` a walked tile, `-6.0` a run tile | `Max_Stamina` | **Below 10, until back at 30**: Out of breath (ch02 section 8) |

### Staged Sleep Debt (SURV-02, owner decision 41)
Lack of sleep ends in collapse, never in lost health. The stages derive from `sleep_debt` alone (no extra state) and are tuned in one table, `src/engine/sleep_debt.py::SLEEP_DEBT`:
- **Weakened** (debt above 80, the pre-existing EXHAUSTION line): stamina and readiness recover at half rate (the worse of the hunger and sleep stages decides, they do not compound) and attack is x0.8.
- **Collapse** (debt 98 or more, the pre-existing drain line): the subject's decision is a held `SLEEP` where it stands (a walk in progress stops); it takes no other action and can be attacked. **While asleep (a collapse, a rest in place, a rest at a bed) the debt falls per tick at twice the kind's own accrual rate** (people 0.1 against 0.05), and the sleep is held until the debt is below the wake line, the rested debt 5 (data, `activity_settings.yaml`; owner #1093 7652019492, divergence 2.267; before it was SURV-07's onset, about 59); then the subject decides (decision 32). A sleep that ends because the body is rested completes its current fatigue project in the same tick (STRAT-371). A collapse from 98 lasts about 930 ticks (about 9 hours). No health is lost to lack of sleep, so `PassiveDeathCause.SLEEP_DEPRIVATION` is no longer written. A bed still improves quality and has no separate rate; the bed reach is 30 tiles (designer-ruled).

### Natural Healing (owner decision 42, memo row 65)
Every living body heals a little all the time, wherever it is. A body of `max_hp` regains 1 HP once every `round(9600 / max_hp)` life-due ticks awake and once every `round(4800 / max_hp)` ticks in a held `SLEEP` or `REST` (a collapse included) or an awake rest to heal (which also returns stamina at the resting rate and pays off no sleep debt), staggered by entity id, so a body of any size is whole again in about 4 days awake or 2 days resting. It follows the staged-starvation and sleep-debt stages: no healing at or past the starving line (hunger 95), half speed while weakened by hunger or by sleep debt (the worse of the two decides). It is derived from `hp`, `max_hp`, `hunger`, `sleep_debt` and the task (no new state) and tuned in one table, `src/engine/natural_healing.py::HEALING` (named placeholders; per-kind rates come with M1's body properties). **The ground of a town heals nobody (divergence 2.360):** a hurt body on a town tile regains exactly what it would regain anywhere else, whoever it is and whatever it does there. A paid inn rest and a level-up still heal as before. Health never exceeds `max_hp`: the combat patch writer clamps every update (`hp_delta` and `max_hp_delta` together) to `min(max_hp, max(0, hp + hp_delta))`, so no source of healing (a paid rest, a level-up) can lift a body past its maximum.

### Staged Starvation (SURV-02, owner decision 36)
Past the hunger line a person weakens first and loses health only slowly. The stages derive from `hunger` alone (no extra state) and are tuned in one table, `src/engine/starvation.py::STARVATION`:
- **Hungry** (hunger above 70): no effect of its own. A rule that halves a hungry body's limits on goals, leads and worries was written but never runs; it is not in the game.
- **Weakened** (hunger 85 and above): stamina and readiness regeneration run at half rate and the attack multiplier is 0.8 (a `STARVATION_WEAKENED` trace; it compounds with `EXHAUSTION`, 0.8 x 0.8 = 0.64). No health is lost.
- **Starving** (hunger 95 and above): 1 HP is lost once every `round(6000 / max_hp)` life-due ticks, staggered by entity id. Death lands 4800 to 7200 ticks (2 to 3 days at 36 seconds a tick) after the line for a full-health body and sooner for a hurt one. Eating drops hunger and ends each stage.

### Death Attribution (Same-Tick Causes)
**Losses settle before heals.** A tick takes a body's losses first, in phase order: hits, then the land, then hunger. If they reach the health the body started the tick with, it is dead at 0 HP and no heal of that tick counts (a bed, natural healing, a level-up, a vitality point). If they leave health, the heals land, up to `max_hp`. One rule decides it for every cause (`src/core/health_rule.py`), so a body its losses kill never holds health, and a body at 0 HP is never alive. Old age is no hit: the lifecycle ends the life on that tick, so the body is dead at 0 HP like any other, with no damage, attacker or violent effect of its own (`TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE`).

A death records exactly one `death_reason`: the first cause, in declared pipeline phase order, whose own effect was sufficient to take the subject from `hp > 0` to `hp <= 0`. Combat resolves before world dynamics, so:
- If a combat outcome alone reached 0 HP (`KILL` or terminal `DEFEAT`), its classification stands (`COMBAT` or `DEFEAT`). Same-tick hazard drain applied afterwards is recorded as an exposure event, not as a cause of the death.
- If combat damage alone did not reach 0 HP and hazard drain then did, the death records `HAZARD`. The earlier combat damage stays traceable through its own events as part of the accumulated condition.
- Hazard drain can cause death only where `EnvironmentService.calculate_hazard_drain()` returns a nonzero drain after the subject's immunities.
- Hunger's 1 HP is applied after the hits and the land of the same tick: a body they leave above 0 HP and hunger then empties is dead on that tick, of `STARVATION` (`intentional_divergences.md` §2.291).
- A starved body is ruled dead on the tick after hunger empties it, and its corpse is made then, after its heir has taken what it can (ch05, Succession). For that one tick it lies dead with its goods and no corpse.
- Hits that are only lethal together are judged in phase order against the health left after the earlier ones: the hit that takes the body from `hp > 0` to `hp <= 0` is the cause (`intentional_divergences.md` §2.255).
Basis: world rules CAUSE-03, CAUSE-06, LIMIT-04, BODY-07 (`docs/world_rules/`). Declared by `TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND`.

### Death Record (Typed, Durable)
Every death also writes one durable `LifecycleComponent.death_record` (`DeathRecord`: `cause`, `tick`, `last_attacker_id`, `hazard_kind`), written only by the lifecycle resolver on the tick it records `death_reason` and applied through the authoritative path. `cause` is the typed `DeathCause` reading of `death_reason` (`COMBAT`, `DEFEAT`, `HAZARD`, `STARVATION`, `SLEEP_DEPRIVATION`, `OLD_AGE`; `UNKNOWN` is a catch-all that must stay at zero). `hazard_kind` is the hazard kind of the region the body stood in, set only for a `HAZARD` death. `last_attacker_id` is the most recent hit at any time before death; recency is not recorded: a hazard or starvation death 2000 ticks after a scratch still names that attacker, and a body nothing ever hit names none. The body remembers it in `CombatComponent.last_attacker_id`, written only by a damaging hit (a hazard drain or a hit that took no hp leaves it). Both fields are in the canonical state. Where each lost hp went (hit, hazard drain, starving drain) is an observability record, not state: the starving drain is taken inside the apply path's passive branch and no update carries it (`src/observability/death_ledger.py`). Declared by `TCK-20261014-EVERY-DEATH-CARRIES-A-TYPED-CAUSE-RECORDED-AT-DEATH`.

### Stamina Service
*   **Blow Cost**: 5 a plain blow, 10 an area blow (`data/content/combat/blow_settings.yaml`); a skill's cost is on its own row.
*   **Work Cost**: heavy harvest and the paid shift cost 0.2 a tick, every other action 0 (`stamina_per_tick`, `data/content/actions/action_rows.yaml`). Nothing comes back while a priced action runs. A body that cannot pay the whole length does not start it. The load stops when the smallest full pool cannot pay a row over its longest length, or when a price is above 0 and below the change the update compactor drops (0.1).
*   **Regeneration**: `min(rate, headroom)`, 2.0 per tick, 8.0 when resting, and holding a tile counts as resting (`stamina_return_per_tick`, `stamina_return_at_rest_per_tick`, `data/content/actions/action_settings.yaml`); half while weakened by hunger or sleep debt.
*   **When nothing comes back**: while a priced action runs, and, for a body with no act but a strike, while the readiness bar is not full (the time between two blows; ch02 section 7, divergence 2.367). A sleeping body gets it back although sleep takes the bar.
*   **Movement**: walking costs 1 a tile and never tires a rested body (bar full), because a body takes at most one tile a tick and the weakest wins back 1 a tick. While the bar is short of full nothing comes back, so a step walked then is not won back. Running costs 6 a tile.

---

## 5. Progression & Growth
Entities grow by accumulating Experience Points (XP).

**Source of the values:** the curve's numbers, the combat XP values (fight XP, the kill bonus and their factors) and the level-up gains (the skill unlocks, attribute gains, and the numbers of the choice) are data: `data/content/progression/progression_settings.yaml`, read through the warmed catalog by `src/content/progression_settings.py` with no code default (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA, owner #1045 7367991071). A kind's own points a level are on its species row. The values below are those files' values. The level caps are still code.

### Combat Experience (fight XP and the kill bonus)
Since levelling step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; owner #1045 7367991071, Q1 A), combat XP has two sources, and both read properties of the two bodies, never a role, an occupation, a faction or a kind name:
*   **Fight XP:** a body that dealt or took at least one damaging blow (damage > 0, not rejected) takes part in a fight. Its fight ends when `fight_quiet_ticks` (40) pass with no blow, or when every opponent in it is dead, inactive or gone. A body **alive at the start of the tick its fight closes** gains `fight_xp_base` (40) × min(the sum of the factors of its first `fight_xp_max_opponents` (3) opponents in first-blow order, `fight_xp_max_factor_sum` (1.5)). The cap holds one fight's pay to at most 1.5 × the base however many or how strong the opponents were; `fight_xp_max_factor_sum: null` is no cap. A body that dies before its fight closes gains none. The record is `CombatComponent.fight_record` (state.py `FightRecord`): opened by the first blow, extended by each blow, closed by `FightRecordPhase` (src/engine/pipeline_phases/fight_record.py, every tick, just before `resource_transactions`).
*   **Kill bonus:** the killer gains `kill_xp_bonus` (8) × factor(victim, killer) on top, with no cap of its own, at the killing blow (every kill site: attack, skill, multi-attack — the first attacker —, AOE primary and splash). Any legal kill pays; there is no reward category or relation gate on XP.
*   **The factor:** `clamp(opp_level / own_level, level_factor_min, level_factor_max) × clamp(band_weight[opp band] / band_weight[own band], band_factor_min, band_factor_max)`, with the levels clamped to [0.25, 3.0] and the band weights small 1.0, medium 1.5, large 2.25 clamped to [0.25, 3.0]. The band is the kind's species `power` (data/content/living/species.yaml); an undeclared band on either side makes that term 1. A fight grant uses the levels and bands as they were at the first blow (the opponent's and the body's own, copied into the record); the kill bonus reads both bodies at the killing blow.
*   **Rounding and the trace:** a fight grant's amount is `round_half_up(min(Σ fight_xp_base × factor, fight_xp_max_factor_sum × fight_xp_base))`, a kill grant's `round_half_up(kill_xp_bonus × factor)`; each grant carries its terms and, on a fight grant, the cap in force (`XpGrant.factor_sum_cap`), so the amount recomputes from what it carries. Half up (`floor(x + 0.5)`), once per grant; at least 1 when the unrounded amount is above 0. A base of 0 (`fight_xp_base: 0` or `kill_xp_bonus: 0`) pays nothing and emits no XP, which is the data-only switch-off.
*   **Values (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL; owner #1045 7407486804 "Land fix, pause pace"):** fight_xp_base 40, kill_xp_bonus 8 (kept at round half up(0.2 × fight_xp_base)), fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40 (were 25, 50, no cap, 40: levelling step 3's interim), measured on the gate's 15 cells, round I1 (tabulation sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363). One kill is no longer a level: no body reaches level 2 within its first fight (was 42). Known pace limits, paused until the fight-supply work (TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK): the level 3-4 target is met in 5 of the 10 crowded and frontier cells (need 7), because 4 of the 5 short leaders, with 6-10 fights survived, die between t2168 and t2636 still at level 2; urban s42's leader dies at t301 at level 1; fighting survivors at level 2+ are 0.783 / 0.738 / 0.302 (crowded / frontier / urban), a bar rpg-designer found mis-specified (read 09613b52). Revert: `fight_xp_max_factor_sum: null` with 25 / 50.
*   **Path:** both are `ResourceTransferIntent`s (`FIGHT_XP`, `KILL_REWARD`) carrying their terms (`XpGrant`), resolved by `resource_transactions` into `evolution_points`, then levelled by `evolution` in the same tick. Raw workers cannot emit either kind. Neither creates coin (`02_combat_laws.md`, "Kill Rewards").

### Lesson Experience
A lesson (chapter 04 section 19) gives at most the data amount (`data/content/strategy/strength_settings.yaml`), in a `LESSON` transfer beside its price, under the same rested multiplier as any XP; never enough to reach the teacher's level.

### Experience (XP) Curve
The XP required to reach the **next** level scales exponentially.
```python
XP_Required = int(100 * (level ** 1.5))
```

### Level Up Rewards
*   **Health**: a level-up raises maximum health by what the level gives and current health by the same amount, so missing health stays missing. Every kind, every way of gaining a level; several levels at once give the sum. A body that the tick's losses end gains nothing, and a level that adds no maximum health changes no health (divergence 2.323; owner #1093 8083793468).
*   **Stamina**: a level-up refills stamina in full.
*   **XP alone** restores nothing. An identity update that merely restates the current level (a skill cooldown, a role change, weapon wear beside XP) leaves hp and stamina as the act left them (divergences 2.259).
*   **Skills**: a source is a row that offers the skill; the skill row holds what it requires. There are three sources: the level list (`skill_unlocks`), read as "from this level on"; the kind's own row (`natural_skills`), which offers its skills at every level; and the archetype's own list (`starting_skills`), offered when the body is made and again at every level-up. Arcane mage, moon cult sorcerer, lizardfolk shaman and forest druid start with Fireball (range 4); the apprentice does not. A body begins with each offered skill of its kind and its archetype that it can learn, in every way a body is made; a newborn begins with its kind's offer only, because it has no job yet, and may learn its archetype's at a later level. An archetype whose starting skill it cannot use is refused at load; a skill it is born with is no event, and a campaign survivor keeps exactly its saved skills. The kinds that offer one: wolf, spider and lizardfolk Bite (requires strong jaws), orc and undead Heavy Strike (heavy arms), spirit Arcane Burst (a spiritual body). A kind that offers a skill with no row, or one whose trait or wits it lacks, is refused at load. At every level-up a body learns each offered skill it lacks whose `requires` all hold, asked with its attributes after the level's points and the skills it held before (a skill that requires another takes a further level-up). No role, class or kind name is read, so what a body missed it can learn later (divergence 2.331). A requirement is one of: a natural trait or body part (its species', body model's or own), a least attribute, an earlier skill, a wits band or higher. Today: Power Strike (offered from level 2) requires medium wits and strength 7; Swift Reflexes (5) requires medium wits; Fireball (10) requires medium wits and a feeling for magic (the trait `magic_sensitive`). A learned skill is kept. The `skill_unlocked` event names the `source`, `level`, `natural` or `archetype` (default event path; divergence 2.365).
*   **Attribute growth**: each level gives a body its kind's *points a level* plus its birth rank's extra points (Birth talent), times its aptitude, and the body places them itself on strength, vitality, endurance, agility, perception and spirit (divergences 2.326, 2.348, 2.350, 2.351, 2.352, 2.332 and 2.333; owner #1093 8119554379, 8138986648, 8171585807). No role or kind name is read, and there is no milestone extra. All numbers are data (`attribute_gain_per_level`, `level_up_choice`, the species row's `points_a_level`); a kind whose row says nothing has the general number, the sum of the gains (3, 3, 2, 2, 1, 1). A number that leaves nothing to place is refused at load.

    | Kind | Points a level |
    |---|---|
    | Goblin, wolf | 11 |
    | Human, dwarf, spider, undead, lizardfolk, slime, spirit, small plant eater | 12 (the general number) |
    | Elf, orc | 13 |
    | Troll | 15 |
    | Dragonkin | 20 |

    *   **Weight** of each open attribute = its gain x max(0.2, 1 + its pushes) x min(1, 3 x the other open attributes' average / its own). The points go one by one to the largest `weight / (points got this level + d)`; a tie goes to the first of strength, vitality, endurance, agility, perception, spirit. Each level is placed by itself (`src/engine/level_up_choice.py`).
    *   **d, the rounding number** = max(0.01, fraction part of (u + the new level x 0.618)), where u is one seeded draw from 0 to 1 per body and attribute (computed, not stored). It rounds a level's points differently from level to level, so a push too small for a whole point shows over several levels (divergences 2.352). Both numbers are data (`rounding_step`, `rounding_least`). The level_up event names a reason for points the weights ask for, not for one the rounding alone gave.
    *   **Pushes**, at full strength:

        | Reason | Read from | Push (strength, vitality, endurance, agility; perception and spirit are 0 except where named) |
        |---|---|---|
        | Kind | the species' `attribute_tendencies` word for the attribute (spirit reads the row's `willpower`, as the data's `kind_word` says) | none and very_low -0.3, low -0.2, low_medium -0.1, medium 0, medium_high +0.1, high +0.2, very_high +0.3; no row 0 |
        | Temperament | `2 x bravery - 1` | 0.6, -0.4, 0, -0.3; perception -0.2 |
        | Taste | world seed, body id, attribute (computed, not stored) | up to 0.5 either way, each attribute |
        | Fights | own remembered outcomes: (easy wins - near deaths and losses) / max(3, those) | 0.3, -0.3, 0, 0 |
        | Flights | own remembered outcomes: flights / max(3, all outcomes) | -0.15, 0, 0.3, 0.15 |
        | Wounds | unhealed wounds, full at 3 | -0.3, 0.3, 0, 0 |
        | Chance | world seed, body id, new level, attribute | up to 0.15 either way |

        A kind's tendency word outside the signal levels stops the content load, naming the kind and the attribute.

    *   **Wits** multiply each reason:

        | Wits | Kind | Temperament | Taste | Fights, flights, wounds | Chance |
        |---|---|---|---|---|---|
        | small (or undeclared) | 1 | 0 | 0.5 | 0 | 1 |
        | medium | 0.5 | 1 | 1 | 0.5 | 1 |
        | large | 0.25 | 1 | 1 | 1 | 1 |

    *   With bravery alone (every other push 0), a body of medium wits and level attributes, of a kind with the general 12 points, most often places 5, 2, 2, 1, 1, 1 at bravery 1 and 1, 4, 2, 3, 1, 1 at bravery 0 (the rounding moves a point in the other levels); with no push at all, 3, 3, 2, 2, 1, 1.
    *   The points are spent as they are given: a level-up leaves `unspent_ap` unchanged. Points a saved body already holds stay as they are.
    *   The `level_up` event carries the totals by attribute, `levels_gained` (the levels those totals cover), the bravery read and at most two reasons with their attribute (never chance): the ones that push hardest toward an attribute that got more than its base share and whose weights ask for more than it. When the rounding alone gave every extra point, no reason is given. When no reason is strong enough the reason is "kind", unless the kind's push points away from there: then no reason is given. The default event path; the rollback extractor reports only the new level.
*   **One place grants levels**: the evolution phase. XP applied outside it is only counted, and the level follows when that phase next evaluates the body.
*   **Level Cap**: 100 in the evolution phase. This chapter stated 99, which only the removed second levelling path enforced.
*   **Skill Unlocks** (offered from that level on to every body; who learns one is the skill row's `requires`, see "Level Up Rewards"):
    *   Level 2: `power_strike`
    *   Level 5: `swift_reflexes`
    *   Level 10: `fireball`
    *   What each skill does and its numbers: its row in `data/content/progression/skills.yaml`. An unlock that names no row is refused at load.

### Breakthroughs (Passive Perks)
Breakthroughs are milestone-earned passive perks, keyed by breakthrough ID rather than
level, registered in `BreakthroughService.REGISTRY` (`src/progression/breakthroughs.py`):

*   **`iron_will`**: `spirit +2`, `wisdom +2`.
*   **`fleet_foot`**: `agility +3`, plus a separate non-attribute `evasion_flat: 0.05` bonus.
    The `evasion_flat` bonus targets the derived evasion stat directly rather than a base
    attribute, and is not yet wired into the effective-stats path described below.
*   **`titan_grip`**: `strength +4`.

**Application rule**: an entity's active breakthrough IDs' `attribute_bonuses` are summed and
applied to its base `AttributeComponent` — via `BreakthroughService.apply_bonuses` — before
combat-stat derivation (Section 2's formulas). Bonus-adjusted attributes then flow into
`LevelingService.recalculate_combat_stats` the same way base attributes do; the formulas in
Section 2 are unchanged, only the attribute values feeding them are pre-adjusted.

### Elder Attribute Modifiers
When an entity's age (`lifecycle.age_ticks`) crosses the elder bracket threshold
(`age_ticks >= 7000`), `LifecycleSystem.resolve_lifecycle()` applies a one-time attribute
modifier via `compute_elder_attribute_update()` (`src/domains/demographics/cohort.py`), gated on
the same forward-transition edge that flips `identity.life_stage` to `ELDER` — the modifier fires
exactly once, on the tick of the transition, never again on subsequent ticks:

```python
# combat_effectiveness *= 0.7
strength_delta  = -int(attrs.strength * 0.3)
agility_delta   = -int(attrs.agility  * 0.3)
# mortality_rate *= 2.0 (increased biological mortality pressure)
vitality_delta  = -int(attrs.vitality  * 0.5)
endurance_delta = -int(attrs.endurance * 0.5)
# knowledge_reputation_weight *= 1.3
wisdom_delta    = int(attrs.wisdom   * 0.3)
charisma_delta  = int(attrs.charisma * 0.3)
```

All deltas are integer-truncated toward zero and applied via a typed `AttributeUpdate` merged
into the entity's `EntityUpdate` — never a direct mutation of the frozen `EntityState`.

### Birth Record (Reproduction Schema)
`LifecycleComponent` carries a per-entity birth record: `parent_a_entity_id`,
`parent_b_entity_id` (`Optional[int]`, both `None` for a parentless natural-creature/magical
spawn), `birth_tick` (`int`, `0` is the "no birth record" sentinel for world-assembled or
pre-existing entities — mirrors `heir_entity_id: Optional[int] = None`'s existing "unset"
convention), `birth_city_id` (`Optional[int]`, a bare identifier with no referential-integrity
validation against the region/building registry), and `reproduction_cooldowns`
(`Dict[int, int]`, partner entity ID → cooldown-expiry tick, merged per-key so two same-tick
writers updating different partners cannot clobber each other's entry).

A founder (a body placed when a world is compiled) starts with what its population's profile declares, its traits as well as its coin and items, as a body spawned from that profile does; a population with no profile gives none (a campaign's survivors carry their traits on; a child has the traits of its species, not those of its parents' archetype).

These fields are populated only at entity-construction time, via
`V2EntityBuilder.birth_record()` — never mutated afterward except `reproduction_cooldowns`,
which reproduction-trigger logic updates through `LifecycleUpdate.reproduction_cooldowns_add`
and the normal `LifecyclePatch.apply` authoritative path (Section 1's frozen-state law applies
here identically to `heir_entity_id`). `birth_record()` also seeds the new entity's own
card about each parent at familiarity 0.8, feeling 0.8, marked family (07 §2; role stays at its
`NEUTRAL` default) — the module-level `build_parent_bond_updates_for_birth()` helper produces
the parents' reciprocal `EntityUpdate`s at the same 0.8/0.8 values, for a caller to apply through
the standard `SocialUpdate.bond_updates` path.

This schema carries no marriage or contract field. Whether a pair may conceive is decided by the
species' declared mate gate (05, Births Law): for a species whose reproduction profile declares
`mate_gate: bond`, an ACCEPTED `MarriageState` between the two, or both directed
feelings at or above the profile's `min_mutual_sentiment`, passes the gate.
This reverses the 2026-08-29 decoupling of Reproduction (idea 32) from Marriage (idea 33);
see `docs/guidelines/intentional_divergences.md` 2.225.

### Birth talent

Every body is born with a rank, once, and keeps it (divergence 2.333). The rank is a row of data
and only adds points to each level (see Level Up Rewards). The data holds the ranks, their order,
the odds and every number below:

| Rank | Odds of 1,000 | Extra points a level |
|---|---|---|
| common | 600 | 0 |
| promising | 250 | 1 |
| gifted | 110 | 2 |
| excellent | 35 | 3 |
| legendary | 5 | 5 |

The odds are the same for every kind.

- **Own roll:** every body draws once against the odds. The draw follows from the world's seed and
  the body's number alone. A body without parents has only this.
- **The family:** a child takes after one parent, the better one in 7 of 10 births. That parent
  hands on its rank, but never more than excellent, so legendary is only ever rolled. Half the time
  the child gets that rank, otherwise one rank less, never below common.
- **The child's rank** is the better of its own roll and what the parent handed on. A parent
  without a rank counts as common.
- The parents' occupations do not shape the rank (divergence 2.285).

No creature knows its own rank or another's, and no decision reads it. People who watch see it,
with a **potential score**: the kind's points a level and the rank's extra points, each as a
percentage of the general points a level. Nothing stores the score. A common human is 100, a gifted
one 117, a common troll 125.

A body from a save made before ranks has none and grows as common.

**Traits.** A body is also born with none to three traits, which last its whole life and change one stat each by a share (the order of bonuses, section 2):

| Trait | Stat | Share | Potential score |
|---|---|---|---|
| strong arms | attack | +10% | +6 |
| thick hide | defence | +25% | +9 |
| thin skin | defence | -25% | -9 |
| big frame | largest health | +15% | +7 |

- A trait **appears** by itself in 3 of 100 bodies. A parent that has it **hands it on** in 30 of 100 births, each parent drawing on its own.
- A body holds **at most one trait on a stat and at most three**. Where more hit, the ones with the luckiest draw for their chance are taken, so neither the order of the rows nor the trait itself wins.
- A row may be open to some kinds only; today all four are open to every kind.
- The draws follow from the world's seed and the body's number alone, and a new row changes no draw of the others.
- A body with a share on health is born at full health.
- A trait is not a natural trait of the kind: no skill requirement reads it, and no creature knows it or decides by it. People who watch see it with the rank and in the potential score.
- A saved trait that has no row any more is refused. A body from a save made before traits has none.
- A big frame also raises the health earned by surviving near death, from the body's next derivation on (a level, a change of gear, a wound), and on a body with fewer than 4 health it shows nothing.

### Reputation Seed

`SocialComponent.public_reputation: float` (default `1.0`, clamped `[0.0, 2.0]`) is a newborn's
unified public standing. Idea 53 (Inherited Reputation) seeds it at birth from the parents'
averaged standing — a "starting echo," not a full inheritance — which is then swamped by the
child's own subsequent play with zero new decay logic required (see `RelationshipService.
process_update()`'s existing `heroism_delta`/`notoriety_delta` write, unchanged by this
mechanism).

`ReputationService.combine_public_reputation(parent_a: float, parent_b: float) -> float`
(`src/systems/social_systems/reputation.py`) is a pure `@staticmethod`: `max(0.0, min(2.0,
(parent_a + parent_b) / 2.0))` — a simple arithmetic mean, clamped to `public_reputation`'s
authoritative `[0.0, 2.0]` range as defense-in-depth (two in-range inputs averaged cannot leave
range by construction).

The reputation-seed trigger is an `AND`-gate: `V2EntityBuilder.birth_record()` only
seeds when **both** `parent_a_public_reputation` and `parent_b_public_reputation` are supplied.
There is no missing-value fallback here, because
every entity's `public_reputation` always holds a real value (default `1.0` at minimum, never
`None`) — supplying only one parent value is simply "not enough to seed," not "one value needs
backfilling," so `birth_record()` falls back to the class default rather than partially seeding
from a single parent.

When triggered, the combined value is written via the pre-existing `.social(public_reputation=
...)` construction-time kwarg — direct construction, already inside the architecture guard's allowlisted
`builder.py` exception (`tests/architecture/test_social_write_paths.py`). Omitting both
reputation kwargs (the natural-creature and magical/demonic parentless paths) leaves
`public_reputation` at its `1.0` class default — those paths never call `ReputationService`.

---

## 6. Trauma: Wounds & Scars
Massive hits cause lasting physical trauma.

### Wound Infliction
A **Wound** is inflicted if a single hit takes **at least 25% of Max HP** (on a surviving defender).
Its **severity** is that share, capped at 1.0, and its **kind** is chosen by the blow's damage tags and
the share (chapter 02, section 5):

| Kind | Made by | From share | Heals in | Scar |
|---|---|---|---|---|
| Bruise | blunt | 25% | one day | none |
| Cut | slashing or piercing, and any blow no other row fits | 25% | three days | none |
| Deep wound | any blow | 50% | six days | 30% of the wound's numbers |

### Wound Penalty
A wound takes from the body what its kind's row weakens, times the severity: attack `3`, defence `2` and
largest health `10`, each times the share. Attack and defence keep fractions; largest health is cut to a
whole number, and what wounds and scars take off it together is rounded once. A wound does not slow a step.

### Healing
A wound heals with time. It counts one for each tick, and two for each tick the body sleeps or rests, and
it leaves the body when the count reaches its row's healing time. Healing goes on while the body starves
and while it fights, for people and beasts alike. When a wound leaves, attack, defence and largest health
return to full less any scar; current health does not change.

### Permanent Scars
A deep wound leaves a **scar** when it has healed: 30% of each of the wound's numbers, for good. The scar
of a deep wound takes at least 1 off largest health. A body holds at most five scars; when a sixth would be
made the weakest goes, among equals the older one.
