---
status: authoritative
layer: mechanics
authority: P0
audience: developer
last_verified: 2026-09-01
---

# Chapter 2: Combat Laws

This chapter details the mathematical and logical sequence of combat resolution. The simulation is deterministic: the same seed gives the same fight. A blow has one piece of seeded luck: it may only graze (section 1).

---

## 1. The Damage Formula
The simulation uses a **Fractional Armor Mitigation** model. This ensures that every point of Attack matters, and Defense provides diminishing returns rather than a flat reduction.

```python
# Raw Core Formula
Damage = Atk * (Atk / (Atk + Def * 2.0 + 1.0))
```

*   **Minimum Damage**: Every successful hit deals at least **1 damage**, regardless of Defense.
*   **Rounding**: Damage is always cast to an integer (`int`) after calculations. Atk and Def may hold fractions (ch01 section 2); this is the only cut (3.9 becomes 3).

### The ordinary blow
A body's ordinary blow is its **normal attack**: a row of data, chosen by the type of the weapon in its hand. A body has one of:

1. its **special attack**, the one its archetype names (at most one), if that row lists the weapon type in the hand;
2. else the **basic attack** of that weapon type (each type has exactly one);
3. with an empty hand or a broken weapon, the same two rules for the bare body.

The row gives the blow four things:

*   **Sort**: physical or magical. It decides which Atk goes in and which Def the blow meets, as for a skill.
*   **Strength**: the Atk of that sort is multiplied by it. The weapon's Attack is part of the physical Atk only.
*   **Reach**: the row's, if it names one, else the weapon's; a body's own reach is that of its row for the empty hand.
*   **Pace**: the time between two blows is multiplied by it (the readiness gained a tick is divided by it). It holds for the body's skills too: one rhythm per body.

**The special attacks.** Seven are magical: spark (apprentice mage), arcane bolt (arcane mage), moon ray (moon cult sorcerer), thorn shot (forest druid) and water jet (lizardfolk shaman) with a staff; cold touch (spirit) and dragon fire (dragonkin) with the own body. One is physical: slash (frontier guard and the two heroes) with a sword or an axe. A magical one starts from the body's own magic plus what intelligence adds (chapter 01); its row's strength holds only the character of the attack.

**A staff is a club** for whoever has no special attack for it: the basic staff blow is physical and reaches 1 tile.

A swing lands with the row it began with, whatever the body holds when it lands. A magical ordinary blow wears neither the weapon nor the armour. Every type is named and every weapon has one; the load stops, naming the row, at a weapon without a type, a type without exactly one basic attack, an unknown attack, or a strength, pace or reach of 0.

