---
status: authoritative
layer: core
authority: P0
audience: developer
last_verified: 2026-06-06
---

# Attributes & Classes

Technical documentation for the 9 primary attributes, derived stats, stamina, hero classes, breakthroughs, skills, and mastery.

---

## Overview

Every entity can have an `Attributes` dataclass with **9 primary stats** that feed into derived combat and non-combat stats. Heroes are assigned a **class** at spawn that provides attribute bonuses, scaling grades, learnable skills, and a breakthrough path to an elite class.

**Primary files:** `src/core/attributes.py`, `src/core/classes.py`, `src/core/models.py`

---

## 1. Primary Attributes

| Attribute | Field | Effect |
|-----------|-------|--------|
| **STR** | `str_` | Physical ATK (+2%/pt), carry weight |
| **AGI** | `agi` | SPD (+0.4/pt), crit (+0.4%/pt), evasion (+0.3%/pt) |
| **VIT** | `vit` | Max HP (+2/pt), physical DEF (+0.3/pt) |
| **INT** | `int_` | XP gain (+1%/pt), magic attack (+0.5/pt), cooldown reduction |
| **SPI** | `spi` | Magic defence (+0.3/pt) |
| **WIS** | `wis` | Luck (+0.3/pt), XP gain (+0.5%/pt) |
| **END** | `end` | Max stamina (+5/pt above 5), max HP (+0.5/pt), HP regen |
| **PER** | `per` | Vision range (+0.3/pt), loot quality, detection |
| **CHA** | `cha` | Trade prices (+1%/pt), interaction speed, social influence |

### Attribute Caps

Each attribute has a cap (`AttributeCaps` dataclass):
- **Default cap:** 15 per attribute
- **Class bonuses:** Each class adds +5–10 to primary attribute caps
- **Level-up:** All caps increase by +5 per level

---

## 2. Derived Stats

Attributes feed into derived stats via formulas in `attributes.py`:

### Combat Stats

| Derived Stat | Formula |
|-------------|---------|
| Max HP | `base + VIT×2 + END×0.5` |
| ATK | `base + STR×0.5` |
| DEF | `base + VIT×0.3` |
| Magic attack | `8 + INT×0.5`, worked out at the blow (Mechanics Bible 01 section 2) |
| Magic defence | `2 + SPI×0.3`, worked out at the blow (Mechanics Bible 01 section 2) |
| SPD | `base + AGI×0.4` |
| Crit Rate | `base + AGI×0.004` |
| Evasion | `base + AGI×0.003` |
| Luck | `base + WIS×0.3` |
| Max Stamina | `100`, `+5` per point of endurance above 5 (Mechanics Bible 01) |
| HP Regen | `1.0 + END×0.15 + VIT×0.05` |
| Cooldown Reduction | `max(0.5, 1.0 - INT×0.005 - WIS×0.003)` |

### Non-Combat Stats

| Derived Stat | Formula |
|-------------|---------|
| XP Multiplier | `1.0 + INT×0.01 + WIS×0.005` |
| Vision Range | `base + PER×0.3` |
| Loot Bonus | `1.0 + PER×0.008 + WIS×0.003` |
| Trade Bonus | `1.0 + CHA×0.01` |
| Interaction Speed | `1.0 + CHA×0.005 + INT×0.005` |
| Rest Efficiency | `1.0 + END×0.008 + WIS×0.004` |

### Derived Stats Recalculation

`recalc_derived_stats(stats, attrs)` in `attributes.py`:

| Mode | When Used | Behavior |
|------|-----------|----------|
| **Creation** (`old_attrs=None`) | `EntityBuilder.build()` | Adds attribute bonuses on top of raw base stats |
| **Delta** (`old_attrs` provided) | Level-up, training | Strips old contributions, applies new ones |

---

## 3. Attribute Training

Attributes grow fractionally through actions using `train_attributes()`:

| Action | Trained Attributes |
|--------|-------------------|
| `attack` | STR +0.015, AGI +0.008 |
| `magic_attack` | SPI +0.015, INT +0.008 |
| `move` | AGI +0.008, END +0.005, PER +0.003 |
| `harvest` | END +0.010, WIS +0.005, PER +0.004 |
| `loot` | WIS +0.005, PER +0.006 |
| `skill` | INT +0.010, WIS +0.005, SPI +0.008 |
| `rest` | WIS +0.006, END +0.003 |
| `trade` | CHA +0.012, WIS +0.003 |
| `explore` | PER +0.010, AGI +0.005 |
| `interact` | CHA +0.008, INT +0.004 |
| `defend` | VIT +0.010, END +0.008 |

Fractional accumulation (e.g. 67 attacks → +1 STR). Training never exceeds the cap. Uses a data-driven `_TRAIN_MAP`.

### Level-Up Attribute Gains

