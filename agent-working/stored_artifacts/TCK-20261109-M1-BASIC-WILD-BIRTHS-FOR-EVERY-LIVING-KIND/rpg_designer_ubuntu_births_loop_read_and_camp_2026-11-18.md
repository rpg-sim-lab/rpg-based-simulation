---
status: active
layer: world
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
phase: open
date: 2026-11-18
tags: []
---

# Births: the loop_detected read for u24, and the ENABLE_CAMP_NEST_SPREAD leftovers (rpg-designer-ubuntu, 2026-11-18)
- **Data:** rpg-planner-ubuntu's relay from the kept head runs at 1f2cd368b, which is pre-reorder. The reorder leaves births identical: 1fa557abf has an equivalence test, and spatial hits are metrics only. I re-ran nothing.

## What a loop flag can and cannot show
- `loop_flags` are tag names. A tag is flagged when it holds more than 70% of a pillar's last-N score window (`pillar_accumulator._check_loop_detection`).
- That measures one tag dominating, not one entity stuck.
- On head it is True on almost every pillar in all three worlds, always with an `*_active` or pillar-typical tag, and the same flag is on main where main was given (hero COGNITION `subjective_divergence`).
- So a flag alone neither shows nor excludes a never-exit loop.
- My read therefore uses the per-entity emission spans of the event type that carries each move. A never-exit loop means one entity emitting the same state-driven event from some tick to the end of the run.

## Row 1: hero_guild_routing COGNITION 2.8169: NO never-exit loop
- The only moving type is `decision_divergence_detected`.
- On head its emitters are:
  - entity 3: 140 events, ticks 138-277, held and then exited;
  - entity 5: 60 events, ticks 296-355, held and then exited;
  - no other emitter, and nothing after tick 355.
- Both entities are alive at 1000, so they stopped meeting the condition; they didn't die in it.
- The never-exit loop is on main (entity 25, ticks 276-975, to the end), and head removes it.
- The `subjective_divergence` flag is on both arms. On head it reflects that divergence events dominate a short stream, not a stuck entity.
- **Stated for u24:** no never-exit loop on head stands behind 2.8169.
- A per-tick project-state run is not needed for this read: the scored events are the evidence.

## Row 2: urban_political SOCIAL: NOT YET READ
- The move is the denominator. Head's SOCIAL stream runs to tick 1000, while main's stops at 551.
- The question is whether head's continued stream is one stuck emitter. `cooperation_event` fires whenever an entity's `last_cooperation_decision` property is set, and the flag on head is `cooperation_active`.
- **Needed:** the per-entity `cooperation_event` spans (count, first tick, last tick) on head, and the same for main.
- **Never-exit test:** whether any entity emits from some tick to tick 1000 at one event per tick. If one does, that entity's events stand behind the move, and the row is not re-pinned.

## Row 3: urban_political_selfmodel_probe WORLD 0.19 -> 0.25 (200 ticks): NOT YET READ
- **Needed:** the per-type WORLD delta for the probe (as given for urban at 1000t).
- If the move is births' own events (`demographic_birth`, plus mortality and trauma), no loop is involved.
- If `hazard_drain_applied` (the flagged tag) is part of the move, give its per-entity spans in both arms.

