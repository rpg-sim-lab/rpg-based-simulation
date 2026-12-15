# M1 item 8, ACCEPTED rule text: the hero is work, the guild is a membership (decision 63)
rpg-designer, 2026-12-02. Docs draft only. Owner answers #1045 7332882672 (fetched; recommended option on all): Q1 A own decision; Q2 A start as adventurers, the world's past, no one born later; Q3 A nothing gated; Q4 A town council, the existing `town_council` faction declared per town, purse amounts kept, the guild owns only its building; Q5 A nobody by label; Q6 A wits medium+; Q7 folded into item 7 D (dragonkin guards a place). No code, branch or run is approved by it; each code stage is its own owner ask.
Base: draft 2 (45f599a7) with the answers put in and its section 6 checked. All code facts INSPECTED at origin/main 8402940ff by grep and reading; nothing run.

## 0. Corrections to draft 2's code facts (found while checking section 6)
- C1. Draft 2 point 1.4 said ENABLE_GUILD_QUEST_GENERATION "is ON". `GuildNeedScorer`'s own docstring (src/ai/goals/scorers.py:322-326) says the registry default ON does not reach its read (`state.feature_flags`, fallback "OFF"), so a run is OFF unless its profile sets the flag; only `config/simulation_quality/profiles/lifecycle_full_coverage_world.yaml` and one corpus_registry row set it. So in the gate worlds no one visits a guild today. NOT verified by a run; read only. Bible 07 section 7 (line 302) says "default ON": a doc-truth row (section 5d).
- C2. No world has a guild building. Guild visits target the nearest `town_hall` (scorers.py:328, "no world in the real content corpus ever declares one"); `BuildingType.GUILD` exists (src/town/buildings.py:11) and no world file or builder makes one (grep: 0 resolved worlds with a GUILD building). `GuildAction.visit` uses building id 1000 as a dummy (guild.py:119).

## 1. Catalog text, accepted
### 1a. ID-02, the decision-63 amendment, gains (identity.md)
> **Adventuring is work like any other.** A person takes it up by its own decision, when it knows of adventuring work and judges itself able to do it, and holds it as its occupation until it decides on other work. Nothing but its own decision makes it an adventurer or stops it: not birth, not a level, not the place it appears in. A world may start with adventurers in it: that is the world's declared past, as a starting farmer is, and no one born later starts with it.
> The word names no power. What an adventurer is worth to itself or another is its strength, skill, gear and deeds. No one's death counts for more because of the work it did or a group it belonged to; renown comes from deeds and reputation, for everyone alike.
- Disposition: ACCEPT (owner 2026-12-02, #1045 7332882672, Q1 A, Q2 A, Q5 A). Evidence: MISSING (no occupation writer; four death readers by label; section 5a).

### 1b. New ORG-05 (organizations.md)
> **ORG-05: A guild is an organization people join and leave.** Membership is a fact about one person and one organization: when it began, and if it ended, when and how. A person joins by its own decision at a place of the organization, under the organization's declared terms, and leaves by its own decision or its death; leaving needs no permission. Membership gives only what the organization declares it gives; today a guild declares nothing, and its counter serves anyone. It is never a faction, a kind, a home or an occupation: a member may live anywhere, work at anything, and hold its own quarrels (ORG-02). A guild owns its own building and nothing else: it governs no town and keeps no town's purse.
- Disposition: ACCEPT (owner 2026-12-02, Q3 A, Q4 A). Evidence: MISSING (no membership record; no guild building in any world, C2).
- Two memberships in different organizations: permitted (ORG-02). Two in the same one: one record at a time; a return is a new record.

### 1c. Who governs a town (amends the region-owner text: Bible 05 / regional_sovereignty.md, EXCH-02's treasury line)
> **A town is held by its own council.** A town region's owner is the faction its content declares for that town (the existing `town_council` faction where nothing else is declared), at build and when it is taken back. Its treasury pays and receives what it does today; only the owner's name changes. No amount is minted, lost or moved by the change.
- Disposition: ACCEPT (Q4 A). Evidence: CONFLICTING: compiler.py:553, resolver.py:975 and world_dynamics.py:156 write HERO_GUILD; the content's `runtime_regions.yaml` already says town_council and is ignored at build.

### 1d. Level-up points (amends Bible 01's progression line; R3 row "hero-only AP")
> **Who chooses its growth.** Every subject that rises a level grows. A subject whose wits band is medium or more receives points and spends them by its own choice; any other grows by its body's aptitude, as now. Wits is a declared property of the kind; no class of person decides it.
- Disposition: ACCEPT (Q6 A). Note: this REPLACES the R3 ruling's first half "every subject that levels gains AP" (kernel spec, item 6 R3 point 2); its second half (skills from the occupation's taught crafts, LEARN-03) stands. Kernel spec edit in section 3.