On each level-up (`level_up_attributes()`):
- All **9** primary attributes: **+2** (modified by **Aptitudes**; capped)
- All **9** attribute caps: **+5**

### 3.5 Attribute Decay & Aptitudes

Attributes are dynamic and can fluctuate based on world events or character traits.

| Mechanism | Effect |
|-----------|--------|
| **Aptitude** | `2.0x` training rate and `+2` level-up gain for a favored attribute. |
| **Weakness** | `0.5x` training rate and `+1` level-up gain for a hindered attribute. |
| **Decay** | A random attribute may fractionally decrease (`-0.1`) periodically. It won't decay below its starting value (usually 5). |

---

## 4. Stamina System

Every entity has `stamina` and `max_stamina` fields on `Stats`.

### Stamina Costs

| Action | Cost |
|--------|------|
| Plain blow | 5 (10 for an area blow) |
| Move | 1 a walked tile, 6 a run tile |
| Heavy harvest, paid shift | 0.2 a tick |
| Every other action row | 0 |

### Stamina Regeneration (per tick)

| State | Regen |
|-------|-------|
| Resting or holding a tile | 8 |
| Otherwise | 2 |

Capped at `max_stamina`. When nothing comes back, and where these values live: `docs/mechanics/01_entity_anatomy.md` (Stamina Service).

---

## 4.5 Action Delay (Speed Formula)

The time between actions is determined by the `spd` stat using a logarithmic diminishing returns formula in `attributes.py`.

**Formula:** `delay = action_mult / (1.0 + ln(max(spd, 1)))`

| Action | `action_mult` | Default Delay (at 10 SPD) |
|--------|---------------|---------------------------|
| Use Item | 1.0 | 0.30s |
| Loot / Harvest | 1.2 | 0.36s |
| Attack / Rest | 1.5 | 0.45s |
| Move / Buildings | 2.0 | 0.60s |
| Skill | 2.5 | 0.76s |

- **Minimum Delay:** 0.3s (Floor)
- **Maximum Delay:** 4.0s (Ceiling)
- **Interaction Speed:** Non-combat delays (loot/harvest/rest) are further divided by the entity's `interaction_speed` stat.

---

## 5. Hero Classes

### Scaling Grades

| Grade | Mult | Description |
|-------|------|-------------|
| E | 60% | Minimal benefit |
| D | 75% | Below average |
| C | 90% | Average |
| B | 100% | Baseline |
| A | 115% | Strong |
| S | 130% | Excellent — primary stat |
| SS | 150% | Outstanding — breakthrough |
| SSS | 180% | Legendary — reserved |

### Base Classes (Tier 1)

| Class | Primary Scaling | Bonuses | Cap Bonuses | Breakthrough |
|-------|----------------|---------|-------------|-------------|
| **Warrior** | STR=S, VIT=A | STR+3, VIT+2, END+1 | STR+10, VIT+5 | → Champion (Lv10, STR≥30) \| Guardian (Lv10, VIT≥30) |
| **Ranger** | AGI=S, END=A | AGI+3, WIS+2, END+1 | AGI+10, WIS+5, PER+3 | → Sharpshooter (Lv10, AGI≥30) |
| **Mage** | SPI=S, WIS=A | INT+2, SPI+3, WIS+2 | SPI+10, INT+5, WIS+5 | → Archmage (Lv10, INT≥30) \| Stormweaver (Lv10, SPI≥30) |
| **Rogue** | AGI=S, STR=B | STR+2, AGI+2, WIS+1 | AGI+8, STR+5, WIS+3 | → Assassin (Lv10, AGI≥30) |

### Breakthrough Classes (Tier 2)

> As of TCK-20260831-CLASS-TIER-BRANCHING, Warrior and Mage Tier-2 progression is implemented as
> **branching** (>=2 mutually-exclusive options per base class) via `CLASS_TIER_REGISTRY`
> (`src/core/classes.py`), applied post-spawn through `IdentityUpdate.class_id_set` and the
> authoritative apply path (`IdentityPatch.apply()`) — superseding the single-path tree previously
> documented here for these two classes only. Ranger and Rogue Tier-2 rows below remain
> unimplemented/aspirational, as does all of Tier 3. See
> `docs/guidelines/intentional_divergences.md` DEV-006 / §2.49 and
> `docs/parity_ledger/progression.yaml` PROG-108/PROG-122.

| Class | From | Talent | Req |
|-------|------|--------|-----|
| **Champion** | Warrior | Unyielding | Level 10, STR 30+ |
| **Guardian** | Warrior | Bulwark | Level 10, VIT 30+ |
| **Sharpshooter** | Ranger | Precision | Level 10, AGI 30+ |
| **Archmage** | Mage | Arcane Mastery | Level 10, INT 30+ |
| **Stormweaver** | Mage | Storm Attunement | Level 10, SPI 30+ |
| **Assassin** | Rogue | Lethal | Level 10, AGI 30+ |

