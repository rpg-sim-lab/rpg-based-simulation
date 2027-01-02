---
status: active
layer: observability
authority: P1
audience: developer
---

# Cause record

One file per run that says **why each body died, ate, was refused or went hungry**, so a behaviour kit reads a cause instead of writing a probe to recover it. Decisions are cited by the ids of the plan that approved them (D1 to D8, conditions C1 to C4); the code carries the same ids.

The record is an **observation output, not simulation state**. It reads the state before a tick, the state after it and the tick's update, writes nothing to any of them, and has no effect on a state hash. Hash neutrality is held by a test that runs the real kernel twice (off and on, in mode OFF and in LIGHT) and compares the hash of every tick, and by the H1 run on the gate worlds.

## Switch and file (D1, D2)

- Off by default, in every observability mode. It works the same in every mode, OFF included.
- On when `OBS_CAUSE_RECORD_DIR` (or the `SIM_` or `RPG_` prefixed name) names a directory. One setting says both "on" and "where". A missing settings file or an unusable directory raises when the kernel is built, before tick 0: an explicit request does not fail silently.
- The file is `cause_record_<run_id>.jsonl` in that directory. A taken name gets the next free suffix (`_2`, `_3`); nothing is overwritten.
- One instance per `EventRecorder`, so one per kernel; a second kernel in the process writes a second file. The campaign orchestrator's own recorder never opens one.
- Settings live beside the starvation watch's, in `cause_record.yaml` under `config/simulation_quality` (D8): the hunger sample interval (`hunger_sample_every`) and the reach radius for food (`food_reach_tiles`, the scavenge radius). No threshold is a number in code: the line values come from the need-lines module, and the pressing line from the escalation onset.

## A partial record never reads as zero (D6, D7)

Rows go through a bounded queue to a drain worker, off the tick path. The first row is a header, the last a footer: counts per row type, `rows_enqueued`, `rows_written`, `write_failures`, `dropped`, `errors` and the data counters `unknown_deaths`, `unknown_killers`, `unsourced_meals`, `unresolved_eat_targets`, `unexplained_refusals`, `removed_alive`.

- An exception while observing a tick is logged once, counted in `errors`, and never reaches the tick.
- **Closing never raises into the run's shutdown**: a failure to write the footer is logged and swallowed. This stays loud because the reader **refuses a file with no footer**, so a run whose close failed cannot be read as a clean zero. A unit test pins it: a close whose write fails leaves a footer-less file and the reader refuses it.
- The reader also refuses a file with `dropped`, `errors` or `write_failures` above 0, with enqueued and written counts that differ, with an unreadable line, or with another schema version, unless `--allow-incomplete` is given.

## Rows

JSON lines with sorted keys, in tick order, then row type, then entity id. Only the header carries the run id, so two runs of one seed hold equal rows.

| type | when | what it holds |
|---|---|---|
| `header` | first | schema version, run id, seed, settings, the need lines |
| `body` | a body first appears | species, culture, kind group, hunger, level |
| `death` | a death record first appears, or a body is removed | cause, hazard kind, killer (species and culture) for a COMBAT or DEFEAT death, last attacker otherwise, hunger |
| `meal` | a meal as the run ledger counts it | hunger before and after, and `ate`: what left a stack, a corpse, a node or a building |
| `refusal` | a refused eat or loot | verb, target, reason, `basis` (below) |
| `line` | a need crosses a line, up or down | line id, direction, value |
| `food_known` | an upward crossing of the starving line | the ways its pull judges open, what it carries, the places it remembers and the nearest in reach, and the remembered carcasses it refuses |
| `food_true` | the same crossing | the same question asked of the world: TRUE ways and places in reach |
| `loot` | an accepted corpse transfer | corpse, dead body, species, the food taken |
| `hunger` | every N ticks | hunger of every living body |
| `attack` | the attack rows the gate counts | attacker and victim (id, species, person, level), hit or kill, damage; `normal_attacks` (the ids of the normal attacks of the ordinary blows that landed) and `skills` (the ids of the skills that landed), each absent when none. Both are read from the blows as they landed, not from the weapon the attacker holds afterwards. An area blow names neither |
| `xp` | a body is given or gains XP on a tick | `raw`, `rested`, `applied`, `unexplained`, `dropped_at_cap`, `credits` (below) |
| `level` | a body's level changes | species, culture, new level, XP held in it, attack and strength after the tick |
| `footer` | close | the counts above |

### Who and what

- **Culture is the faction id**, read through the resolver the food taboos use. A species with no faction has none.
- **Person is `is_person`** (the trait that keeps coin and trades), the definition the taboo code uses (D43). A pin test holds it to the "any people" taboo's definition on every species, so a later split fails a test instead of drifting.
- **A REMOVED row is not a death.** A body that leaves the state alive gets a `death` row with cause `REMOVED` and counts in `removed_alive`; the reader lists these apart from real deaths.
- **Killers**: for every victim kind, from the state before the tick, else from the identity cached when the body first appeared. A killer with no identity is counted in `unknown_killers`.