### 1e. CONFLICT-03 / decision 47 unchanged: enmity between people-kinds is by the faction a person lives under, never a guild.

## 2. Kernel spec, accepted (replaces draft 2 section 3; stages and order unchanged)
1. **Occupation as a live field.** `IdentityUpdate.occupation_set: Optional[str]` (typed, appended last); CHANGE_OCCUPATION and coming of age write it; destinations come from content (roles.yaml ids), never EntityRole. `role_set` stays until its readers are gone (R3), written from the occupation's declared legacy role, one direction only.
2. **Taking up and leaving adventuring** (Q1 A). The occupation-change decision gains an adventuring occupation as a candidate when the subject KNOWS of adventuring work (a posted quest, a lead to a den, a bounty: KNOW-05 knowledge) and Item 2's one power judgement isn't "cannot overcome" for all of it, and its wits band is enough to take a bargain (content). Leaving: the same decision, when another occupation wins, or after a declared time (data) knowing of no such work. No timer, level or roll at birth.
   - **Which occupation is "adventuring":** a roles.yaml entry whose `role_family` is `adventurer` (today `hero` and `hunter`), read as a declared property, never the id "hero" (decision 46). Resolved here (draft 2 section 6 left it open).
3. **Starting adventurers** (Q2 A): the hero_adventurers module's bodies (in 10 world files, 14 module mentions: crowded_frontier, frontier_marches, hero_guild_routing, lifecycle_full_coverage_world, simq_routing_test, urban_political, and four unit_information/unit_selfmodel worlds, twice each) keep occupation `hero` from the build as declared past. A newborn has no occupation (unchanged, divergence step 5). Campaign runner actors (`domains/campaigns/runner.py:50`, occupation "hero") and survivors carried forward keep theirs: the same declared-past rule; no change (draft 2 section 6 item closed).
4. **Adventure routing** (adventure_scorer): the cognition profile stays the gate; the EntityRole.HERO fallback (:64) goes; x1.10, the capability match and the COMMISSION_QUEST urgency +3.0 re-ground to the adventuring occupation (point 2) and the quest's required skills. The capability match's `traits split by ':'` is a name read: listed in section 5a.
5. **The guild record** (Q3 A). `GuildState` in `AuthoritativeState.guilds` (ClanState-shaped): guild_id, name, building ids, founded_tick, dissolved_tick, members `GuildMembership(entity_id, joined_tick, left_tick, ended_by ∈ {LEFT, DEATH, DISSOLVED})`. The guild owns the list; the body holds nothing. Join = a completed visit at a guild building whose objective is JOIN; leave = own decision; DEATH in the tick of the death record. Gives nothing (Q3); the counter serves anyone. Presenter views shaped.
   - **OPEN (C2): where does one join?** No world has a guild building. Within Q4's answer ("the guild owns only its building") the building must exist: I recommend the hero_adventurers module declares one guild hall (BuildingType.GUILD) in its settlement, as content, in stage 8b; a world without the module has no guild. The other way (join at the town hall, as visits go today) makes the council's building the guild's place, against Q4: not recommended. rpg-planner's call whether this needs the owner; I read it as content inside Q4.
   - **OPEN (C1):** the visit path is OFF in the gate worlds; 8b/8c must not depend on ENABLE_GUILD_QUEST_GENERATION, or the own job sets it ON on both arms and says so.
