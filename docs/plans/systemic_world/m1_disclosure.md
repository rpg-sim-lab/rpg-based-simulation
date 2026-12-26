---
status: active
layer: architecture
authority: P2
audience: agent
tags: [architecture, documentation, roadmap]
last_verified: "2026-12-25"
---

# Milestone 1 disclosure list

**What this is.** Everything that the Milestone 1 (systemic_foundation) record states but does not claim: a done item that is not met, work moved out of
the milestone, a property that is built and not measured, and a red gate cell. The format follows the v1 disclosure list.

**Record commit:** e5ba1823ee29baf9bee12a31e16d0d753d82d4c0 (main), rows re-read 2026-12-25. **Sign-off:** rpg-planner, 8066391850 (#1389).
**Milestone 1 closed 2026-12-25 by the owner** (#1093 8066747749).
Every check on this page is **read** (files, tickets and CI records at the record commit), except G8, which is a CI **run** on that commit. Gate cells are
from the gate report of run 51586756071 on head 48bcada27, the latest RPG gate report run when read; they were not re-run on the record commit.

**Close rule** (owner, #1093 8024823309): Milestone 1 closes when its remaining code is merged or moved out. An item without a measurement is a known gap.

**Three goals disclosed, not met** (owner, #1093 8061810744, 2026-12-25). Milestone 1 may close with them listed as not met and finished later:
rows D4 (true-map place lookups), D2 (the name rows) and D6 (the red gate report). They no longer hold the close. No gate rule, known entry or test
changes with this, and each keeps its ticket. The content-alone probe is green on the record commit (row G8).

**The original done conditions** (roadmap 12.5), and where each stands:

| Condition | Stands |
|---|---|
| 1. No decision reads a role, kind or faction name; a new kind works from content alone | Name reads: listed as not met (D1, D2; owner #1093 7836541049, 8061810744). Content alone: met (G8). |
| 2. The rpg gate is green, no unowned or expired fail | Waived for the close, listed as not met (D6; owner #1093 8061810744). |
| 3. The decision-76 watch shows no stop, or every stop is ruled | Not measured: a known gap (G6a; owner #1093 8024823309). |
| 4. Every milestone ticket and repair is closed or moved out | Not all closed: 16 repairs and audits are open and move after the milestone (O5), under #1093 8024823309. |
| 5. A disclosure list exists | This page. |
| 6. The 5k behaviour test and the SimQ anchors are re-recorded, or staleness is accepted with a date | Not measured: known gaps (G6b, G6c; owner #1093 8024823309). |

Defects found after the record commit are ordinary tickets.

## D. Done criteria not met

| # | Disclosure | Owning ticket | After M1 |
|---|---|---|---|
| D1 | Why each monster kind fights (item 7, decision 62) is deferred to the lead-in of milestone P5 (owner #1093 7836541049). Done item 1 is disclosed, not met, for non-wild monster pairs. VERBATIM: "Milestone 1 closes with monster-pair faction hostility disclosed, not met (§12.3, owner #1093 7836541049). The sites that read the faction verdict for a pair are pinned in tests/architecture/faction_verdict_sites.yaml and can only shrink; TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS names the probe (merged #1174, 156536773). Three routes reach the verdict: R1 (faction_hostile and its wrappers relation, perceived_hostile, is_feeding_kill) runs behind the perception gate and the decision 47 wild exemption; R2 (are_entities_hostile) reads it with neither; the direct reads (legality's attack permission, which attack_allowed then checks against the wild exemption only, and the kill reward class) read it without the perception gate. serves reads a building's controller against a body and is not a pair." | TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (its status still reads in progress) | P5 |
| D2 | Disclosed, not met (#1093 8061810744; part of them follows the scored-brain rewrite). Done item 1 is not met beyond monster pairs: 79 rows of the name-switch allow-list are not met, listed by what they decide in D2.1 to D2.14; 6 more are on the list but decide nothing by a role, kind or faction name (a terrain map existence check and night sight limits, a night score factor, weather multipliers held in code). The owner deferred only the harmless names and the monster pairs. | item 6 (the 79); TCK-20261217-NIGHT-SEARCH-UTILITY-FACTOR-BECOMES-A-SHARED-DAY-NIGHT-SCORE-FACTOR; TCK-20261217-WEATHER-MULTIPLIERS-MOVE-TO-ONE-DATA-TABLE | retired in stages |
| D2.1 | Disclosed, not met. 16 name rows decide who joins a party in which role, read from the kind name. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.2 | Disclosed, not met. 11 name rows decide which faction a spawned monster kind gets (the spawn table). | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.3 | Disclosed, not met. 9 name rows decide the legacy role, matched from parts of a role id. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.4 | Disclosed, not met. 12 name rows decide faction side, hostility and alignment, from parts of a faction id or the legacy faction. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.5 | Disclosed, not met. 3 name rows decide how threatening a region is, from the faction. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.6 | Disclosed, not met. 9 name rows decide tactics, partner fit and candidate buckets, from the tactical role name. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.7 | Disclosed, not met. 5 name rows decide who has a person's needs, from the role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.8 | Disclosed, not met. 3 name rows decide what a body with no identity, or a territory, does with the MONSTER role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.9 | Disclosed, not met. 2 name rows decide which vacancies count as production, from the role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.10 | Disclosed, not met. 1 name row decides whether a newborn may take work, from the citizen role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.11 | Disclosed, not met. 2 name rows decide territory maturity rate, from the occupation label. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.12 | Disclosed, not met. 4 name rows decide world boss and dragon lair, from the kind name. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.13 | Disclosed, not met. 1 name row decides evolution, from the hero role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D2.14 | Disclosed, not met. 1 name row decides who guards, from the guard role. | item 6 (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) | retired in stages |
| D3 | Item 6 stage R3 rows that still read a role or occupation name: R3-16, R3-25, U-05, U-06, U-07, U-08, U-11. EntityRole.HERO still exists. The economy vacancy count reads the shopkeeper and worker role numbers; coming of age keeps one read of the citizen role. | same | after M1 |
| D4 | Disclosed, not met (#1093 8061810744; the second half of item 4; planned directly after the scored-brain rewrite). 6 decision-path place-lookup allow-list entries (retreat, blocker, guild need, guild join, adventure, and the town centre as a target) read the true map; the item 4 own-job count asks for 0. It was 15 at 62c5c1511; #1365 removed the six return-to-town entries and TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES the three inn entries. | TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS; TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES; TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (first half built, the rest is D4) | those tickets |
| D5 | Item 2 (coarse bands and the appraisal) is merged. At its merge its B4 bar was not met (the wolf case still expected a failure), with 13 new people-against-people kill pairs and tick wall time up 5.5%, 56.6% and 6.4% in the three worlds. #1289 later removed the expected-failure mark and re-staged the wolf case (read, not run). The kill pairs and times are the merge-time measurements. | TCK-20261221-THE-POWER-SEAM-CALLERS-RAISE-TICK-WALL-TIME-UP-TO-57-PERCENT (the coarse-bands ticket is done and closes with the to-do review) | that ticket |
| D6 | Disclosed, not met (#1093 8061810744). The gate report is red (#1097), mostly starving or hungry bodies with no cause read, and its reference is out of date. The two newest red cells and the re-baseline are rows G3 to G5. | the tickets of rows G2 to G5 | those tickets |

## O. Moved out of Milestone 1

| # | Disclosure | Owning ticket | After M1 |
|---|---|---|---|
| O1 | Who a place refuses (item 10) waits for per-subject records (owner #715 6356123802; moved out, #1093 7799439206). Selling and work shifts still check the faction. | TCK-20261109-M1-WHO-A-PLACE-REFUSES | after per-subject records |
| O2 | Default need and drive profiles for compiled bodies are not given (moved to P1, #1093 7799439206 and 7836541049). | TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE | P1 |
| O3 | Item 8 stage 8e is after M1 (#1093 8024823309): the hero guild faction still exists. | TCK-20261224-ITEM-8-STAGE-8E-THE-HERO-GUILD-FACTION-IS-DELETED-ONCE-NOTHING-READS-IT | that ticket |
| O4 | Item 6 R3 category-3 rows (harmless naming) and the item 5 ideas (personal peak shift, faster bed recovery, a separate collapse end, looser elf hours) are deferred (roadmap 12.5). | item 6 ticket; item 5 ticket (done) | not scheduled |
| O5 | Repairs and audits that the milestone epic lists, open and not done. They move after the milestone; none was promised by its done criteria. | TCK-20260914-REGION-DANGER-SEEN-TWO-DEAD-PRECONDITIONS; TCK-20260915-COMBAT-RISK-EVALUATION-ACCEPTABLE-AT-3X-MISMATCH (it was measured with item 2 and is still open); TCK-20260920-VALUE-DIFFERENTIAL-VERIFICATION-INSTRUMENT-GAP; TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED; TCK-20261020-PARKED-HUNGER-SAFE-ROUTE-STEP-AFTER-V1; TCK-20261021-A-READMITTED-NEED-RESUMES-ITS-LIVE-PROJECT; TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER; TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS; TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS; TCK-20261101-A-CONGESTION-BLOCKER-RESOLUTION-SENDS-A-SUBJECT-TO-THE-TOWN-CENTRE; TCK-20261101-A-LODGER-DECISION-PATH-AUDIT; TCK-20261101-FUSED-STRATEGIC-PASS-RESTRUCTURE; TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT; TCK-20261117-EVALUATE-ALL-STRATEGIC-INTENTS-IS-DEAD-CODE-THAT-SKIPS-THE-SUSPENSION-EXPIRY; TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH; TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE | after M1 |

## L. Limits of what was built

| # | Disclosure | Owning ticket | After M1 |
|---|---|---|---|
| L1 | Learned species danger: no witness or report teaches a rating, place and hazard danger has no writer, and a body that wins easily grows bolder toward that species, people included. The power judgement counts no skill. | TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL (skill part) | later |
| L2 | Places from memory (divergence 2.275): the guild reads true-map vein regions; an approximate place carries no more than a vague one; the 200, 800 and 600 tick values are unmeasured; the region search made no walk in the gate worlds; material is the only search kind. | TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS | that ticket |
| L3 | No body keeps to or drifts back to a home range (divergence 2.276): no spawner sets a leash radius (a save made before the change keeps its leash), nothing reads the declared range as a bound, and the leash code stays in place for bodies that have a radius. | item 6 ticket | return-to-range after M1 |
| L4 | Night sleep is below the 60% bar (frontier 54.5%, urban 51.1%, days 5 to 7); the species timeline comparison is only partly met; villages with no humans went from 1 to 3 of 12. | TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (done) | later |
| L5 | A town cannot be declared for the orc clan or the swamp tribe (stage 8d). | TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP | later |
| L6 | Undead risings are not measured. | TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE | that ticket |

## G. Gate and measurement

| # | Disclosure | Owning ticket | After M1 |
|---|---|---|---|
| G1 | Cell 3 (urban seed 42, 1000 ticks) is a disclosed known exception held for town defence (#1093 7799439206). It was recorded red on ECONOMY (0.3374 against anchor 0.4299, tolerance 0.086); step A did not meet the re-anchor criterion. The anchor has since been re-recorded to 0.3849 (#1230); the recorded score and tolerance are against the old anchor. Not read: the ECONOMY score on the record commit, whether it is within tolerance of the new anchor, and whether the re-record ends the held status. | TCK-20261224-TOWN-DEFENCE-STEP-B (open) | step B |
| G2 | V9 (a body at the starving line past the watch limit without a meal) was red in 11 cells in that run: crowded frontier seeds 42 to 46, frontier living world seeds 42 to 46, urban political seed 46. | TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL | that ticket |
| G3 | In that run V9 urban political seed 43 is red: owned by ticket, unowned in the gate report (no known entry), cause not read. This cell has come and gone between runs, so a later green is not a fix. | TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL | that ticket |
| G4 | In that run V3 frontier living world seed 43 is red (spider 35, tick 4669, hunting and eating raw never tried): owned by ticket, unowned in the gate report (no known entry), cause not read. | TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS | that ticket |
| G5 | The gate's reference (v2) is past its stale date and, in run 51586756071, its harness hash differs: 280 rows stale, no comparison possible. The owning ticket's condition (no value changed) cannot hold any more; the changed values are to be listed and taken to the owner. | TCK-20261121-RPG-GATE-REBASELINE-AFTER-THE-NONE-KIND-GROUP-HASH-MOVE | at the first milestone review after the close: keep or retire the gate report first, then the changed values if it is kept |
| G6a | The decision-76 cumulative watch against v1 was not read on the record commit. | TCK-20261225-THE-LONG-RUN-WATCH-AND-THE-5K-TEST-ARE-READ-ONCE-AFTER-THE-SCORED-BRAIN-LANDS | known gap |
| G6b | The 5k behaviour test's result and pins were not read or re-recorded on the record commit. | TCK-20261225-THE-LONG-RUN-WATCH-AND-THE-5K-TEST-ARE-READ-ONCE-AFTER-THE-SCORED-BRAIN-LANDS | known gap |
| G6c | The SimQ anchors were not compared with any run on the record commit or re-recorded; the re-pins after item 8 are not dispatched. | TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN (blocked) | known gap |
| G7 | P2 HARD on urban political seed 42 had one hit when recorded (2026-11-23; not re-read): human 3, 619 ticks over the line. It is exposed, not caused, by #995: unpaid shifts lost at a contested maintenance slot, then a collapse sleep. | TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID; TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE (done) | those tickets |
| G8 | The content-alone probe (done item 1: a kind declared only in content perceives, eats and fights) passed in CI on the record commit (run 51783980390, job Integration 160090110736: 7 cases collected from tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py, 7 passed, 0 skipped). "Fights" is shown for a kind with a medium safety need. A kind that judges itself too weak does not attack: that is the judgement working, not the kind failing. | TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS | that ticket |
| G9 | A kind with a high safety need (human, goblin, orc, elf, dwarf, troll, lizardfolk, small plant eater) does not strike an adjacent hostile it could beat: the safety retreat does not read whether it can win. Scored brain PR 2 (#1394) closes this. | TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA | #1394 |

The tuning-literal allow-list (design principle P7) has 440 rows still unruled on the record commit (443 on the list, 3 ruled; 446 is the frozen baseline). Each of the 440 is ruled by 2027-01-31 (TCK-20261225-THE-440-UNRULED-TUNING-ROWS-ARE-EACH-RULED-BY-2027-01-31).