### Skill Blows
A skill blow is a blow: the same formula, the same minimum and the same tactical modifiers (section 2). A blow is physical or magical: a skill blow by the skill's row; a plain blow, a free swing and a group blow by the row of the body's normal attack (below, "The ordinary blow"); an area blow and a splash are physical. The sort decides which Atk goes in and which Def it meets. A skill blow also brings all that a plain blow brings (the victim's grudge and defeat count, the hunt, betrayal of a group mate, the loss event, the end of the task); its cost and its rest differ. Each skill's effect, power, cost, cooldown and range are its row in `data/content/progression/skills.yaml`.

*   **Physical skills**: `Atk * skill power`, not rounded before the formula. Strength is not added again, because Atk already holds it. Power Strike is 150% attack and Heavy Strike 200% attack. At power 1 a skill blow equals a plain blow.
*   **Natural strikes** (Bite, Heavy Strike, Arcane Burst; chapter 01, "Level Up Rewards") are skill blows and add no weapon number of their own, because a kind's Atk already holds its natural weapons. With a weapon in hand a physical one starts from the Atk that holds the weapon, and wears it; the strength of the normal attack's row does not enter it.
*   **A heavy blow is better against armour**: for Atk 12, Power Strike does 17 against Def 0 (plain 11) and 12 against Def 4 (plain 6).
*   **Magical skills**: `magic attack * skill power`, not rounded before the formula, against magic defence (both: chapter 01, derived combat stats). Strength, the weapon, armour and vitality do not enter it. High ground, flanking, cover, hunger and exhaustion count as for a physical blow. With 5 in every attribute a Fireball does 15.
*   **An element** is a mark on a magical skill's row and has no effect yet.

Limits: wounds and scars lower the stored Atk and Def only, so they do not weaken magic yet. No body has a weakness against an element.

### A blow may only graze
A blow that lands may only graze: it does a quarter of the damage. The share is taken before the one rounding, and a hit still does at least 1. Plain, skill, area and splash blows are all the same here.

*   **Chance** (`CombatComponent.evasion`, the struck body's): 0.05, plus 0.01 for each point of agility above 5 (at most 0.35 from agility), plus gear `evasion_bonus`, passive skills of effect `evasion` (`swift_reflexes`, 0.05) and traits (`Quick`, 0.02), cut to 0 and 0.40. An average body is grazed 1 blow in 20, and 1 in 10 once it has learned `swift_reflexes` at level 5.
*   **Never grazed**: a body that is asleep (a collapsed body is asleep), frozen, stunned or out of breath.
*   **The draw** is keyed by seed, tick, attacker, defender and sort of blow. Two blows of one attacker in one tick are two draws. Nothing is stored.
*   **No body foresees luck**: the choice of a blow and every estimate use the full damage. `last_hit_damage` and `last_hit_damages` keep the full blow, so a body just grazed does not take the enemy for weak.
*   **The record** says `grazed` on the blow, on the damage event and on the review record's fight mark.

The numbers and the list of conditions are the record of the numbers of a blow; the code knows each condition by name, and an unknown name stops the load.

Limits: the older damage event path, which builds events without blows, shows no grazes. The `evasion_flat` of `fleet_foot` and the weather's evasion factors are read by nothing. A save made before keeps its first chance, a little under 0.05, until the body is built anew from content.

---

## 2. Tactical Modifiers
Before damage is calculated, the base `Atk` and `Def` values are modified by the tactical context.

| Modifier | Impact | Condition |
| :--- | :--- | :--- |
| **High Ground** | `+0.20` Atk | Attacker stands on a terrain declared `high_ground` in content (mountain only) and the target does not. |
| **Flanking** | `+0.15` Atk | Attacker is behind the target's current focus. |
| **Surrounded** | `+0.25` Atk | Target is surrounded by multiple enemies. |
| **Cover** | `+0.30` Def | The tile next to the target on the attacker's side (an obstacle between a non-adjacent attacker and the target; on an exact diagonal, the tile on the vertical axis) is a terrain declared `gives_cover` in content (forest, mountain, ruin, cave). |
| **Shatter** | `x1.50` Atk | Target is currently in the `Frozen` state. |
| **Exhaustion** | `x0.80` Atk | Attacker's `Sleep Debt` is greater than 80. |
| **Bond Synergy** | `+0.10` Atk | The attacker knows an adjacent ally with >0.5 familiarity (the card about it, 07 §2). An ally is a living body of the attacker's party or side, never the target or one the attacker fights now (its own target, or a recent hit either way). |

*Terrain declares both flags (owner/designer application of D33/D56/D72, divergence 2.129).* `gives_cover` and `high_ground` are required fields of each terrain in `data/content/world/terrain.yaml`; a terrain that omits either fails to load, and code names no terrain. Before this change the two checks named upper-case `WALL`, `FOREST`, `MOUNTAIN` and `HILL`, so on the lower-case catalog ids neither modifier ever fired (this table described behavior that did not run). The modifier sizes are unchanged.

---

## 3. Durability & Decay
Equipment degrades with every combat engagement. Broken equipment (0 durability) provides **zero** stat bonuses.

*   **Attacker**: `-1.0` durability to the `MAIN_HAND` item.
*   **Defender**: `-0.5` durability to `HEAD`, `TORSO`, and `LEGS` items.
*   **A magic blow** wears neither the weapon nor the armour (divergence 2.340).
*   **Once per swing** (divergence 2.257): the attacker's `MAIN_HAND` wear is applied **once** for each landed swing, and a HUNT quest step once for each credited kill. The worker's proposal of an act (ENTITY_ACT) is reduced to its task, navigation and an interaction without progress, so the action routing alone makes the act's effects. Before, a landed swing wore the weapon -2.0 and a HUNT kill advanced the quest by 2.

---

*   **Gear of the role** (divergence 2.321): heroes start carrying an iron sword and leather armour, goblin raiders and orc brutes a rusted sword. A body puts its gear on when it has nothing to compare, so these bodies hit harder, and heroes take less, once dressed.
*   **A caster's staff** (divergence 2.321): `wooden_staff` and `apprentice_staff` have range 3, the reach a magic weapon without its own row has, so putting one on does not shorten a caster's reach.

## 4. Victory & Rewards
When an entity's HP reaches 0, the resolution system determines the final outcome based on the target's role and lifecycle.

### Kill Rewards
*   **XP** (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): the killer gains the kill bonus, `kill_xp_bonus × factor(victim, killer)`, read from level and species power band, never from a role or relation; any legal kill pays. Every body that fought and is alive when its fight closes also gains fight XP. The formula, values and rounding are in `01_entity_anatomy.md` §5 "Combat Experience". A multi-attacker kill's bonus goes to the first attacker; the co-attackers gain fight XP.
*   **Gold**: no kill creates coin, whether by a single-target attack, a skill, a multi-attack or an area attack (EXCH-02, decision 38; the area attack's `LVL × 5` was deleted by owner #1093 8025134361). The dead body's own coin is looted. No gold term reads a role (`TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE`).

### Death (No Role Is Exempt)
No role is exempt from death. When combat takes a defender to 0 HP the outcome is `KILL` (a lethal attack) or terminal `DEFEAT` (a non-lethal attack); both are recorded by the lifecycle phase as real, final deaths (`death_reason` `COMBAT` / `DEFEAT`, `is_permadeath` set). There is no rebirth, no generation counter and no hero-only exemption: the former "Hero's Journey" rebirth law (generations 1-3 reborn, generation 4 permadeath) was an undeclared resurrection and was retired (`TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION`, `intentional_divergences.md` §2.63). Continuity after a death is carried by new identities through reproduction, heirs and heirlooms, not by the same entity returning. A body that is dead stays dead: the passive branch gives it no natural heal or starvation drain and never rewrites it alive, a bare health change does not read it alive, and a death record with `combat.alive` True is a hard-law violation (`LAW-DEAD-BODY-READS-ALIVE`, `intentional_divergences.md` §2.256).

A death of old age is a death like any other: on the tick the body reaches its maximum age the lifecycle ends its life (0 HP, not alive, `death_record` `OLD_AGE`) and it leaves a corpse with its meat and whatever no heir took. No hit is involved, so there is no damage, kill reward, grudge, danger report or violent effect on the region.

### A Kill Is Final Within The Tick
Within one actions pass, actors resolve one after the other against a sliding state: in ascending id order, with the blows changing places among themselves by what is left over of readiness (section 7). A kill resolved earlier in the pass is kept even if the victim has an action of its own queued that tick: the victim takes no turn, its queued action ends, and nothing is recorded as rejected, because nothing was refused. The hp, death, last hit and reward already merged for it stay (`intentional_divergences.md` §2.230, `TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK`). A living body's action that is refused is still recorded, also when the reason is that its target died earlier in the pass, and it changes only that body's task. Who strikes first is not changed by this rule.

A body whose death is resolved in a tick takes no further action in that tick, and nothing that presumes it alive is applied to it afterwards: no move, no attack, no second death and no second kill reward. Effects that presume it dead (death record, corpse, decay, loot, transfer of what it held) apply as usual. Four phases enforce this today. In the actions pass such a body takes no turn. In the action step its running action stops: gathering or looting ends with nothing gained, and a shift pays nothing. Paid information gives it no lead. In the movement phase a body whose update already merged for this tick leaves it dead takes no move, so its killer is paid the kill reward once (`intentional_divergences.md` §2.231, `TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN`). Phases that still read the tick-start liveness are not covered: a body killed this tick can still trade tiles with a neighbour, get a guild quest written, hold its tile until the next tick (§2.231), and be healed by the town, which leaves it dead with health left (`TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT`).

Every hit in a tick is judged against the health the body has left after the hits already resolved in that tick, in phase order; a body whose health reaches 0 is dead in that tick, by the hit that took it there (`intentional_divergences.md` §2.255, `TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP`). A read-only hard-law flag, `LAW-ZERO-HP-NOT-ALIVE`, reports any applied state with `hp <= 0` and `combat.alive`.

---

## 5. Wound Infliction
A **Wound** is inflicted on a surviving defender when a single hit deals damage **strictly greater than 25% of the defender's Max HP**.
```python
is_wound = damage > (defender.max_hp * 0.25) and defender.alive
```
- Wound severity: `severity = min(1.0, damage / defender.max_hp)` (proportional, capped at 1.0).
- Wound type: derived from severity, not attacker role — `CRUSH` if `severity >= 0.8`, `SLASH` if
  `severity >= 0.6`, otherwise `PIERCE` (`WoundService.create_wound`, `src/engine/rpg_depth.py`).
- Wound penalty: severity-scaled, not a flat value — `atk_penalty = int(severity * 3)`,
  `def_penalty = int(severity * 2)`, `speed_penalty = int(severity * 2)`,
  `max_hp_penalty = int(severity * 10)` (applied as long as the wound is active). `atk_penalty`,
  `def_penalty`, and `max_hp_penalty` are subtracted from effective ATK/DEF/Max HP by
  `SkillScalingService.get_effective_stats()`; `speed_penalty` is computed and stored on the wound
  but is **not yet read** by `get_effective_stats()` — no move-cost/speed stat is currently reduced
  by wounds (tracked as a separate follow-up, not a bug in this formula).
- Wound Permanence: Wounds are permanent. No code path currently heals a wound — verified: the
  only production constructor of `WoundUpdate` is `CombatResolutionSystem._get_wound_infliction()`
  (`src/engine/combat.py:605-617`), which always builds `WoundUpdate(wounds_add=[wound])` and never
  populates `wounds_heal` or `scars_add`; `WoundUpdate.wounds_heal`/`scars_add` both default to `[]`
  (`src/core/updates.py:604-609`). A wound's penalty applies for as long as the wound exists on the
  entity. Permanent Scars — a lesser, persistent penalty replacing a healed wound — remain a
  data-model concept only: `scars_add` has zero production producers, and no mechanic currently
  creates a `ScarState` from a healed wound (this remains a settled, open follow-up, not
  implemented by any landed ticket).
- Tactical consequence (`TCK-20260824-TACTICAL-WOUND-SCAR-WIRING`): `TacticalDecisionSystem`
  reads the structured wound/scar penalty data — never re-deriving it — as an additional signal
  alongside the raw `hp_percent`/`hp_ratio` checks. All three are ways of carrying out a strike
  that has already won the comparison of chapter 4, "One comparison"; none of them is reached
  otherwise:
  - Cover-seeking gate: an entity whose active wounds sum to
    `WoundService.get_wound_stat_penalties(...)` `>= 9.0` (equivalent to a single wound at
    `severity >= 0.6`) takes cover from a ranged attacker independently of `hp_percent`. A flight
    from a ranged attacker also takes cover when there is some.
  - The same gate's `hp_percent` threshold is raised by `0.01` per aggregate scar-penalty point
    (`WoundService.get_scar_stat_penalties(...)` summed), capped at `+0.10` — a scarred entity
    takes cover at a durably higher HP than an otherwise identical unscarred entity at the same
    `hp_ratio`.
  - PROTECTOR guard-wounded-ally branch: an ally (or the group leader) with combined wound+scar
    distress `>= 5.0` (equivalent to a single wound at `severity >= 0.4`) becomes an additional
    guard-priority qualifier, alongside the existing `hp_ratio < 0.8`/`< 0.7` checks.

### 5.5 Which Blow (COMB-264, COMB-265; divergences 2.144, 2.330)
Before every blow, the first and each one after it, a body picks the one that hurts this enemy most: the plain blow, or a blow skill it knows (`src/engine/blow_choice.py`). A passive skill is never a blow, and a body that knows no blow skill strikes plainly.

A skill is weighed when the target stands in the skill's own reach (its `range`, longer or shorter than the body's, with the same weather rule as a body's reach), the body can pay its stamina cost now, and it will have rested by the tick the swing lands (this tick when readiness is 100, else when readiness is back at the rate hunger and lost sleep allow). The body compares the damage each would do by the formula of section 1 against the defence that blow meets (the target's defence, or its magic defence for a magical skill), not the skill's power number. The plain blow wins a tie, then the lower skill id.

A blow skill rests 60 ticks, about six blows at ordinary speed (`data/content/progression/skills.yaml`). Stamina lost while a swing is held costs one refused skill; the next choice sees the truth.

---

## 6. Area of Effect (AoE) Logic
For skills with a `splash_radius`:
1.  **Primary Target**: Receives 100% of the calculated skill damage.
2.  **Splash Victims**: All other entities in the radius are struck with **50%** of the attacker's base ATK (not rounded: 15 gives 7.5), reduced by their own Def by the section 1 formula. A splash is not aimed, so no section 2 modifier applies. Limit: the area attack's primary target takes no section 2 modifier either today.
3.  **Line of Sight**: Splash damage is blocked by solid walls/terrain.
4.  **Friendly Fire**: A splash victim is hit only if the content catalog calls it hostile to the attacker (`content_semantics.faction.are_entities_hostile`, real distance, `combat_engaged=True`) -- the same test the primary-target Friendly-Fire Law below uses. It is not decided by the four-value legacy `Faction` enum, which collapses content factions (`goblin_warband` and `orc_clan` share `MONSTER_HORDE`): same-bucket enemies are splashed, different-bucket allies and neutrals are not (`TCK-20260919-RAW-LEGACY-FACTION-ENUM-HOSTILITY-SWEEP`).

**Who is hostile to a non-people kind (CONFLICT-03, CONFLICT-05, decision 62; accepted 2026-11-19, #715 6985558474; implemented by the code step of TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS, until then the code reads faction hostility for monsters, divergence 2.107).** A kind that is not a people-kind (a species without the trait `keeps_coin_and_trades`, 2.103) is hostile by its
declared reason to fight (it hates the living, it guards a place, or it hunts by its diet), never by the faction it belongs to. The
friendly-fire test above reads the same declared reason for such a kind and the catalog faction only between two people-kinds.

---

## 7. Action Legality & the Readiness Gate
Every `ATTACK` requires the attacker's `readiness` to be at **exactly 100.0 or
higher** (`LegalityServiceV2.verify_attack_legality`). No blow is free of it: every blow is paid
from the readiness bar.

**Leaving a fight is an ordinary step.** A step away from an adjacent enemy draws no blow, for any
body, kind, way of fighting or reason for the step, and no step is withheld because of a blow it
would draw. A body that stays, or is caught up with, is struck by normal blows at the pace of its
enemy's readiness, so over a chase at most one blow lands for each bar the pursuer fills
(divergence 2.343).

**A flight that ended well.** When a choice no longer names a body that was being fled, the body
that fled is alive, and it does not see that one as on it or coming for it, it has got away: it
learns that it fled that opponent (ch04) and one escape is recorded, once per fled body per
flight. If it died, or turned to fight that body, nothing is learned and nothing is recorded.
Two limits: a fled body that is no longer seen counts as got away from, and a flight taken up again
later is a new flight, so its end is learned and recorded again.

**Between blows the fighter holds (CONFLICT-04).** A fighter adjacent to an engaged hostile whose
attack is not yet legal only because its readiness is under 100 does not step: it queues the swing
(a held `ATTACK`, or a held `SKILL` when section 5.5 picks one; reason `HOLD_BETWEEN_BLOWS`) and strikes when readiness reaches 100. It
leaves only by a decision (flight, keeping away, a declared ability, a walk that wins the
comparison).

A hit is recorded with every body that struck in it. `CombatComponent.last_hit_attackers` lists the attackers of the latest damaging hit and `last_hit_damages` the share each took, summing to `last_hit_damage`; `last_attacker_id` stays the first (primary) attacker for the death cause. Every blow has one attacker holding the whole of it. The next damaging hit replaces the set, so only the latest hit is remembered.

**Company.** Whether a body judges it can win counts its own companions as well as the other's: two or more within 4 tiles of it, or within 6 tiles of the enemy, raise its own band by one; its own are those of the same faction, while the other's side still counts faction or species (the rule is in ch04 §13.2; divergences 2.299 and 2.325).

**Flight or strike.** Which one a body does is decided by their bids in the one comparison (ch04, "One comparison"): an equal or weaker body with a way out flees, a cornered one turns on the attacker that is hitting it, and goes to it if it stands off, a rested stronger one strikes (divergence 2.295). The recorded combat posture takes no part. A way out is a place where the attacker could no longer reach it; a run into a dead end is none. When the straight way is a dead end, the body does not look for another way: neither sideways along the edge nor toward its home, even if that lies clear. A cornered child may strike: nothing keeps a child from striking, and this was already so before. The cautious and the much weaker are not excepted either; a child is weak by its numbers, not by a ban.

**No strike on sight.** A strike answering danger is aimed at a body that is engaged or closing, or at a near one only if the subject chose to fight it (divergence 2.298). A body that hit the fighter within the engagement hold (21 ticks) and is still in reach is engaged, so it is answered before the group's shared target. Between bodies of the same standing the order is: in swing reach now, on the body (ch04, "Who can be struck"), the chosen target, the stronger strike weight, the body already held; then the older target order (adjacent, hit the fighter within 10 ticks, a known attacker of an ally, the group's target by trust, lower health, nearer, lower id) (divergence 2.149, as amended). A hostile that targets the fighter but has not hit it has no standing from that.

**Permission ends with the engagement.** A recent hit between two bodies permits an attack between them, whatever their factions, for the engagement hold (21 ticks), so permission and engagement end together after a blow: a pair that traded blows may go on striking until 21 ticks after the last hit. A swing seen on its way permits the blow back too (below, "A seen swing counts as a hit would"). The 10-tick window (`ATTACKED_RECENTLY_WINDOW_TICKS`, D-13 in the deferred tuning decisions register) no longer bounds permission. It still orders equal targets, and still dates a hit where a body is judged to be coming for another or is located by the pain it caused.

A strategic retreat (the brain choosing COMBAT_RETREAT) takes no step of its own while there is danger: its step is the flight that wins the comparison, and the retreat goal bids what that flight bids.
The same holds for every walk, not only the fighter's own: an entity with an engaged, perceived, hostile entity orthogonally
adjacent takes no step from a stored navigation target (an idle walk toward an objective, a held move); it steps only on a target
a decision sets that tick (`MovementCandidateSelector.movement_target`).
A hostile it is not engaged with, coming within its attack reach (adjacent, for a melee body; divergence 2.270), prompts a fresh decision within two ticks (owner decision 32, "notice and decide"): the scheduler wakes the
subject's brain ahead of its cadence, and that decision is the one comparison, with no separate answer by posture.

**Who gets a verdict (2.269).** The engagement phase appraises one body per actor per tick, judged by the test tactical targeting uses
(`engine/hostility.relation`, decision 47). In order: the nearest attack target (faction-hostile or prey) gets a posture; with none, a wild pair
with a recent hit does; with neither, the nearest wary-of or threatening body updates the actor's combat-risk belief and opponent memory and gets
no posture. Legality is wider: it also permits a strike after a recent hit for any pair, and lets prey strike its hunter. The recent-hit wild
fallback has no perception check: a wild body that hit the actor, or that the wild actor hit, gets the posture even when the actor does not
perceive it. When there is no attack target, a posture and posture target stored from an earlier tick are cleared. The posture is recorded; it neither refuses an attack nor drives a step (divergence 2.296).

*   **Consumption**: A successful attack resets readiness by **-100.0** (a full reset). Movement
    does **not** cost readiness (`TCK-20260809-COMBAT-PACING-READINESS-MOVEMENT-DECOUPLE`) — it
    costs `stamina` instead (a price a tile by gait, section 8, separately
    regenerated by `StaminaService.tick_regen()`). Readiness is a pure attack-eligibility/cooldown
    gate: a step does not even ask how full the bar is. Movement previously also drained it, meaning any
    entity that had to travel to reach a hostile arrived readiness-depleted even with passive
    regeneration active — real corpus re-verification showed this capped the real attack-legal
    rate at ~1.3% even after the fixes below. Removing the double-cost raised it to a real,
    measured 28.5-36.6% on the same live worlds (`dungeon_crawl`/`urban_political`).
*   **No rest between two blows** (divergence 2.367): no stamina comes back while the readiness bar is filling and is not full, which is the whole
    time between two blows or skills (an unpriced act that is no strike is no such time, whatever the bar does): the tick that empties the bar, the swing and the wait after it. It is asked before the rate, so holding a tile does not
    get round it, and no foe is looked for: a meal or a change of gear empties the bar and a refused act takes part of it, and each does the same until it is
    full again. Sleep is the exception: `SLEEP` takes the whole bar at every execution and is no time between two blows, so a sleeping body (a held `SLEEP`
    or `REST`) gets its stamina back. A running action whose row keeps the bar standing (`bar: waits`) does not count the bar, so a short free gathering between two blows gives a few points back. Whether the
    bar counts is `stamina_between_blows` (`none`, or `returns`) in `data/content/combat/blow_settings.yaml`.
*   **What is left over counts**: below 100 a body gains its whole amount and is not cut at 100; at 100 or
    more it gains nothing, so the tick of a blow brings nothing. A blow takes 100. What is left over is always
    less than one tick's gain, so nobody saves up a second blow. A paid bed fills at most to 100 and takes nothing
    from what is left over; when a cost and a bonus arrive in one tick the cost is taken first. Pages show at most 100.
*   **The swing of a blow** (#1093 8178806107): a melee blow, a shot and a direct spell take time. The swing lasts half of the
    time between two blows of the striker (`share` of the `blow` row in `data/content/actions/action_rows.yaml`; a skill's
    row may name its own `swing_share`, below 1), to the nearest tick, halves up, at least one; a swing of one tick lands in
    the tick it starts. Bar, stamina and a skill's rest are paid at the start, and reach, sight, permission and stun are
    asked at the start only. While it swings the body stands still: no step, no other action, no push-aside, no swap, and
    nothing wakes it. The blow lands at the end of the swing, also when the target has walked away or out of sight. It is
    lost for two reasons only: the target is dead, or safe inside a building. Only the striker's death or collapse breaks
    it off; a hit, a stun or a freeze does not, and the striker cannot break it off itself. After it the body decides at
    once and may move, and it waits the other half while the bar fills before the next blow. A swing that lands on nobody
    is the event `swing_lost` with its reason. Area spells are not swings: one takes its own cast time on its chosen place
    (none exists yet), and the blow at everybody around a body stays instant.
*   **Order of blows in one tick**: among the blows of one tick, the attacker with more left over goes first; blows that
    start and swings that land take the same rule. Of exactly equal leftovers a seeded draw for the striker, its target and
    the tick says which goes first, not the lower id. Only blows change places; eating, resting, selling and working stay in
    id order. A kill stays final within the tick.
*   **A swing can be seen**: a swing under way at a body is an act of the striker against it, read from the open action
    record, not from the striker's task. A body that perceives the striker counts it as acting on it, beside a hit and a
    closing step, so a need that is pressing gives way to it. On the tick after the swing starts its target decides, once,
    also a body with a running action (`busy_wakes.swing_seen` in `data/content/strategy/interruption_settings.yaml`; a
    body with no running action whatever that line says). Not a sleeper, a body that does not perceive the striker, a dead
    or collapsing body, one in its own swing, or one already holding STRIKE on the striker. The swing is also a present
    threat (next bullet), so `busy_wakes.threat` can wake a busy body for it as for any threat.
*   **A seen swing counts as a hit would**, also from a striker that was no enemy: the body it is aimed at, when it perceives
    the striker, may strike back before the hit lands, is engaged with it, reads it as a present threat (within the
    striker's reach, as for a hit) and ranks it as attacking it. It permits the one swung at only: an own swing permits the
    swinging body nothing. A swing not yet landed does not count against a flank's ally (the ally test reads hits only).
*   **Engaged hold**: the hold is at least the longest interval between two blows of one body, 21 ticks, plus how much the
    swing shares in the data differ in length over that interval (nothing while every blow takes the same share).
*   **Passive Regeneration**: Every tick, an entity below 100.0 readiness regenerates by its own
    `readiness_speed` stat (`CombatComponent.readiness_speed`). This closes a gap
    between the documented kernel contract (`docs/engine/contracts/minimal_kernel.md` §5,
    "Readiness Accumulation") and the source: prior to
    `TCK-20260809-COMBAT-ATTACK-LEGALITY-ALWAYS-FALSE-INVESTIGATION`, no passive regeneration
    existed anywhere in the pipeline — readiness only ever decreased, and the only restoration
    path was a narrow town-specific REST action (+10.0, `src/engine/town_resolution.py`).
    **Quickness**: `readiness_speed = 10 x min(2, 1 + p / (p + 49))`, p the points of agility above 5. No body
    gains less than 10 a tick from low agility. Agility 15 gives 11.7. The limit of 2 is on everything that
    quickens together. The same function derives it for a body that is compiled, spawned, born or rebuilt
    (`COMB-318`).
*   **Friendly-Fire Law (permission is symmetric, CONFLICT-03)**: whether one party may attack another is a fact about the
    pair and holds in both directions (`LegalityServiceV2._attack_permitted`, `src/engine/legality.py`); an attack the pair does
    not permit is illegal (`ReasonCode.FRIENDLY_FIRE_ILLEGAL`). Permission follows *declared* hostility and missing data declares
    nothing. A faction *declares* data when the catalog has a perspective for it or a relationship row toward the other
    (`_declares`). (1) Both sides declare: legal both ways if either side's `FactionSemanticsService.is_hostile_compat` says
    hostile. (2) Exactly one side declares: that side's verdict decides both directions. (3) Neither declares: the legacy fallback,
    where only a shared legacy faction is illegal. A "contextual threat" (`wild_beast_pack`) differs only in when it *chooses* to
    fight, never in whether it may (decision layer, parked contextual engagement). Hostility for
    `contextual_intruder_groups`-classified relationships (real content: `data/content/social/perspectives.yaml`) resolves from
    real combat-engagement state, not a hardcoded assumption of non-intrusion. See DEV-016.
    **Wild pairs (decision 47, 2.222):** the faction verdict is dropped, and permission is the same from both sides: an attack is legal when
    either party hit the other within `ATTACKED_RECENTLY_WINDOW_TICKS` (10 ticks, the typed hit record read through
    `tactical_threat.attacked_me_recently` in both directions) or *either* party appraises the other as PREDATION, or *either* party perceives the other and knows from a held report that it attacked its own side
    (chapter 04 section 14; whether that party can win is not asked, and permission alone gives nobody a target). No task is read: an attempted attack always names its
    own target, so a task read would let every attempt permit itself. A task never decides permission, so a prey may strike its predator between the predator's blows; whether it *chooses* to is the decision layer's. Limits: a fed
    attacker whose blows come more than 10 ticks apart loses permission between blows, whatever its task; `attacked_me_recently` reads the
    victim's last hit record, so in a pack only the last hitters count (an earlier fed pack member is not covered unless it is hungry, which PREDATION covers);
    and a fed chaser that never hits has no permission (correct). A predator's PREDATION also depends on its hunger (appraisal `HUNT_HUNGER`), so a fed predator returns permission to
    the recent-hit test alone.
*   **Limit, the reach of a hunt**: a hunt starts only when a hungry hunter (hunger at least `HUNT_HUNGER`) perceives game it believes it can overcome within 10 tiles (`opening_steps.HUNT_RADIUS`; the tactical pass looks no farther). A hunt does not go looking for prey farther off (other food steps may walk the hunter elsewhere), so where the game happens to be when hunger passes the line decides whether there is a fight at all: a small change in movement can remove a world's only fights (TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE).
*   **Species-hostility escalation preserves the law**: `is_hostile_compat` resolves through
    `RelationProjectionService.project_relation()`, whose species-hostility escalation step
    (`src/content_semantics/relation.py`, real content: `data/content/social/species_relations.yaml`)
    can upgrade a projected label toward `enemy`/`threat` using `axes.hostility` for the
    attacker/target species pair, but only ever *upgrades* the label the pair would have without it,
    the alignment fallback included (an enemy stays an enemy) — it is gated off entirely whenever
    `source_faction_id == target_faction_id`, so a species entry can never make a same-faction
    attack legal, and it is fail-closed on a fixed label ladder
    (`neutral`/`threat`/`intruder`/`enemy`), so an off-ladder perspective-declared label such as
    `ally` or `protected` can never be escalated into hostility. This is what keeps the
    Friendly-Fire Law intact once species-level hostility feeds attack legality
    (`LegalityServiceV2.verify_attack_legality`, `src/engine/legality.py:243`).
*   **Range & LoS**: Attacks additionally require the target within `effective_range` (melee: must
    be exactly adjacent) and unobstructed line of sight. A body's range is its worn weapon's, else its own
    reach (`01_entity_anatomy.md` § "Derived Combat Stats"); a wound or a level does not change it.
*   **Unrecoverable-Failure Task Reset**: An `ATTACK` task that fails with
    `ReasonCode.TARGET_INCAPACITATED` (the target died or otherwise became inactive since the
    attack was chosen) resets the entity's task to idle (`ActionRoutingPhase.route()`,
    `src/engine/pipeline_phases/actions.py`), mirroring the file's own established survival-action
    (`EAT`/`REST`/`SLEEP`) success-reset pattern. Without this, the stale `target_id` kept the
    task classified `ENTITY_ACT` with a non-empty payload — which bypasses the scheduler's own
    tactical-brain-cadence gate entirely (that gate only applies when a task's payload is empty)
    — so the same failing attack was re-dispatched every tick readiness recovered from the real
    illegal-target penalty (`-50.0`, ~5 ticks to regen), confirmed via live corpus trace to
    repeat for 180+ real ticks against the same dead target with no natural end
    (`TCK-20260809-COMBAT-STUCK-ATTACK-TASK-DEAD-TARGET`). `OUT_OF_RANGE` is reset the same way
    (`TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED`): it was
    once left in place on the reasoning that range may close via a fresh pursuit decision, but the
    held payload is non-empty so no fresh decision ever came, and a melee pair that stayed
    diagonal (Manhattan 2: melee adjacency is orthogonal, world rule MOV-07) re-swung 267 times in
    one run. Clearing it returns the entity to the brain, whose tactical pass pursues whenever an
    attack is not legal. `INSUFFICIENT_READINESS` is deliberately **not** reset: readiness regens
    and the same swing can then land.
    The same law ends a held gathering task: an `INTERACT` on a resource node that is missing or has no
    charges left is reset the same way (see Bible 03 section 3, `TCK-20261008-A-HELD-INTERACT-ON-A-DEPLETED-OR-MISSING-NODE-IS-NEVER-RE-DECIDED`).
*   **Whole-Tile Reach Distance**: positions are whole tiles (world rule MOV-07, Decision 25), and
    every reach check measures one distance: the Manhattan distance between the tiles the two
    positions stand on (`LegalityServiceV2.get_manhattan_dist`, each coordinate read as `int(pos)`,
    as occupancy, terrain and building lookups read it). Attack legality (`verify_attack_legality`)
    and pursuit completion (`MovementCandidateSelector._target_in_attack_reach`) both call it. The
    range they compare it with is one too (divergence 2.270): `LegalityServiceV2.effective_attack_range`
    (range x the weather perception factor of the attacker's region) judged by `in_attack_reach` (melee
    needs distance 1), read by attack legality, pursuit completion and the decision-32 wake, so
    a pursuer stops exactly when the range allows a swing. Weather never puts an adjacent body out of
    reach: the factor applies only to reach beyond adjacency, so the effective range never drops below 1
    for a body whose range is 1 or more. The long-distance flow-field step toward the
    town centre (`NavigationSystem.get_next_step`) is a one-tile step along the flow vector's
    dominant axis (a tie takes the y axis, as the local step does); it used to add a unit vector
    and leave the entity between tiles, where the truncated legality distance and the float
    pursuit distance disagreed (`TCK-20261006-ATTACK-LEGALITY-TRUNCATES-MANHATTAN-DISTANCE-BUT-PURSUIT-REACH-DOES-NOT`).
*   **The World Has an Edge; a Chase Leads Only a Destination**: a tile outside every declared region is not part of the world (Bible 06): `verify_occupancy` refuses it (`OUT_OF_BOUNDS`) and the hard law `LAW-POSITION-IN-WORLD` names any committed position outside the union of the region bounds. An intercept leads a target that is walking to a destination (2 tiles along its path); a target that is itself pursuing is aimed at where it is, because its own aim point is another intercept point and two chasers leading each other's leads never converge. A held task whose target the entity can no longer perceive is let go. (The chase-duration limit waits for Phase B: `chase_ticks` is never incremented.)
*   **Two Closing Bodies Meet** (COMB-012, the congestion ladder; `src/engine/closing_step.py`): for a move that closes on a body (pursuit, intercept,
    bracketing; never a retreat, a flight or a kiting step) two rules run ahead of the ladder, both on the movement phase's working state, with nothing stored.
    First, *arrived because the target came*: when the target, whose own held move closes on this body (pursuit, intercept or bracketing), has already moved
    this tick and now stands within attack reach (the one reach rule,
    `in_attack_reach` with the effective range), the body does not step, and this is an arrival, not congestion (no wait, oscillation or failure count); the
    held move then ends by the completion rule. A target that only passes by is stepped after. The movement phase settles two moves of one tick: it reads the
    target's held move as the engine, and the body learns nothing from it. Second, *wait out a claim*: when the step is refused because another mover claimed the tile this tick, and that
    tile is orthogonally beside the target (so it touches both bodies), the body waits instead of sidestepping. The wait counts in `wait_count`, and from
    wait count 2 the ladder runs unchanged. A body that may not step (frozen or stunned) does not step by any rung or by a position swap, is not struck for stepping, and its `wait_count` does not grow. A blocked body reroutes, onto a tile it could legally step to, from its second wait on, and a closing body waits out a same-tick claim
    only below that count.
*   **A Closing Body Steps Round Toward Its Target** (COMB-012; `MovementSystem._find_sidestep`): the sidestep takes the neighbor with the fewest hostiles beside it,
    then the one nearest the destination. In a move that closes on a body (pursuit, intercept, bracketing) that body is not counted: a tile beside it is where the
    move is going. It is counted when it stands on the refused step itself. Every other hostile is still counted. Before, a chaser whose step was blocked beside its target stepped back and forth without reaching it
    (`TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY`).
*   **An Action Task Does Not Walk**: movement runs on `navigation.target`, whatever the task kind, so an entity that holds an
    action task (`ENTITY_ACT` with a payload: ATTACK, SKILL, INTERACT, HOLD) must not keep walking on a target an earlier
    decision left behind. The ATTACK and SKILL emissions clear the navigation target (`tactical.py`); an entity holding an action
    task is neither offered a move (`MovementCandidateSelector.select`) nor moved (`MovementPhase.route_movement_intent`) unless
    that tick sets a target of its own (`MovementCandidateSelector.holds_action_task`); and live retargeting onto the entity named
    in `payload["target_id"]` applies only to entity-tracking moves (pursuit, intercept, bracketing, kiting, guard), never to an
    action holder (`resolve_live_tracking_target`). Before this an adjacent ATTACK holder was live-retargeted onto its target's
    occupied tile, the refused step fell to the sidestep ladder (`MovementSystem._find_sidestep`) and the attacker stepped off
    adjacency (COMB-009/272). The cost: an attacker whose target steps away no longer closes the gap
    through live tracking; it closes after OUT_OF_RANGE returns it to the brain, which for an idle entity runs once per
    `strategic_intelligence` cadence (10 in the live NORMAL policy, `policy.py:92`). A body holding STRIKE does not wait for that
    turn once its quarry is in its reach: it strikes or goes on. It is woken while the quarry stands in reach, and on the tick after the quarry steps out of reach (the way a pursuit that just ended on reaching it
    loses it again). Beside a quarry it never reached, with no way to it, it still waits for its turn (`docs/engine/contracts/tactical_contract.md` section 5, "Wakes of a fight").
    **A chase that has arrived is decided in that tick** (divergence 2.362): on the tick after a step, the chaser's or the quarry's, has brought a pursuit, an intercept or a
    bracketing move into reach of the living quarry the chaser perceives and has a line of sight to, its brain is asked. Actions are resolved before steps, so a swing begun then starts with the quarry still beside it. No blow starts by itself.
    A target that this tick's OWN update clears and does not set (`navigation.target_clear`: a typed wait's HOLD, an ATTACK or
    SKILL emission, a kill, a collapse) is not walked on that tick either: the movement phase reads the tick-start entity, which
    still carries the target the update is removing, so `movement_target` returns no target for such an update
    (`TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP`). The movement mode HOLD means "takes no step of its own until a decision
    moves it": the typed waits (AWAIT_QUARRY, HOLD_CHOKEPOINT) clear the stored target in the update that sets
    HOLD; HOLD ends at the subject's next decision that sets a walk (reset to WANDER) and, for a collapse, when its sleep ends; a
    reset never ends a HOLD while an action task is live (`hold_mode.hold_reset_kwargs`; the limit is stated in
    `docs/engine/contracts/tactical_contract.md`, chokepoint hold).
*   **Withheld-Action Task Reset**: The action router (`ActionRouter.execute_action`) reports `ReasonCode.ACTION_NOT_THE_HELD_INTENT` when the
    attacker's held intent does not permit an `ATTACK`/`SKILL` (the held action permits no attack, or the target is not one it is about; no held intent
    forbids nothing), and `ReasonCode.UNSUPPORTED_ACTION` for an action no handler recognises. Both are unrecoverable for the task that carried them, so
    the task is cleared to idle exactly as for `TARGET_INCAPACITATED`, whatever the action kind, and the brain re-decides. The task annotation does not
    carry the previous tick's `reason`: a `reason` that sits beside an `outcome` is an earlier annotation and is dropped before the new one is written
    (`TCK-20261005-SILENT-NO-OP-RETURNS-IN-ACTIONROUTER-HOLD-THE-TASK-AND-ANNOTATE-FALSE-SUCCESS`). The recorded combat posture is not a gate
    (divergence 2.296).

## 8. Terrain Movement Cost (D72, divergence 2.124; time, D75, divergence 2.126)
Each terrain declares its own movement cost in content: `move_cost_multiplier` on its entry in
`data/content/world/terrain.yaml` (`TerrainDefinition`, required, greater than zero). A terrain with no
declared cost is a compile-time content error, never a silent 1.0. The factor is TIME (D75): a step
onto a tile holds the entity's next step back by the ticks the walking clock gives for that body and that
tile (below), counted from the carried previous value, or from the step's tick. The unused part of a tick is
kept, so 1.25 ticks a tile is really 1.25. While the tick is earlier the entity is held, with no failure and
no wait count. A position swap and a yield displacement pay the time of the tile they move the entity onto
and respect the hold. Movement priority (COMB-374): a body under 30% hp has priority 100 and every other body 0; the entity role adds none. A yield displaces the occupant only when the mover's priority is strictly higher, so at equal priority nobody is pushed aside (owner, #1093 7891135926). An entity takes at most one
step per tick, so a body that takes one tick a tile is no faster on a road (0.5) than on plain, while a
slower kind does gain from a road; on forest, cave and ruin (1.5) a one-tick body alternates one and two
ticks. A step asks nothing of the readiness bar, which is for blows and skills only: a body that has just
struck may walk at once. The movement mode and the weather do not change how fast a body walks. The cost is looked up by exact catalog id through
`src/content/terrain_cost.py` (`terrain_cost`); there is no name table in code and no case folding
(D56). `WorldCompiler` refuses a world whose terrain holds an id the catalog does not declare
(`InvalidWorldSpecError`, naming each one), and its base fill is the catalog id `plain`.

| Terrain | Cost | | Terrain | Cost |
|---|---|---|---|---|
| plain, grass | 1.0 | | road | 0.5 |
| forest, cave, ruin | 1.5 | | swamp, river | 3.0 |
| mountain | 4.0 | | snow 1.6, volcanic 1.4 | (kept as declared; no owner ruling) |

A river stays walkable (3.0). Cave, ruin and river are D33 placeholders. Per-body movement styles
are a later change (M1). The numbers `terrain.yaml` declared before D72 were read by nothing; they
are replaced by the ruled values above.

**The walking clock (divergence 2.336).** One number says how long a tile takes a body:
`max(tile cost x kind x gait, 1.0) x load x wounds`, where gait is 1 for a walked tile. With neither load nor a slowing state a walked tile is `tile cost x kind`
as it stands, so the part of a tick a road saves counts, up to the one step a tick movement allows. The
numbers are content.

- **Kind** is the walking ticks a tile of the body's species. A species without the value is a content error at load.

| Ticks a tile | Kinds |
|---|---|
| 1 | wolf, dragonkin |
| 1.25 | human, elf, goblin, lizardfolk, spider, spirit, small plant eater |
| 1.5 | orc, dwarf |
| 1.75 | undead, troll |
| 2 | slime |

- **Load** is the weight of everything in the bag, plus any worn or held item that is not in the bag, against the body's
  capacity: `(50 + 3 per point of effective strength above 5, never less than 50) x size`, size 0.7 for a small body, 1 for a
  medium and 1.6 for a large one. Up to a quarter of capacity costs nothing; from there the factor rises evenly to 1.4 at full
  capacity and no further.
- **Wounds** are the pace of the slowing state the body holds (below).

**Who gets a contested tile.** The body that started towards it first: the start of its step, earlier by the ticks it has
waited since its last step ahead (at most 5; a step back or a push aside leaves the count), smaller first; between equals the lower id.

**A refused step costs nothing.** A step refused because the tile was taken leaves position, step time, move record,
region, last position and the back-and-forth count as they were, gives the step's own stamina back and adds one tick of
waiting.

Weather is not a factor of the walking clock.

**Running (divergence 2.337).** A run tile takes a fifth less time than a walked one (gait 0.8, never under one tick) and costs 6 stamina where a walked
tile costs 1. A species may name its own run factor: the wolf's is 1.0, so its trot costs no breath and is no faster. Whether to run is weighed at every
tile. A walk carries what it is worth: the bid of a flight that won, or of a strike that won while the quarry chased moved lately and is not coming closer
(as the danger reading sees it, within its four tiles; farther off, a moving quarry always counts as leaving).
Every other walk is worth 0 and is walked. A body runs the tile when that worth times the share of time saved is more than 15 times the share of its
stamina it has spent once the tile is paid, and it is neither out of breath nor short of the price. A road saves nothing, because walking there already
takes the least a step can take.

**Out of breath.** A body whose stamina drops below 10 holds the state `out_of_breath` until it is back at 30 or more, or it dies. It takes 1.4 times as
long a step, cannot run, and is offered and may use no skill. Its blows are not weaker. The numbers are in `data/content/combat/body_states.yaml`, and the
lines are points of stamina, so a larger largest stamina does not move them.

**A badly hurt body is slower (TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS).** A body whose health share (`hp / max_hp`) drops strictly below 0.70 holds the state `injured`, a status
effect, until the share is 0.80 or more, or it dies. It is entered and left where health is committed (hits, hazard and starving losses, natural healing, the rise a level-up gives, a change of `max_hp`) and
at world compile (`src/engine/body_states.py`, rule in `src/content/body_states.py`). A step of such a body takes `max(tile cost x kind, 1.0) x load x 1.4` ticks: an unloaded body of a one-tick kind pays 1.4 on a road and on plain ground alike. With several
slowing states the slowest pace counts; they do not multiply. A blow slows the next step, not the one being taken. The thresholds and the pace are provisional values in
`data/content/combat/body_states.yaml`; the same 0.70 is what the brain's wounded term and near rule, how strong a body looks, and
the `wounded` sign of an opponent estimate read. Two other places keep their own share: the guard-a-wounded-ally branch (an ally below 0.7,
the leader below 0.8, written in `src/engine/tactical.py`) and the self estimate's `wounded` constraint (below 0.5).

**Routes weigh the cost (D75 route step, divergence 2.128).** The route toward a target is the greedy axis-dominant walk unless a bounded A* over the declared
terrain cost (`src/engine/route_search.py`, node cap `ROUTE_NODE_CAP`) finds a cheaper one, in which case the entity takes the first tile of that route. A road
(0.5) therefore draws a walk toward it when it saves cost. The search reads the true terrain map as common knowledge of the land, weighs terrain cost only (no hazard;
walls, buildings and other entities stay with the sidestep and reroute ladder), and a search over its cap falls back to the greedy step and is counted.