### XP and levels

- A **credit** is one accepted transfer's XP: `amount` before any multiplier, `source_kind` (the transfer's), `source` (`fight`, `kill`, or `other` for XP with no combat terms, such as a quest's) and, per opponent of a combat grant, its id, level, level factor and band factor. A refused transfer gives none.
- `raw` is the credits' sum. A rested body's sum is multiplied once, not credit by credit. `applied` is what the state took: the change in points plus what the levels passed consumed.
- `unexplained` is `applied` less the expected total: XP the credits do not account for is shown, never hidden. At the level cap the XP past it is `dropped_at_cap` and is not counted as gained.
- The credits travel on the tick's update (`EntityUpdate.xp_credits`), because the transfers are cleared once resolved. They are never applied to state and no rule reads them.
- The attack rows hold the level after the tick, so a level gained by that blow already shows.

### Refusals (C1, C2)

- `emitted`: the typed reason from the tick's rejection events: an EAT, or a target that names a corpse.
- `derived`: the observer's own verdict, in two cases. A failed EAT (SOURCE_DEPLETED) is split into `food_taboo`, `out_of_reach` or `nothing_edible`; the emitted code is kept in `emitted_reason`. A loot of a corpse the body's taboos refuse is read from the corpse at the targeted tile (C2: only bodies the router asks about, and the observer does not copy the router's target rule; a test holds the two equal).
- **One failed EAT is one row** (C1): the derived verdict replaces the emitted row, never both. The corpse comes from the held EAT task first, else from the active hunger objective.
- A `loot` refusal is a standing state, so it gives at most two rows per body and corpse: when first asked, and when first asked on arrival. It carries `distance`, `arrived` and `units`, the number of items left on the corpse after the take (every item, not only meat).
- `unexplained` (counted in the footer) when none of the three reasons fits. `taboo`, the taboo's name, is optional and may be absent; the reader works without it.

### What the body knew (perception honesty)

`food_known` lists only what the body remembers and can use. A source in the world the body has not perceived does not appear. This includes `refused_carcasses`: **it is memory only**, so a person's corpse in sight but not yet in memory is absent from it, and the refusal itself is on the `refusal` row. `food_true` is labelled TRUE and **no scorer reads it**; it exists to compare with what the body knew.

### Limits

- **`corpse_take`**: a loot row's food is the take rule applied to the state before the tick, not a measured transfer. An inventory-full rejection is excluded by the accepted flag, but a partial fit is not seen.
- A meal's `ate` lists food items only; other goods that left a pack in that tick do not count.
- "Left" means the item's total over every stack fell across the tick, and each item is listed once, so food held in two stacks is read like food in one (`TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE`; before, such a meal could have an empty `ate`, which the run ledger's diet check missed, and a body eaten whole from two stacks listed the item twice).
- The loot and eat paths on a corpse are both real: arrival at a hunger corpse and eating in place issue an EAT task that names the corpse, while an arrival can also be read as a loot. A kit asking "who was refused a corpse" reads both verbs.

## Design (D3 to D5)

- The kernel calls the recorder's observe step once per tick, before its OFF return; with the switch off that is one `None` check. No ceiling was raised.
- Engine reads (what a body remembers, whether a corpse is refused, the true ways to eat) live in one observer-only module beside the goals, take the state **before** the tick and the body as it was there, never the live state, and draw no randomness. A static test (C4) checks that no module under the AI packages imports it.
- Shared rules are moved, not copied: the "what left a stack" and attack predicates now live in one place that the run ledger and the record both call, so the record's attack rows are the gate's rows by construction.
- The file writer (bounded queue, drain worker, footer at close) and the death logic are shared with the review record: `src/observability/row_file.py` and `death_fact`/`removal_fact` in `tick_facts.py` (see `review_record.md`).
- An architecture test checks that the recorder is an observer: it writes no field of any state.

## Reading it

`cause_record_reader.py` in `tools/rpg_measure` (standard library only):

| command | answers |
|---|---|
| `trail FILE --entity E` | one body's rows in tick order, including the attacks it was a side of |
| `deaths FILE [--entities a,b]` | by cause, victim and killer kind and culture |
| `meals FILE [--entity E]` | by way and by what was eaten; unsourced meals |
| `refusals FILE` | by body, verb, reason and basis, with the first tick |
| `starvers FILE` | every upward crossing of the starving line, with the food then known |
| `need-harm FILE` | per species: entity-ticks and distinct bodies at each line |
| `compare BASE NEW` | deaths, meals and need-harm side by side |

A body still above a line at the end counts to the last tick; one that died counts to its death.

Related: the starvation watch (gate row V9) answers "stuck at maximum hunger"; this record answers "what did the body eat, refuse and know of".