6. **The towns' owner** (Q4 A): region ownership at build (compiler.py:553, resolver.py:975), at liberation (world_dynamics.py:156) and the treasury key read the town's declared faction (default `town_council`), never Faction.HERO_GUILD. Purse amounts kept; G4 below. treasury.py's bucket debt stays M2's.
7. **The hero-guild faction's bodies** (hero_adventurers' trio per world): their faction becomes the town's council; occupation `hero` kept (point 3). Relationship rows, checked (section 5f): no change to any hostility.
8. **Zero defaults.** IdentityComponent.role = 0 (HERO) and faction = 0 (HERO_GUILD) (state.py:593-594) lose their meaning-bearing default: builders state a faction; the default is none/neutral (checked at build).
9. **The death and label readers** (Q5 A): chronicle hero_bonus +0.3 (significance.py:70), culture (deriver.py:89), fame posthumous (fame/deriver.py:87), belief_institution (deriver.py:146) read `entity_role == "HERO"`: removed; fame and belief read deeds and public reputation for everyone. perception/filter.py:84 `signal.kind == "HERO"/"MONSTER"`: dead (kind is species), removed. calamity.py:103 `occupation == "hero"`: category 2 per R3 (a subject of standing; removed until standing exists).
10. **Level-up points** (Q6 A): evolution.py:94 `role == HERO` becomes "wits band medium or more". Which kinds that is: from species content at the code step, listed in the PR.
11. **Stages** unchanged from draft 2 (8a0 zero defaults, 8a occupation writer, 8b guild record + the guild hall content, 8c taking up/leaving + readers, 8d towns' owner and treasury with G4 and the 24,000-tick hunger W window, 8e deletions), all after Item 2 and item 7's code step.

## 3. Kernel spec edit (docs/plans/systemic_world/m1_kernel_spec_items_2_6.md, item 6 R3 point 2), exact
BEFORE: "   - **Hero-only AP and skills on level-up** (evolution.py:109): category 2, re-grounded. Every subject that levels gains AP. Skills are learned from its occupation's taught crafts (LEARN-03)."
AFTER: "   - **Hero-only AP and skills on level-up** (evolution.py:94 on main 8402940ff): category 2, re-grounded. A subject whose wits band is medium or more gains AP and spends it by choice; any other grows by its body's aptitude (owner 2026-12-02, #1045 7332882672, item 8 Q6 A). Skills are learned from its occupation's taught crafts (LEARN-03)."

## 4. Own-job counts: unchanged from draft 2 section 4 (G1-G6 HARD, REPORTED list), plus:
- G7 (8b) every gate world with the hero_adventurers module has exactly one guild with a building; others none.
- G8 (8c, Q6) a body below the wits band holding unspent points after a level-up: 0.

## 5. Draft 2's section 6, each item
a. **Inventory, HERO and HERO_GUILD part: DONE** (grep, origin/main 8402940ff; 26 EntityRole.HERO and 26 Faction.HERO_GUILD lines in src). Category 1 privilege / 2 re-ground / 3 naming / D dead / B build-time / T test-and-perf fixture:
| site | read | cat |
|---|---|---|
| adventure_scorer.py:64-65 | role HERO fallback + role def "hero" | 2 (point 4) |
| domains/adventure/scoring.py:229, :456 (+doc :112) | capability match, x1.10 | 2 (point 4) |
| engine/evolution.py:94 | hero gets points | 2 (point 10) |
| engine/legality.py:520, occupancy_snapshot.py:33 | movement priority | 1 (R3, removed) |
| world/regional_sovereignty.py:48, :82 | hero-only tax, conquered debuff | 1 (R3, removed) |
| world/environment.py:83 | stronghold aura | D |
| systems/world_systems/routine.py:140 | HERO+QUEST boost | D (R3: only WORKER matches) |
| core/builder.py:709 | birth combat lean, both parents HERO | 1 (R3) |
| engine/biological_needs.py:42 | _PERSON_ROLES | 2 (R3: is_person) |
| engine/combat_rewards.py:42-47 | reward class by role | 2 (owner Q8 of 11-17: keyed to the defeated body's band and level) |
| core/state.py:593-594 | zero defaults | point 8 (8a0) |
| world_dynamics.py:156, compiler.py:553, resolver.py:975 | town owner | point 6 (8d) |
| content_semantics/faction.py:112-134, role.py:24-65, compiler.py:56-82 | string-to-bucket mapping ("HERO" in name) | B; a name read, retires with the buckets (R2/R3) |
| entities/identity_resolver.py:15, :24 | enum-to-name table | 3 |
| region_threat_classifier.py:162 | HERO_GUILD or TOWN_COUNCIL as "settled" | 2: "settled" = a town region's owner (point 6) |
| generator.py:151 | spawn_hero: role HERO, faction HERO_GUILD, occupation "hero" | 2: faction = the town's council; occupation kept (point 3) |
| chronicle/culture/fame/belief (4 files), perception/filter.py:84, calamity.py:103 | death payload role / kind / occupation | point 9 |
| observability event_shapers.py:339, extraction/combat.py:83 `occupation_of(...) == "hero"` | reporting labels | 3, but a measure must not split by it (no person class): listed for the code step |
| party_composition.py:63 `kind in ("hero","ranger","hunter","scout")` | a kind compared with occupation names (kind is species): dead | D, removed |
| content/schema.py:303, reference_graph.py:130 | legacy role validators | B |
| certification/scenarios.py (8), perf/scenarios.py (10), perf/governance_scenarios.py:34 | fixtures | T: state role/faction explicitly; no behaviour |
**OPEN (R3 step 1, not item 8):** the CITIZEN, WORKER, GUARD, SHOPKEEPER rows of the probe. Not done here.

b. **role_family `adventurer` as the key: DONE**, point 2 (hero, hunter).
c. **Worlds with guild buildings: DONE: none** (C2); the open choice is in point 5.
d. **ch04 and ch07 lines, one by one** (grep "hero|guild|adventurer": ch04 43 lines, ch07 18). Every line not listed HOLDS (ticket names, route-family prose, fame, rebirth, hearsay, reputation `heroism_*` fields: a deed score, not a label).
   - ch04 §6.7 heading (line 689). BEFORE "### 6.7 QUEST_OPPORTUNITY — HERO Capability Matching" AFTER "### 6.7 QUEST_OPPORTUNITY — Capability Matching for adventurers (until item 8 stage 8c: by EntityRole.HERO)".
   - ch04 §6.7 table (697-702): HOLDS until 8c, with one line added under it: "Item 8 (owner 2026-12-02, #1045 7332882672): the HERO rows re-ground to an occupation whose role_family is `adventurer`, at stage 8c; the x0.5 for everyone else is a privilege of the label and goes with it (category 1)." Note: the x0.5 is a category-1 row I hadn't listed in draft 2: added to the inventory under scoring.py:229.
   - ch04 line 847 row "Entity is `EntityRole.HERO` | QUEST_OPPORTUNITY | x1.10": AFTER "Entity's occupation is an adventuring one (`EntityRole.HERO` until item 8 stage 8c) | QUEST_OPPORTUNITY | x1.10".
   - ch04 line 900 row "`HERO` | QUEST_OPPORTUNITY | COMMISSION_QUEST | +3.0": same re-ground note as 847.
   - ch04 line 1948 "preserves a *hero's* progression": AFTER "preserves a survivor's progression" (the carry-forward is for every survivor actor; naming).
   - ch07 §7 line 300: append "ORG-05 (accepted 2026-12-02) is the membership rule; it is not implemented (item 8 stage 8b)."
   - ch07 §7 line 302 "gated by `ENABLE_GUILD_QUEST_GENERATION`, default ON": doc-truth CHECK before edit (C1): if the read is `state.feature_flags` with fallback OFF, AFTER "gated by `ENABLE_GUILD_QUEST_GENERATION` (registry default ON, but the phase reads the run's own flags, OFF unless its profile sets it)". Also "within distance 1.0 of the guild building": no world has one; visits arrive at the town hall (C2). The checker is whoever cuts the docs PR; SKIPPABLE for item 8, a separate doc-truth line.
e. **Parity rows: LISTED, statuses move at the code steps**: COMB-280, COMB-303, SOC-229, SOC-260, SOC-CHRON-001, STRAT-243, SUB-384, TOWN-206, WORLD-107, WORLD-FAME-001 (grep for EntityRole.HERO / HERO_GUILD / entity_role HERO / hero_bonus). Not read one by one: OPEN, each stage's PR lists its rows with before/after.
f. **faction_relationships and perspectives: DONE.** 8 rows name hero_guild. 4 have a town_council twin with the same hostility (goblin both ways high; merchants both ways none): drop, no change. hero_to_town / town_to_hero become a self-pair: drop. forest_wardens <-> hero_guild (allied, none) has NO town_council twin: at 8d it is re-keyed to town_council (two new rows, same axes) so the wardens' alliance is kept, listed with its effect. perspectives.yaml: `hero_guild_perspective` goes with the faction; the 5 group lists naming hero_guild also name town_council: drop, no change.
g. **Campaign survivors' carried occupation: DONE**, point 3 (holds).
h. **Still OPEN, not item 8's to decide:** regional influence by role (Bible 05:77-83, hero death -5, monster death +5): re-grounds on the dead's and the killer's declared faction with R2's region-owner row; which kinds count as "monster" there is R2's, not this text's.
