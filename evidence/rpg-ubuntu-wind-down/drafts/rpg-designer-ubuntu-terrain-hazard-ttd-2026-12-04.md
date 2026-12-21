# Terrain hazard drain: intended time-to-death per hazard level (design read, revision 3)

rpg-designer-ubuntu, 2026-12-04. Design read only, no code.
For: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN.
Dispatch: owner #1045 7417082241, item 1 (3). Owner context: #1045 7410095274, item 4.
Read against main 183db2e9c.

**Revision 3.** The owner has answered (#1045 7417411510):
- option A with level 2 = 2.5 days;
- natural healing pauses, but a kind's innate regeneration does not (§3, rule 2);
- species immunity is added to this ticket (§7).
§6's questions are answered, and the text below is the approved design. Revision 2 was fe0e1da0….

**Revision 2 (reconciled).** Checked against:
- the ticket (sha256 38f9641d…), u24 rpg-designer's read e6470b39… and the owner ask 62cbd046…, all verbatim in #1045 7417369557 (drafts file dfbb0318…);
- the rule owner's view of revision 1 (#1045 7417342305).

Changes from revision 1:
- the per-level table moves to data/ with load-time validation;
- cadence and clock answered (§3a);
- tolerance stated for AC2 (§3b);
- order and the contents of the same PR follow the rule owner's conditions (§5);
- the 120-HP escort figures added.

No conflict with the ticket or with e6470b39: that read's C4 is this ticket, and option A here gives what it asked for, a drain measured per hour or per day, with its values in data.

## 1. What the code does today (main 183db2e9c)

- The drain is `int(hazard_level * (1 + calamity_intensity) * 10)` whole HP, every tick (`src/world/environment.py:34-41`, applied in `src/engine/world_dynamics.py:88`). MIASMA multiplies it by 1.5. Faction immunity sets it to 0.
- One tick is 36 s and one day is 2400 ticks (Bible 05; `natural_healing.py`).
- For a healthy 110-HP human, that gives these times:

| Level | Regions on main (examples) | HP per tick | Time to death |
|---|---|---|---|
| 0.1 | (the smallest nonzero level) | 1 | 110 ticks, about 66 min |
| 1.0 | river_ford, judgement_arena | 10 | 11 ticks, about 7 min |
| 2.0 | deep_forest, wolf_den, old_mine, bandit_road (to go to 0 under 7410095274) | 20 | 6 ticks, about 3.5 min |
| 3.0 | goblin_camp, orc_stronghold | 30 | 4 ticks, about 2.5 min |
| 4.0 | moon_cave, undead_battlefield | 40 | 3 ticks, under 2 min |

- The drain is a flat amount of HP. A 30-HP animal therefore dies about 4 times faster than a 110-HP human in the same land, so the rule is not kind-neutral.
- Natural healing (1 HP every `9600 / max_hp` ticks awake) cannot offset the drain at any nonzero level.
- Compare the two other slow killers in the code:
  - starvation kills a full-health body 6000 ticks (2.5 days) after the starving line (`starvation.py`, owner decision 36);
  - natural healing restores a body to full in 4 days awake or 2 days resting (owner decision 42).
- The lane B traces on the ticket (logs 198739c7 and 7dc98309, 30 of 30 escorts) put a 120-HP escort at 6 ticks on level 2.0 and 4 ticks on level 3.0.
- Divergence 2.30 and Bible ch05 §3 intended "slow attrition over a long campaign". No per-tick number was ever set against HP.
- So terrain kills about 1000 times faster than hunger. This is why caravan guards are gone by tick 5. Step A (#1045 7409943355, relayed in rpg-planner-ubuntu-terrain-hazard-sources-2026-12-04.md, sha256 aab4acb9…): bandit_road at 20 HP/tick kills a 120-HP guard at t5, and goblin_camp at 30 HP/tick kills at t3.

## 2. Genre convention (SUGGESTION, labelled as such)

- In tabletop and computer RPGs, a whole region's ambient hazard wears people down over an expedition, not within one exchange of blows. Examples:
  - extreme cold or heat in D&D 5e: a save once per hour, failure brings exhaustion;
  - the Darkest Dungeon and Pathfinder pattern of attrition over the length of an expedition;
  - the survival-game convention: a cursed swamp drains you over hours to days.
- Lethality measured in seconds belongs to small, visible, avoidable hazards (lava, a gas cloud, a trap tile), which are a different mechanism. It does not belong to a region-wide tag.
- The level should decide how long a body can stay, and so what kind of venture the land allows:
  - rough land: a week of camping hurts, crossing it costs little;
  - deep or dangerous land: an overnight stay is a real cost;
  - hostile land: a day trip is the limit;
  - cursed land: a short raid, only with preparation or protection.
- Fit with the owner's direction (fantasy RPG core first, #715 7131896269): a hazard paced in hours gives a person's strategy time to matter. It can sense the land, choose a route, retreat, or prepare. A hazard that kills in minutes decides the outcome before any strategy can act.

## 3. Intended time-to-death (recommended, option A)

Definition: the time for a full-health body, of any kind or size, standing still in the region without immunity, from entering at full HP to death. Calamity and MIASMA at 0. A wounded body dies sooner, in proportion to its missing HP, the same shape as starvation.

Formula: **T(level) = 10 / 2^level days**, so each extra level of hazard halves the time.

| Level | Time to death T | Ticks | A typical visit costs (fraction of max HP) |
|---|---|---|---|
| 0 | never (ENV-08: settled land and the near wild) | none | 0 |
| 0.5 | about 7.1 days | about 16,970 | a 2-hour forage: about 1% |
| 1.0 | 5 days | 12,000 | an 8-hour overnight: 7% |
| 1.5 | about 3.5 days | about 8,485 | overnight: about 9% |
| 2.0 | 2.5 days (the same as starvation's pace) | 6,000 | overnight: 13% |
| 2.5 | about 1.8 days | about 4,243 | overnight: about 19% |
| 3.0 | 1.25 days (30 h) | 3,000 | a 2-hour raid: about 7%; overnight: 27% |
| 3.5 | about 21 h | about 2,121 | a 2-hour raid: about 9% |
| 4.0 | 15 h | 1,500 | a 2-hour raid: 13%; overnight: 53% |
| 6.0 (open-ended, decision 12) | about 3.75 h | 375 | a 2-hour raid: 53% |

Rules that go with it (all SUGGESTIONS for the rule owner):

1. **Relative to max HP, period-based, staggered by entity id.** Lose 1 HP every `round(T_ticks / max_hp)` ticks. This uses the same shape as `starvation.hp_loss` and `natural_healing.hp_gain` and adds no new state field.
   - **The values live in data/** (ticket AC2; rule owner condition (a)): the anchor (10 days at level 0) and the halving base (2 per level), or an explicit table of level to T. Either way they are validated at load: T must be > 0 and fall as the level rises, every authored level must resolve, and a malformed entry refuses the load. It is kind-neutral: a rabbit and an ogre get the same T.
2. **Natural healing pauses while a nonzero drain applies to that body** (the same as at the starving line; owner #1045 7417411510). Only `natural_healing.hp_gain` pauses. **A kind's own innate regeneration never pauses** (owner). No innate HP regeneration exists on main today: `rpg_depth`, `starvation` and `sleep_debt` regenerate stamina and readiness, not HP. So this exception binds the future: an innate regeneration, when one lands, is its own declared property on the kind and its own mechanism, never gated by this pause. A body immune to the region's kind has a drain of 0, so it heals as usual. Without this, healing (4 days awake) cancels any drain of level 1 or lower and T becomes meaningless. In the fiction, you do not recover inside hostile land. Resting outside the region restores you as usual.
3. **Calamity and MIASMA multiply the rate**, so T is divided by `(1 + calamity_intensity) × 1.5 if MIASMA`. This keeps today's meaning of those factors.
4. **Unchanged:**
   - faction or native immunity (ENV-02 / Bible 05 "Native Endurance");
   - death attribution: a same-tick combat kill keeps its record (2.62), and wounded then finished by drain is still violent under ENV-07;
   - ENV-07: ambient deaths add no trauma;
   - the +1.0 sleep debt from environmental fatigue (Bible 05 Hazard Impacts; not in scope here).

### 3a. Cadence and clock (the ticket's "Durable state, lifecycle and clocks")

No new clock rule is needed.
- The drain stays where it is: world_dynamics runs every tick (must_run_every_tick).
- On each tick it removes 0 or 1 HP, decided from the tick index plus the entity id, as `starvation.hp_loss` does with its own ordinal. A governor that changes other cadences therefore skips no loss.
- "Per day" is a reading of T, not a scheduler. No per-day bucket is kept, and no state carries over between ticks.

### 3b. Tolerance for AC2

Measured on a full-health, non-immune body holding still in a region of each level, with calamity and MIASMA at 0 and healing paused:
- the measured time to death must equal T within ± one period (`round(T_ticks / max_hp)`) plus the id stagger, which is under 1% of T for bodies of 100 HP or more;
- for small bodies the bound is ±2 periods;
- body sizes to test: 30, 120 and 300 HP.

Why this curve:
- level 2 equals the starvation pace, so the two "slow death" clocks share a scale;
- each level doubles the danger, so levels 3 to 4 stay seriously dangerous;
- the curve has no ceiling and stays defined for the open-ended levels the generator authors (decision 12);
- the smallest levels cost little on a trip but still matter over a long stay.

## 4. Options not recommended

- **B. Linear, T = 5 / level days** (1→5 d, 2→2.5 d, 3→1.7 d, 4→1.25 d). Simpler, but cursed land at 4.0 becomes barely worse than deep forest, and the top authored levels lose their meaning.
- **C. Keep the flat HP drain and make it slower** (for example `int(level*10)` once every 100 ticks). The smallest change, but it keeps the size bias (small bodies die several times faster), still rounds whole HP, and still leaves healing able to cancel low levels.
- **D. A fixed T per named band** (a table, not a formula). Easy to read in content, but the open-ended and generated levels (1.0 to 4.0 and above) would need band edges, and a formula avoids that.

## 5. What it changes, and what it needs (for the planner and the owner)

- **Mortality changes a great deal.** On frontier_living_world at 10,000 ticks, 232 of 233 deaths were hazard drain (ENV-07 record, base 54c31ee73). Option A will make gate worlds far less deadly, and SimQ, gate baselines and population figures will shift. Under 7410095274 item 1, any baseline value that moves needs **its own owner ask with measured numbers**. Nothing is re-baselined under this read.
- **Bible and catalog wording.** Bible 05 "Hazard Impacts" (including the ENV-08 sentence "0.1 already costs … a two-gather forage visit") and the world-rules catalog need the new pace. That is rule-owner work. I do not edit `docs/world_rules` or Rule IDs. This read is input for rpg-planner and the owner.
- **A parity ledger entry and an intentional divergence** (rationale class: Intentional Gameplay Change) are owed in the same change.
- **Order** (rule owner condition (b)): first the caravan PR (bandit_road set to 0, the spawn tiles, the 2.30 text), then the urban re-measure (#1045 7407915414), and only then this code. Each baseline that moves is its own owner ask with measured numbers.
- **The same PR carries** (rule owner condition (c); ticket AC3): Bible 05 Hazard Impacts, the ENV rule text, the WORLD-029 and WORLD-060 parity entries, and a divergence entry. 2.30's correction belongs to the caravan PR (C1), so this PR adds only its pointer to the new pace.
- **Measurement to confirm the change (a suggestion).** A focused scenario of one body per level and a few sizes, at full HP, holding still, comparing the measured time to death with T within the period-rounding tolerance. Plus one gate-world read showing deaths spread over days instead of clustering within a few ticks. Per the owner's varied-but-reasonable rule, judge variety across seeds, not "0 hazard deaths".

## 6. Open questions for the owner (only these change the outcome)

The rule owner agrees with option A and with both recommendations below (#1045 7417342305). The owner's answer waits for the combined view, including u24 rpg-designer's read on fantasy kinds (for example undead or spirits under "healing pauses") and on native-region rules. I see no conflict there: a kind that does not heal naturally is unaffected when healing pauses, and immunity is unchanged.

1. Is the anchor right: **level 2 = 2.5 days, the same as starvation**? Shifting the anchor scales the whole table.
2. Should healing **pause** under drain (recommended), or only slow down (for example at half speed, like the "weakened" stage)? If it only slows, T has to be read as net of healing, and level 1 or lower may never kill a resting body.

## 7. Species immunity (owner #1045 7417411510, item 3; revision 3)

- **Where it lives.** A new optional field on `SpeciesDefinition` (`src/content/schema.py`): `hazard_immunities: List[str]`, empty by default. It takes the same name and shape as `FactionDefinition.hazard_immunities`, and is authored in the species data under data/content. A species with no list loads exactly as before.
- **The load check (name-free).** Every value must be a known hazard kind. Today `hazard_kind` is free text, so the change adds **one hazard-kind vocabulary in data**, which the existing kinds (PHYSICAL, NATURAL_TERRAIN, TOXIC_GAS, UNDEAD_CORRUPTION, ARCANE_CORRUPTION) seed. The same vocabulary is checked in three places:
  - a region's `hazard_kind`;
  - a faction's `hazard_immunities`;
  - a species' `hazard_immunities`.

  An unknown value or a duplicate refuses the load. No code names a species, faction or kind (owner: name-free).
- **The union in `calculate_hazard_drain`.** Immunity = the faction's set ∪ the body's species set. Resolve the body's species id through the species catalog, the same way the faction id resolves today. A body with no species gets an empty set. If the region's `hazard_kind` is in the union, the drain is 0. The method's existing NOTE ("if species-level hazard_immunities is ever added … union") becomes the code and is deleted. The faction-only reading in Bible 05 "Native Endurance" and in ENV-02's text gains the species half in the same PR (condition (c)).
- **Content (a suggestion for the rule owner and the u24 designer, not a decision).** Move a native endurance to the species where it is a fact of the body rather than of allegiance. For example, wolves endure their forest whatever pack they run with, while a faction-level endurance stays for learned or allegiance cases. Any content moved this way is its own change, with its own measured baseline ask if a gate moves.
- **New acceptance criterion** (adds to the ticket's AC2):
  - The scenario check holds, for each hazard kind that any species declares, one body of such a species whose faction does not declare that kind. Placed in a region of that kind with a nonzero level, the body takes 0 drain for T ticks, and its natural healing does not pause.
  - A paired body of a species that does not declare the kind, in the same region, dies at T within the tolerance in §3b. This is the negative control.
  - A load test shows an unknown or duplicate kind, on a species or a faction or a region, refuses the load.