## ENABLE_CAMP_NEST_SPREAD leftovers: (a), with corrected text
- **(a)'s proposed text is false.** The raid branch is already gone on main: intentional_divergences §2.125 (D70) removed the raid trigger and `RaidService.spawn_raid`.
- Since D70, `test_camp_raid_targeting` uses this world as a "matured camp raids nothing" test. The world also stays listed in `expected_world_flag_state.json`.
- So keep the world (not (b); retiring it breaks that test and fixture), and describe it truthfully.
- **The profile:** drop the `ENABLE_CAMP_NEST_SPREAD: "ON"` line. If `expected_world_flag_state.json` changes as a result, update it in the same PR. (Its current entry doesn't list the flag, so no change is expected.)
- **world.yaml description and the resolved copy:** "Camp-maturity calibration world: a camp seeded near maturity 80 adds no entity when it matures (raid removed by D70; nest-spread removed by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND). Used by test_camp_raid_targeting."
  - Regenerate the resolved copy with its tool, not by hand.
  - It routes to rpg-planner (u24) via lead-planner.
- **wolf_den_near_forest.yaml:51 comment:** "Nest-spread was removed by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND; wolves now come from births."
- **Other docs that still name the flag:**
  - **B5 trail:** ch05 §6 (05_world_evolution.md:432, :474) and parity entry world_dynamics.yaml:2060-2106. Add them to the B5 trail list next to ch05's Humanoid Reproduction section.
  - **Rule text:** docs/world_rules/life-body/ecology-population.md:88. It is catalog text, which I don't edit, so it goes to rpg-designer as a B5 item.
  - **Contract doc:** docs/world/raid_boss_camp_contract.md:53, the "Nest fork" section. rpg-planner-ubuntu should say whose doc it is; it needs the same one-line removal note.
  - **Plan:** rpg_m4_beyond_city_epic.md:62 is a dated plan, so it is left as history.

## Rows 2 and 3, from rpg-planner-ubuntu's data cuts (kept runs, true counts)
### Row 3: urban_political_selfmodel_probe WORLD 0.19 -> 0.25: NO never-exit loop
- The whole move is 2 `demographic_birth` events (+8) plus 1 extra `region_trauma_delta` (+4), over a denominator of 200.
- `hazard_drain_applied`, the flagged tag, is identical in all three arms: 8 events, entity 21 at ticks 47-59 plus entity 20 once.
- Births-off equals main.

### Row 2: urban_political SOCIAL: NO per-tick hold. One check is left before "no never-exit loop" is stated
- No entity emits on every tick. The denominator moves from 551 to 1000 because of two original bodies that still cooperate late on head:
  - entity 10: 262 events, ticks 427-1000, on 46% of the ticks in that span;
  - entity 28: 89 events, ticks 299-1000, sparse.
- The newborns stop by tick 221 and tick 585. The raw score is flat: 4246 events against 4249.
- Entity 10 does emit to the end of the run, but intermittently. That fits either ordinary repeated decisions or a fixed-period oscillation, which would also be a never-exit loop.
- **The check:** the gaps between successive events, plus the `decision` payload values, for entities 10 and 28 on head. This comes from the same logs; no new run.
  - **If the gaps are irregular, or the decisions vary:** no never-exit loop. State it for u24.
  - **If there is a fixed period with one repeated decision to tick 1000:** it is a never-exit cycle behind the denominator, and row 2 is not re-pinned.

### Row 2, final read: a hold to the end of the run stands behind the denominator, so row 2 is NOT re-pinned
- **The data:**
  - entity 10's last run is ticks 919-1000, SOLO on all 82 ticks;
  - entity 28's last run is ticks 916-1000, every tick (SOLO 83 times and REQUEST_HELP twice after tick 600);
  - both are original adults;
  - that late stretch alone sets SOCIAL's last_event_tick to 1000.
- This meets the test I set: one repeated decision on every tick, through to the run's end. Neither hold is seen to exit, so row 2 is not re-pinned. It stays red on head (it is red on main too) and is named in the PR body with this cause.
- **What it is:** `cooperation/phase.py:150-209` re-decides every tick for an entity with a help need, and writes `last_cooperation_decision`. Each write emits a `cooperation_event`.
- **The same per-tick shape is normal on main:** entity 18 has 460 events over ticks 4-495. So the SOLO streak is the phase's ordinary cadence over a persisting help need. What's new on head is only that it is still running at tick 1000.
- **Backlog, which answers Q2:**
  - Fold `cooperation_event` into scorer scope line 3, per-tick counting of a persisting state, as its second instance.
  - Add one check to that line: whether the help need behind a standing SOLO ever resolves. If it never does, split it into a cooperation behaviour ticket.
  - Don't file a separate behaviour finding now: "without acting" is unverified, because the payload has no action field.
- **Owner:** `src/domains/cooperation` is in the rpg domain. rpg-planner picks the lane.

### SUPERSEDED IN PART by rpg-designer (u24), relayed by lead-planner
- **What it replaces:** my "fold the cooperation loop into scorer scope line 3, no separate finding" above. The loop on births head is a **HARD liveness item for the births MERGE once confirmed**. It does not block the feature-branch push.
- **Why:** the merged code makes the world loop where main doesn't. Whose code loops doesn't decide it.
- **Still true:** row 2 stays un-re-pinned.
- **Before any block:**
  - (i) an S9 frozen-tree diagnostic of urban_political s42 to 2000 ticks, on main and head, with entities 10 and 28 spied;
  - (ii) a cause read, which I rule.
- **Outcomes:**
  - It exits within the run: a report-only BALANCE item, and row 2 is re-read on the longer run.
  - It persists to 2000 on head and is absent on main: HARD. If the cause is newborn-specific, the fix is in births scope and I rule it. If it's an old cooperation defect that births triggers, a separate fix ticket gates the merge.

### Cause read (ii), preliminary (code plus logs, no run): per-tick events come from group membership
- **Mechanism, per rpg-planner-ubuntu, checked against phase.py:
  - A live group member is evaluated every tick (phase.py:131).
  - With no help need, select_for_own_needs returns SOLO "No help needs detected" (services.py:180-189).
  - Every evaluation writes `last_cooperation_decision`, and each write is one `cooperation_event`.
- So "SOLO every tick" means "is in a group". It isn't a repeated decision about a standing need.
- **On head**, entity 10's per-tick runs match its groups exactly. Group 10018, which is {10, 28, then 8}, forms at tick 918 and is 82 ticks old at the end of the run. Earlier groups in both arms ended within about 100 ticks, by expulsion.
- **Answers to rpg-planner-ubuntu's three questions:**
  1. **Row 2 is held** until S9. The un-re-pin stands, per rpg-designer.
  2. **The S9 spy, added:** every tick of group 10018's life, record:
     - the cohesion evaluation: the leader's state, each member's abandoning test, and any dissolve reason;
     - the expulsion path that ended the earlier groups: which service and which criterion;
     - each member's actions: goal or project, and actions executed or deferred. This separates a party that stays together and acts from one that is stuck.
  3. **Old cohesion code, not newborn-specific.** Agreed, with one condition: the spy must show no newborn among the candidates or the cohesion and expulsion inputs. If that holds and 10018 never ends, it is an old defect that births trigger, and a separate ticket gates the merge, per rpg-designer's outcome rule.
- **Question to rpg-designer (u24), recommendation first:** suppose 10018 persists to tick 2000, but its members keep acting (they move, harvest, eat and change goals). Is that HARD?
  - I recommend not: a party that stays together while its members act is not a world that loops. The only defect would be the scorer counting membership as a SOLO decision every tick, which is scope line 3.
  - HARD would apply if members are stuck: deferring or idle with no goal change for the group's life.

### rpg-designer (u24) ruling on the active-group question: AGREES. A group whose members act is NOT HARD on its own
Fixed criteria for the S9 run (i). W = 200 consecutive ticks, per member of 10018, while in the group:
- **C1 STUCK:** no goal change, task change, successful step, or completed eat/harvest/craft/trade/attack for at least W ticks.
- **C2 REPEAT-FAIL:** at least W ticks of the same failing action (same action, same target, a failure code).
- **C3 NEEDS:** the member starves, or reaches the starvation threshold, while in the group, and does not on main.
- **HARD** only if C1-C3 are absent for the same eid on main. Otherwise it is **BALANCE**, reporting:
  - the dissolve tick, or "alive at 2000";
  - the cohesion and expulsion values at every check;
  - the lifetime of every group in both arms;
  - a PR-body disclosure if 10018 never dissolves.

### My spy/runner approval checklist (I approve by sha against this)
1. **Frozen tree:** the head is 1fa557abf or later (post-reorder), recorded by sha. Main is 3aafdb383. urban_political, s42, 2000 ticks, under audit_mode.
2. **The spy is read-only:** it wraps or observes, never mutates. Each arm's final state hash with the spy on equals the hash with the spy off, as one check per arm (or the existing positive-control pattern).
3. **Per tick, for every member of every group** (so lifetimes in both arms can be reported, and the members of 10018 are covered):
   - group id and membership;
   - the cohesion evaluation: leader state, each member's abandoning test, dissolve reason;
   - the expulsion check, with its criterion and value.
4. **Per tick, for entities 10, 28 and 8 in both arms** (C1-C3):
   - goal and active project kind, and changes to them;
   - the action chosen, its target, and its result or failure code;
   - movement steps that succeeded;
   - completed eat/harvest/craft/trade/attack;
   - hunger against the starvation threshold.
5. **The cause-(ii) condition:** for 10, 28 and 8, the candidate ids with life_stage, occupation and newborn flag, plus the pending-offer sender, so that "no newborn involved" is shown, not assumed.
6. **The runner computes C1, C2 and C3 mechanically** with W = 200 and prints, per eid and arm, the longest qualifying window. No hand judgement.
7. **Output:** the dissolve tick or "alive at 2000", and every group's lifetime in both arms.

## S9 checklist additions (rpg-designer, wider scope YES, relayed by lead-planner, 2026-11-18). Fixed before data.
- **Scope:** every group and every member, on both arms. This widens checklist items 3-5 from entities 10/28/8 to all members.
- **The block rule, computed mechanically by the runner:**
  - **t0 members:** a C1, C2 or C3 hit on head that is absent for the same eid on main BLOCKS. If the same eid hits on both arms, it is a main defect: reported, not a block. The comparison is keyed by eid, not by group id.
  - **Newborns:** a C3 hit BLOCKS outright. C1 and C2 hits are FINDINGs for rpg-designer to read before merge. Each newborn row carries its life stage, its group and the mother's C1/C2 status.
- **Unchanged:**
  - W = 200;
  - BALANCE otherwise;
  - every group's lifetime reported on both arms;
  - hit rows uncapped;
  - counts split into t0 and newborn members.
- **Checks I add at sha approval:**
  - the runner prints the verdict per eid as BLOCK, MAIN-DEFECT, FINDING or none;
  - unit positive controls for each verdict class (a head-only t0 hit, a both-arm hit, a newborn C3, a newborn C1);
  - no cap on the hit rows.