### Transcendence Classes (Tier 3)

| Class | From | Talent | Req |
|-------|------|--------|-----|
| **Warlord** | Champion | Indomitable | Level 20, STR 50+ |
| **Storm Caller** | Archmage | Storm Soul | Level 20, INT 50+ |
| **Ghost Stalker** | Sharpshooter | Untraceable | Level 20, AGI 50+ |
| **Nightshade** | Assassin | Void Veil | Level 20, AGI 50+ |

### Progression Tiers

```mermaid
graph TD
    A[Warrior] --> B[Champion]
    A --> B2[Guardian]
    B --> C[Warlord]
    D[Ranger] --> E[Sharpshooter]
    E --> F[Storm Caller]
    G[Mage] --> H[Archmage]
    G --> H2[Stormweaver]
    H --> I[Ghost Stalker]
    J[Rogue] --> K[Assassin]
    K --> L[Nightshade]
```

---

## 5.5 Mob Archetypes

Non-playable entities use archetypes to determine stat bias and behavior:

| Archetype | Focus | Typical Factions |
|-----------|-------|------------------|
| **BRUTE** | STR / VIT | Orcs, Warrior Goblins |
| **SCOUT** | AGI / PER | Wolves, Bandits |
| **CASTER** | SPI / INT | Liches, Shamans |
| **TANK** | VIT / END | Skeletons, Golems |
| **BEAST** | STR / AGI | Wild Creatures |


---

## 5.7 Attribute Breakthrough Traits

Reaching specific milestones in primary attributes grants permanent passive traits that provide percentage bonuses to effective stats.

| Attribute Milestone | Trait ID | Bonus Effect |
|---------------------|----------|--------------|
| **STR 25** | `str_25` | `+10%` ATK multiplier |
| **VIT 25** | `vit_25` | `+10%` Max HP multiplier |
| **AGI 25** | `agi_25` | `+10%` SPD multiplier |
| **INT 25** | `int_25` | `10%` Cooldown Reduction (0.9x mult) |
| **PER 25** | `per_25` | `+2` Vision Range (flat) |

Checked on level-up and attribute training via `check_breakthroughs()`.


---

## 6. Skills

### Skill Definitions

The skills that exist, with their effect and numbers, are the rows of `data/content/progression/skills.yaml`; a body stores their ids (`identity.learned_skills`). Each row says what it `requires` of a body; a source is a row that offers it (today the level list `skill_unlocks`). Any body that meets the requirements learns it at a level-up (`docs/mechanics/01_entity_anatomy.md` "Level Up Rewards").

### Skill Instances (`SkillInstance`)

Runtime state per entity:
- `cooldown_remaining` — ticks until ready
- `mastery` — 0.0 to 100.0, gained by using the skill
- `times_used` — total use count

### Mastery Tiers

| Tier | Mastery | Power Bonus | Stamina Reduction | Cooldown Reduction |
|------|---------|-------------|-------------------|--------------------|
| Novice | 0–24% | — | — | — |
| Apprentice | 25–49% | — | −10% | — |
| Adept | 50–74% | +20% | −10% | −10% |
| Expert | 75–99% | +20% | −20% | −10% |
| Master | 100% | +35% | −20% | −20% |

### Skill Modifiers & Effects

Skills can define stat modifiers that create temporary `StatusEffect`s:

| Modifier | Description |
|----------|-------------|
| `atk_mod` | % change to ATK (e.g. +0.2 = +20%) |
| `def_mod` | % change to DEF |
| `spd_mod` | % change to SPD |
| `crit_mod` | % change to crit rate |
| `evasion_mod` | % change to evasion |
| `hp_mod` | Instant heal as % of max HP (SELF skills) |
| `duration` | Ticks the buff/debuff lasts |

- **SELF / AREA_ALLIES** → `SKILL_BUFF` effect on caster/allies
- **SINGLE_ENEMY / AREA_ENEMIES** → `SKILL_DEBUFF` effect on enemies

Modifiers convert to multipliers: `atk_mod=0.2` → `atk_mult=1.2`. Multiple effects stack multiplicatively.

---

## 7. Enhanced Stats (`Stats` dataclass)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `hp` / `max_hp` | int | 20 | Health |
| `atk` | int | 5 | Base physical attack |
| `def_` | int | 0 | Base physical defense |
| `spd` | int | 10 | Speed |
| `luck` | int | 0 | Crit/evasion modifier |
| `crit_rate` / `crit_dmg` | float | 0.05 / 1.5 | Critical hit stats |
| `evasion` | float | 0.0 | Dodge chance |
| `level` / `xp` / `xp_to_next` | int | 1/0/100 | Leveling |
| `gold` | int | 0 | Currency |
| `stamina` / `max_stamina` | int | 50 | Action resource |
| `vision_range` | int | 6 | Perception radius |
| `elem_vuln` | dict | {} | Element → vulnerability multiplier |
