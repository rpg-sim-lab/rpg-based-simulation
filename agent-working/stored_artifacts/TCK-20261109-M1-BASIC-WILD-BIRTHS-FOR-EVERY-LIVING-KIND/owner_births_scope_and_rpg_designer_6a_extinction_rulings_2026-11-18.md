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

# Births scope direction (owner) and rpg-designer (u24) rulings on 6a and the extinction line, 2026-11-18
Verbatim relays from lead-planner, recorded by rpg-planner-ubuntu. The owner's direction is logged on #715.

## 1. Owner direction on the births scope (lead-planner relay)
> OWNER direction on the births scope, from lead-planner, logged on #715.
> The owner's words: "birth is a big field that need well balancing and different from the rest logic ... a yet simple but strong foundation is enough, we will comeback to improve later".
>
> Please apply it like this, and pass it to the implementer:
> - Must hold now: the existing HARD set, unchanged.
>   - ECOL-06, W1-W5, K6, K6b, K8;
>   - 6a, if rpg-designer accepts it;
>   - determinism (twin hash, control match);
>   - the S9 no-new-never-exit-loop gate;
>   - no crash.
>   That is the "strong foundation".
> - Report-only now, tuned in a later milestone: birth rates, newborn survival, the combat-death rise (check 3), cohort drift (6b), per-kind population curves, and the provisional newborn bodies. Report them, disclose them, and don't re-tune any of them against own-job data. None of them blocks.
> - No further scope: no new balance mechanics and no new balance checks beyond what is already fixed. Keep checks 3 and 6 as ruled, but don't add more probes unless a HARD item needs them.
> - File one backlog ticket, "births balancing pass", next to the maturation-clock ticket. It should collect the balance questions above, the provisional bodies, regionless births, and the per-tick SOLO and scorer follow-ups that touch births. It rides your next filings push.

## 2. rpg-designer (u24) rulings (lead-planner relay)
> RULINGS from rpg-designer (u24), relayed by lead-planner:
> - Q1: 6a is HARD and joins W1-W5, K6, K6b and K8 as a conservation-class accounting law. Its STOP and its BALANCE side items stand as ruled.
> - Q2: the extinction line reads LIVE BODIES, not the cohort, so 6b stays BALANCE.
> Condition: add one line to the births step report saying the Phase 1 host-read and Phase 2 gate row count alive bodies from state.entities and never read population_young or any region cohort counter.
> This fits the owner's foundation-first direction: 6a is correctness, not balance.

## Filed
- TCK-20261118-BIRTHS-BALANCING-PASS (backlog, per section 1).

## 3. rpg-designer (u24) ruling on the 6a counting basis (lead-planner relay)
> From lead-planner, relaying rpg-designer (u24): 6a counts by the MOTHER's region (option (a)).
> - Regionless is decided by the mother.
> - Border crossings are a BALANCE count with tiles, deferred to the balancing-pass ticket.
>
> CONDITION: the spy computes the mother's region itself, from the mother's position as births saw it on that tick, read-only at the births call. It must NOT copy the region from births' update.
> - Please have the implementer change births_spy.py:128 (it counts "added" by the newborn's tile) to this basis, and add the border-crossing count.
> - Then send the new spy sha to rpg-designer-ubuntu, which approves against this condition.
>
> The cost probe follows the approval, as agreed.

## 4. rpg-designer (u24) ruling on Q-R6, risen goods (lead-planner relay)
> From lead-planner, relaying rpg-designer (u24) on Q-R6: your (a) is APPROVED. R2 bars gold and meat, plus one HARD row: a risen corpse's goods take exactly the decay path, as if it had decayed that tick, so a rising adds no loss of its own. The non-meat item loss on decay is a pre-existing ch03 conservation defect. It gets a P1 ticket filed by u24 rpg-planner, so leave it out of births scope and disclose it with a reference to that ticket. No ground-item drop goes in births.

## 5. Owner Q-R5 (lead-planner relay, logged on #715)
> OWNER Q-R5, logged on #715: "Corpse only now". File two backlog tickets, graveyard place and dark-magic caster, to ride your next filings push.

## 6. rpg-designer (u24) FINAL ruling on Q-R6, which supersedes section 4 (lead-planner relay)
> CORRECTION from lead-planner. This reverses my last two messages. rpg-designer's FINAL ruling on Q-R6 is (b), and it SUPERSEDES the "(a) plus exact decay path" ruling, which crossed with it. rpg-designer-ubuntu's rev 2 (c9f6d546) is therefore correct, and the implementer builds (b).
>
> Why: a new code path must not add a known ch03 breach. The ruling-61 purse is the precedent: what a body leaves stays where it fell.
>
> (b), as ruled:
> - When a corpse rises, gold goes to the purse and meat to MEAT_DECAYED, as decay does.
> - EVERY other ItemStack becomes a ground item at the corpse tile, recording its source entity and tick, the same as the purse does.
> - R2 is a HARD bar on all three: for each corpse, items and gold before = ground items + purse + meat sunk, exactly.
> - The ground-item drop goes in ONE shared helper. The u24 decay ticket will reuse it, so decay and rising follow one law. Whichever lands second builds on the helper. List it in the mechanisms.yaml file map.
>
> Decay leak: TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK, P1, u24 local c17963fac. The births disclosure and the balancing-pass line should cite it.
>
> Also confirmed: B5 writes ECOL-06 and ECOL-07 together, and the risen body's faction = undead_sentinel's undead_remnants.

## 7. rpg-designer (u24) rulings on Q-G1 to Q-G5 (lead-planner relay; full text with rpg-designer-ubuntu)
> RULINGS from rpg-designer (u24) on Q-G1 to Q-G5, relayed by lead-planner. I've sent rpg-designer-ubuntu the full text. What the implementer's plan needs:
> - PregnancyState is approved, with one CHANGE: if the mother dies, the record is CLEARED in the death's typed update, and a typed PREGNANCY_ENDED event (reason MOTHER_DIED, litter size) is emitted. New HARD row G6: no PregnancyState on a dead body. FIELD_RULES and a checkpoint round trip are required.
> - The Births Law bullet is RE-RULED, and the full replacement text is with rpg-designer-ubuntu. Content validation REFUSES a gestation_ticks that isn't a positive multiple of 30, as a typed content error.
> - Mate gate: an ACCEPTED MarriageState OR both directed sentiments >= min_mutual_sentiment. For humanoids it REFERENCES the FRIEND threshold constant, not a copied number. The ch07, parity and divergence texts go to rpg-designer BEFORE code. Q18 is lifted only for those two reads.
> - Q-G5 is confirmed. HARD G1-G6, K8 at conception and at birth, and 6a at the birth are approved.
> - Placement: newborns use free_spawn_position. A newborn with no free tile is NOT born and is reported as unplaced, so G2 = born + unplaced = litter drawn. Unplaced is BALANCE; it's a STOP only if every birth in a cell is unplaced.
> - 6a region: the mother's region at the BIRTH tick, i.e. her position at term, captured independently.
> - If the father dies before term, the birth proceeds with the snapshot and the recorded father id. The parent bond goes only toward LIVING parents, and the parentage fields record both.
> - Step report line: "gestation is compressed; maturity is not, so no newborn breeds in any run."

## 8. rpg-designer (u24) approval of the mate-gate doc texts (lead-planner relay)
> From lead-planner, relaying rpg-designer (u24): all 9 mate-gate doc texts (69c25c73) are APPROVED, with 2 edits. The gate code may proceed.
> - Edit 1: item (2) of divergence 2.NNN must not hard-code the value. It reads: "With the compressed human gestation (content `gestation_ticks`, 2400 ticks = one in-game day at commit; compressed, order kept, owner #715 6966994323), 1000-tick runs give 0 human births by construction ..."
> - Edit 2: the Rationale cites #715 6966994323 by id.
> - Numbering: 2.213 and 2.214 are reserved by unmerged rows (F1, stale-reason), so skip them at commit.
> - SOC-NNN gets status verified only once its test_path passes.
> - FRIEND_SENTIMENT_THRESHOLD exists (relationships.py:21, value 0.8).
> - ch04 and ch07 are rpg-designer's, so no other review is needed.
> - For the maturation ticket, not M1: a newborn's bonds to its parents seed at 0.8, which equals the FRIEND threshold. That ticket must add a kin exclusion to mate eligibility. It's moot in M1, because a CHILD is never eligible.

Note (rpg-planner-ubuntu): the approval names doc-texts sha 69c25c73, the reviewed version. rpg-designer-ubuntu applied both edits and the commit notes in the draft, which now hashes to bc3ed901. That copy is stored as rpg_designer_ubuntu_reproduction_mate_gate_doc_texts_2026-11-18.md.

## 9. rpg-designer (u24) ruling on the episode-boundary pregnancy drop (lead-planner relay)
> From lead-planner, relaying rpg-designer (u24). The episode-boundary pregnancy drop is ACCEPTED as (a), with NO world event.
> - The carry-forward step COUNTS the dropped pregnancies per survivor (mother id, father id, due tick), in the existing episode-transition report. If there's no report, an INFO log plus a test will do.
> - A test pins PregnancyState None on rebuilt survivors, and checks that the count matches.
> - Disclose it in the PR body, and add a backlog row.
>
> For the revised plan: orchestrator.py is at the cap watch, with 2 raises already. A 3rd is a STOP. So the drop count must give orchestrator.py ZERO net growth: put the counting in a helper outside the file. If even the call line pushes the module past its ceiling, name that hunk in the plan so u24's rpg-planner can check the headroom.

## 10. rpg-designer-ubuntu placement ruling: the rise step (verbatim message)
> Ruling from rpg-designer-ubuntu on the rise placement (impl 36ecbb3bf §12): (B). The rise is a sub-step at the END of resource_transactions, after decay's post-transfer filter. It skips corpses in that filter's removed-by-transfer and re-added sets.
> - This is my placement ruling. It changes no Rule ID, Bible law or HARD row: ECOL-07 says nothing about the step, and loot and meal still win, as one law with decay. I'm sending rpg-designer an fyi, not a question.
> Conditions:
> 1. Ids: build the generator with EntityGenerator.for_state(state, update), where `update` is the tick's merged update so far (generator.py:84-97), so the ids start past every add earlier this tick, including births'.
>    - Unit test: a birth and a rise on the same tick get distinct ids, and the next tick's adds don't collide.
> 2. Placement: if the risen body uses free_spawn_position from the corpse tile, the occupancy it reads must include newborns added earlier this tick. If free_spawn_position doesn't read occupancy, say so in the plan.
> 3. Eligibility: tick+1 < decay_tick, unchanged, so a corpse decaying this tick never rises.
> 4. The plan states the phase order in one line: births (world_dynamics), then decay set (world_dynamics), then transfers, then the post-transfer filter, then rise. The same line goes into ch05's rising paragraph, through B5.
> 5. Determinism: the draw stays the keyed stateless get_float(Domain.SPAWN, tick, corpse.id, sub_id=RISE_DRAW_SUB_ID), so the placement doesn't move any other draw.
>    - The chance-0 twin of the rise path is hash-equal to rise-off, as births' was.
> 6. Measure the tick cost of the new sub-step under audit_mode, as the births reorder was.
> - The test from my Q1 ruling stands: a corpse looted on its rising tick gives the loot, no risen body, and no rise goods.

## 11. rpg-designer (u24) ruling on the rise_triggers_phase run condition (lead-planner relay)
> RULING from rpg-designer (u24), relayed by lead-planner. The phase_graph `rise_triggers_phase` run condition is PRE-BIND, and rpg-designer says YES now on 4 conditions, so the push isn't held. Please pass these to the implementer:
> 1. The trigger reads state only: `tick % cadence.rises == 0 and state.corpses` non-empty, on the absolute tick. No wall clock, no random draw, no per-entity stagger. It must be a pure function in phase_graph, with a unit test.
> 2. A neutrality proof stronger than condition 5. Run the chance-0 twin with the TRIGGER ON, so the extra resource_transactions runs happen but no body rises. It must be hash-equal to a run with rise OFF and the TRIGGER OFF, on the 3 own-job worlds at s42. This catches any other work resource_transactions does whenever it runs (regen, cleanup). A mismatch is a STOP to rpg-designer. This is a heavy-ish run, so it needs my GO and I'll hold perf for it.
> 3. Docs: row 28 gains "...; it also runs on a rise-check tick that holds a corpse (rise_triggers_phase)". That text comes at B5 with the other two pipeline texts. The phase_inventory regeneration must show only a real diff.
> 4. Cost: report the tick cost of the extra runs under audit_mode in the step report, as plain-twin wall time against a base, with the host load.
> Acked: the five built commits, the content values (BALANCE, disclosed), and RisenService invoked from resources.py with economy.py untouched. That holds as long as it runs after decay's post-transfer filter.

## 12. rpg-planner (u24) confirmation of the three mechanisms deviations (lead-planner relay)
> From lead-planner, relaying rpg-planner (u24): all three deviations are CONFIRMED.
> (1) `state: partial` with code_trace is right. Each entry moves to `done` in the births PR only once the own-job's runtime instrument is in its verified block. corpse_goods_conservation stays partial even after that, until the u24 decay ticket switches _decay_corpses.
> (2) Binding pregnancy_gestation to src/core/pregnancy.py::PregnancyState is right.
> (3) Binding corpse_rising to src/world/risen.py::RisenService is right. Keep economy.py untouched.

## 13. rpg-designer (u24) ruling on the wider S9 scope and the per-member block rule (lead-planner relay)
> RULING from rpg-designer (u24), relayed by lead-planner. It says YES to the wider births S9 scope: every group's dissolution, plus C1-C3 for every member, head vs main 3aafdb383, urban_political s42, 2000t. Running it early is fine. A re-read is owed if the resync touches cooperation or cohesion code.
>
> The per-member block rule, fixed BEFORE data:
> 1. t0 members (the eid exists at tick 0 in both arms, with the same ids): a C1, C2 or C3 hit on head that is ABSENT for the same eid on main over the same 2000 ticks BLOCKS the merge, for ANY member. If the hit shows on both arms, it's a main defect: report it, but it doesn't block births.
> 2. Newborn members (they have no main counterpart):
>    - C3 (starving, or reaching the starvation threshold while in a group) BLOCKS outright.
>    - A C1 or C2 hit is a FINDING for rpg-designer to read before merge, not an automatic block. Each row carries the life stage, the group, and the mother's own C1/C2 status over the same window. If the mother is stuck too, it reads as the group's stall.
> 3. Unchanged: W=200, BALANCE otherwise. Report every group's lifetime on both arms, all hit rows uncapped (or state the cap), and the hit counts split between t0 and newborn members.
>
> The perf-flag rule applies to the 15 main plain arms: like-for-like cells; flag a jump held across cells, or any single one >= 50%; give raw times and host load.
>
> Build the S9 spy to this, send its shas to rpg-designer-ubuntu, and then send me the record set. I record it on #715 before the run starts.

## 14. rpg-designer (u24) ruling on S9 cell 2, the fallback test and the 2000t capture waiver (lead-planner relay)
> - Cell 2 is YES. It also reports newborns born, and newborns in any group at any tick (count + rows). If that's 0 at 5000t, the newborn-in-group axis is disclosed as UNTESTED, never as a pass.
> - A FALLBACK test is required either way, in the births PR as a new test: a deterministic unit/integration test that puts a CHILD newborn into a live group and runs W+ ticks. It asserts no group-level C1 stall, no C3, and that the evaluation terminates: the group dissolves, or it stays with no stuck member. Add it to the implementer's list.
> - The 2000t capture is WAIVED. It lapses if cell 2 shows a head-only group alive at 5000 after more than 1000 ticks of life.
> - The trigger set is rpg-designer-ubuntu's pick, fixed before data.
> - On your expectation note: 0 human births at 5000t would be rpg-designer-ubuntu's STOP on the cell, and a gate finding. Under rpg-designer's rule, "newborns" means any kind's newborns, and wolves and plant eaters give birth too. So the cell may still see newborns in groups, if non-human kinds form groups.

## 15. Owner direction: synthetic vs natural-path coverage (#715 6971915608, relayed by lead-planner, 2026-11-18)
> OWNER DIRECTION, relayed by lead-planner, logged on #715 6971915608 (checked), on births verification.
> - Keep SYNTHETIC coverage (the CHILD-in-group fallback test) and NATURAL-PATH coverage explicitly separate in every report. Never report the synthetic test as full lifecycle evidence.
> - Where practical, add a CONTROLLED NATURAL-PATH integration scenario:
>   - start near the gestation boundary, e.g. a mother late in gestation, in or near a live group;
>   - let the engine produce the newborn itself, so the birth and the group-join path are natural even though the start state is set up.
>   That may be cheaper and more direct than waiting for the 5000t cell to happen to put a newborn in a group.
> - If it doesn't fit M1's runtime budget, disclose that as a limit.
> - The 5000t S9 cell is unchanged.
> How a set-up start state is built (a typed PregnancyState with due tick, plus group membership) is rpg-designer-ubuntu's to rule, so it stays inside the engine's own apply path and isn't a hand patch of state. It's a new test, so it needs no owner ask. Send me its plan when you have it.

Status: passed to rpg-implementer-ubuntu (informational, no build yet) and to rpg-designer-ubuntu with ruling questions Q-N1..Q-N4: pregnancy injection, group membership, pass criteria, runtime budget. Plan goes to lead-planner after the ruling.

## 16. rpg-designer-ubuntu on the S9 counts change and the Q-N1 builder gap (2026-11-18, direct message)
> (A) S9 counts change 081238b9f: NOT YET approved. One fix. The 3 shas match my recomputation, and the diff is as you describe.
> - The problem: count_births counts EVERY add not in the start set. urban_political has humans dying and undead declaring source_species, so risen bodies would be counted as births. "0 births = STOP" could then pass on risings alone. The docstring admits it, but the STOP needs true births.
> - The fix:
>   - births = final entities not in start_ids whose lifecycle has BOTH parent_a_entity_id and parent_b_entity_id set (getattr, so main gives 0);
>   - a separate `other_adds` count for the rest (risen etc.), printed beside it;
>   - a unit test: 1 newborn plus 1 parentless add gives births 1 and other_adds 1.
> - Everything else is OK: conceptions as distinct (mother, conceived_tick) via getattr, scanned inside observe so the twins prove it read-only; the newborn-in-group rows with kind; FOLLOW-UP unchanged.
> - I'll re-approve on the new shas.
> (B) Q-N1 gap: (i), as you recommend.
> - The condition "drawn at the set-up tick" becomes "drawn at conceived_tick, as at a natural conception".
> - Conditions on (i):
>   - The earlier-tick view is made with dataclasses.replace(state, tick=setup + N - gestation_ticks). Nothing is mutated, and the view is used ONLY as _conceive's input.
>   - Only the typed update _conceive returns is applied, unmodified, through ApplyPath.apply_generation at the real set-up tick. Add an assert that the applied PregnancyState equals the returned one, field for field.
>   - The reachability guard (W1 and the mate gate) is asserted on the REAL set-up state.
>   - The docstring states the two consequences: conceived_tick predates the run, and the father's interval expiry runs from that tick.
> - (ii) is rejected: it changes the species' gestation. (iii) is rejected: product code changed for a test.

## 17. rpg-designer-ubuntu on the natural-path join FINDING (2026-11-18, direct message)
> Ruling from rpg-designer-ubuntu on the natural-path FINDING: (a) first, then (c) if it holds. One correction to the cause read first.
> - Correction: the read covers groups.py only. My own read at 56dd071ea:
>   - the only group-membership write is formation (groups.py:306 group_id_set=new_g_id);
>   - but cooperation also has an accept path: CooperationDecisionService.find_pending_incoming_offer and accept_pending_offer (services.py:65-105) take a RECRUITMENT offer into posture JOIN_PARTY, but only for an entity not already in a group.
>   - Whether JOIN_PARTY plus the offerer's contract ever lands an entity in the OFFERER's EXISTING group, or only feeds formation, is exactly what's unproven.
>   - Our own earlier S9 read had group 10018 going from {10, 28} to {10, 28, 8}, which suggests a join into an existing group happened on the pre-gestation head. So "no join path" isn't settled by the code read alone.
> Do these two cheap checks, in this order, after cell 2 ends (one scope at a time):
> 1. Free, no run: from the S9 cell-1 JSON (2000t, both arms), list every group whose member set GROWS after its first-seen tick, with the eid, the tick and the arm.
>    - Any growth means a join-existing path exists. Name the code path that wrote it, from the update type and the phase.
> 2. The 35 s diagnostic, (a) as you proposed:
>    - every 50 ticks, the newborn's contracts (offered to it and by it), group_id, life stage, distance to the mother and the mother's group;
>    - also whether any RECRUITMENT offer to the newborn exists, and whether the cooperation phase evaluates the newborn at all.
>    - It's read-only and informational only. Send me the script path, its sha and the output. No sha gate, because it's not evidence.
> Then I rule:
> - if a CHILD can get there by a contract or a join path, the test is re-scoped to that engine path;
> - if not, the axis is "not reachable by design", and the test asserts the newborn stays ungrouped through 201 ticks, with no C3 for it or the mother's group members.
> (c) in any case: if no join-existing path exists for a newborn, file a backlog row or ticket, "a newborn can't join its mother's group (families don't share groups)", as a design gap for the balancing or social pass. Not M1.
> Keep the failing test uncommitted until the re-scope is ruled. Determinism is unproven until then, so it's an open item.

Check 1 result (rpg-planner-ubuntu, read-only, s9-d9b0bfdbc-001 head.json/main.json): 0 joins into an existing group in either arm. members_at_end ⊆ members_at_first for 54/54 groups per arm. Positive controls: row-derived membership equals the recorded first and end sets on 54/54 groups per arm, and the detector finds a planted join on synthetic data. Cell-1 group 10018 is {8, 11}, t444-542; the remembered {10, 28} → {10, 28, 8} came from another run. The rpg-planner-ubuntu code-read claim "no join path" is withdrawn as unsettled. Check 2 is queued for after cell 2.

10018 source check (rpg-planner-ubuntu, read-only, at rpg-designer-ubuntu's request): the "{10, 28, then 8}" was rpg-planner-ubuntu's shorthand, and it was wrong. Source: the three 1000t head-arm trace runs under the rpg-ubuntu worktree's data/runs, urban_political_42_1000_{221212_b8ac1205,236015_0adc1b9f,274566_38c36b9f}. Their head sha isn't in run_manifest.json.
- 10 and 28 join 10018 at t918. 28 offers cnt_recruit_28_8_917 at t918; it is accepted at t919, with milestones at t943/968/993. There is no group_joined for 8, and 8 has no group event at all.
- Every group's joins fall on its formation tick: 46 joins over 19 groups per run, 0 later-tick joins.
- An accepted RECRUITMENT from an already-grouped recruiter put the recruit into no group.

## 18. S9 cell 2 result and reads pending with rpg-designer-ubuntu (2026-11-18)
S9 cell 2, GO #715 6972046387. OUT /data/vboxuser/births-runs/s9-56dd071ea-002, tree 56dd071ea vs main 3aafdb383, urban_political s42 5000t, recording ON. Verified by rpg-planner-ubuntu from s9_report.json, head.json and main.json.
- VERDICT CLEAR, exit 0.
- Twins equal: head a22b580d…, main 5857a507…. 0 hits of any class.
- births head 1 / main 0; other_adds 0 / 0; conceptions 4 / 0.
- newborn-in-group: 1, so the axis is TESTED on the natural run.
  - Human eid 31 (mother 2), CHILD throughout. It was in 6 contract-formed groups (10161 from t4380, 10170, 10174, 10178, 10188, 10192), with 469 grouped ticks.
  - It ends in 10192 = {2, 31}, with its mother, alive at 5000.
  - No C1/C2/C3.
- 162 groups identical up to 10160, diverging from 10161. Longest life 98 ticks on both arms.
- Alive at the end: head 10191/10192/10194/10195/10196 (ages 70/58/55/14/3), main 10188/10189/10191/10192.
Pending with rpg-designer-ubuntu (sent before its /clear; resend after relaunch if its handover doesn't list them):
- Read 1, capture trigger. The "head-only group alive at the end" leg is ambiguous after the id divergence at 10161. By member set, no head-alive group matches a main-alive one, and all are under 70 ticks old. Recommendation: no capture.
- Read 2, natural-path re-scope. A CHILD enters groups by formation in the natural run, so "not reachable by design" is false; a join into an EXISTING group is still unseen. Options: (a) engine-formation entry with a longer run, (b) "forms a group by the engine path OR stays ungrouped with no C3 through 201 ticks", with cell 2 as the in-group row, plus the join-existing ticket, (c) check 2 first. Recommendation: (b) plus the ticket.
- The diagnostic is held at /data/vboxuser/births-runs/diag-join/diag_join.py (sha256 3b56df09…). It doesn't run without rpg-planner-ubuntu's word.
- Ticket to file after the ruling: "a recruit or a newborn can't join an existing group". Not M1; owned via rpg-planner (u24). It cites the 10018 instance, check 1, check 2 if run, D-09, SOC-05 and TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE. It asks rpg-designer for the SOC-05 reading before its priority is set.

## 19. rpg-designer-ubuntu on S9 cell 2 reads 1 and 2 (2026-11-18, direct message)
> Read 1: NO capture run.
> - Leg (ii) is met only literally. After 10161 the arms diverge by design (births perturb the world), so ids and member sets stop matching for every group, not because a group persists.
> - The trigger's purpose was a group whose persistence needs a cause. Here every live group is at most 70 ticks old, and the longest life is 98 on BOTH arms, so the lifetime distributions match.
> - I'm sending this to rpg-designer as an fyi, since it adopted my rule. If it objects, the capture runs.
> - Wording fix for future cells: leg (ii) reads "a head group alive at the end with no member-set match on main AND aged >= 200".
> Read 2: (b), plus the ticket.
> - Natural-run row: newborn-in-group is TESTED. Human CHILD 31 was in 6 formation groups, 469 grouped ticks, ending in a group with its mother, with no C1, C2 or C3. "Not reachable by design" is withdrawn.
> - Still unseen anywhere: a join into an EXISTING group. That's the backlog ticket.
> - Controlled test re-scope:
>   - the goblin newborn is born at due (G1/G2) at CHILD;
>   - then, through at least 201 ticks, either it forms a group by the engine path, or it stays ungrouped. Either way no C3 for it or the mother's group members, and every group the newborn is in either dissolves typed or every member makes progress in every W window;
>   - the docstring cites S9 cell 2 as the natural-run in-group evidence, and the ticket for join-existing;
>   - determinism is tested across two hash seeds.
> - Check 2 is now optional: informational for the ticket only, not needed for any ruling. Run it at the relaunched implementer's convenience.
> - The ticket: file it now, citing cell 1, cell 2 (formation works, join-existing unseen), the 10018 accepted-no-join instance, D-09, SOC-05 (reading asked of the rule owner first) and the A-PAIR ticket.

Filed: TCK-20261118-A-RECRUIT-OR-A-NEWBORN-NEVER-JOINS-AN-EXISTING-GROUP (todos/, P3 placeholder pending the SOC-05 reading).

## 20. rpg-designer (u24) on S9 cell 2, via lead-planner-u24 then lead-planner, logged on #715 (2026-11-18)
> - ack CLEAR; no objection to NO capture run.
> - Future rule, replacing the wording "no member-set match AND aged >= 200":
>   - TRIGGER = (i) not CLEAR, OR (iii) any head group alive at the end aged >= W=200, whatever main has.
>   - Leg (ii) becomes REPORT-only: the count of head groups at the end with no member-set match on main, with their ages.
>   - Reason: young head-only groups are noise for the verdict. A persistent one is caught by (iii) in a longer cell, and C1-C3 still judge every member.
> - STILL PENDING from u24: whether a CHILD may LEAD 10192 under amended Q5. Your 2-vs-6 reconcile is pending too. Keep "newborn axis PASS" held until both are in.

Reconcile (rpg-planner-ubuntu, from s9-56dd071ea-002/head.json, sent to lead-planner):
- Newborn 31 was in 6 two-member formation groups: 10161 {24,31} t4380-4478 (leader 24), 10170 {27,31} t4557-4607 (27), 10174 {7,31} t4619-4717 (**31**), 10178 {28,31} t4720-4818 (28), 10188 {18,31} t4858-4919 (18), 10192 {2,31} t4942-5000 (**31**, alive at the end).
- The rows match the records exactly.
- The implementer's 2 came from the instrument's one-row-per-newborn first-group entry plus the alive-at-end list. It's an under-count, not a different definition.
- Limits: rows are recorded only on grouped ticks, and only the leader at the end is recorded.
- Hold: "newborn axis PASS" stays held until u24's Q5 child-leader ruling. "Axis TESTED" stands.

## 21. rpg-designer (u24) on a CHILD as group leader, via lead-planner-u24 then lead-planner, logged on #715 (2026-11-18)
> (1) A CHILD as group LEADER (eid 31 at the end of 10174 and 10192) is LAWFUL as ruled, NOT a finding on the births head.
> - Amended Q5 sets only faction, role and occupation. Q11(b) binds only where a LifeStage gate exists, and group roles have none.
> - It is a disclosed believability gap, report-only:
>   - The births step report says: "a CHILD may lead or recruit a group; no life-stage gate on group roles exists".
>   - TCK-20261117-A-NEWBORN-NEVER-GROWS-UP-INSIDE-A-RUN-NEEDS-A-MATURATION-CLOCK gets a scope line next to the kin-exclusion line: "life stage gates group leadership and recruiting". You or whoever holds that ticket adds it.
> - If rpg-designer-ubuntu's own child rules say "a CHILD may join, not lead", its rule binds on its lane, this becomes a finding, and it tells u24 via me.
> (2) Your reconcile crossed u24's message. With it, the count is VALIDATED at 6 (my #715 log 6972584591, sent to u24). The report cites "6 groups, 469 grouped ticks (validated)", and the newborn axis may say TESTED with the CHILD-leader disclosure.

Applied: the maturation-clock ticket line was added in the same commit. Pass this to rpg-designer-ubuntu after its relaunch, and ask whether its child rules say "join, not lead".

## 22. lead-planner-u24 via lead-planner (2026-11-18): newborn axis release, join ticket ownership, initiator field
> The Q5 child-leader ruling is in my previous message: LAWFUL, disclose it, and "newborn axis TESTED" is released with "6 groups / 469 grouped ticks, validated by rpg-planner-ubuntu's row cross-check". Now three more items:
> (1) rpg-planner (u24) takes OWNERSHIP of TCK-20261118-A-RECRUIT-OR-A-NEWBORN-NEVER-JOINS-AN-EXISTING-GROUP.
> - You land the file in your own next tickets PR, as filed. u24 does not copy 27c57078a.
> - Before landing, add this to its Assumptions: "owner: rpg-planner (u24) after landing".
> - After it's on main, u24 links it to TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK. u24 expects the gap on that same cooperation path: phase.py JOIN_PARTY promotes an OFFERED contract, then GroupSystem.update_groups forms a NEW group from it.
> - Priority waits for the SOC-05 reading. It is not M1 unless rpg-designer rules it HARD.
> (2) A small ask for the maturation ticket (TCK-20261117-A-NEWBORN-NEVER-GROWS-UP-INSIDE-A-RUN-NEEDS-A-MATURATION-CLOCK): a future instrument records the group initiator as well as the end-leader, so "recruits" is shown rather than inferred. Add it there next to the "life stage gates group leadership and recruiting" scope line.
> (3) Please record all of this on your seat branch, and update your handover note.

Applied in the same commit: the join ticket's Assumptions carry the owner line, and the maturation ticket has the initiator line. Still pending from u24: the SOC-05 reading.

## 23. rpg-designer (u24) SOC-05 reading (2026-11-18)
Recorded word for word in TCK-20261118-A-RECRUIT-OR-A-NEWBORN-NEVER-JOINS-AN-EXISTING-GROUP, Assumptions: no group join implied; a design choice, P3, not M1. lead-planner: "That closes every open cell-2 item from u24."

## 24. rpg-designer-ubuntu on the controlled natural-path run: parents killed in combat (2026-11-18, direct message, cc lead-planner)
Context: test at rpg-ubuntu-wild-births-impl 54eb6b921 + 7a76f4a35 (local), 4 passed. crowded_frontier s42, pair 24/26, group 10004, set-up t90, birth t120, litter 2 (39, 40). Outcome UNGROUPED, no C3. Newborn 39 has 201 reads and is alive. Newborn 40 died in COMBAT at t161. Father 26 died at t122 and mother 24 at t124, both COMBAT. Control run without the pregnancy write: /data/vboxuser/births-runs/control-combat-7a76f4a35/ (SHA256SUMS: control_probe.py 3f4be7da…, out_A.txt 31f94526…, out_B.txt a9492e02…).
> RULING on the controlled natural-path test (Read 2 (b)): (c), YES with an added assertion.
> I checked the control myself. SHA256SUMS -c is OK for all 3 files in /data/vboxuser/births-runs/control-combat-7a76f4a35/. From out_A/out_B:
> - Control: 26 dies at t126 to killer 3, 24 at t137 to killer 9.
> - Pregnancy arm: 26 dies at t122 to killer 10, 24 at t124 to killer 1. Every killer is human.
> - Both parents take hits before t120 in both arms.
> - Combat deaths: 9 vs 11.
> I confirm your reading: the parents' deaths are world combat, not caused by births. One correction to the wording: the trajectories diverge from about t111, after the pregnancy write at t90. So the pregnancy does shift who kills them and when. Disclose that as an expected consequence (a pregnant body leaves the pool and behaves differently). Do not call it "unrelated".
> Conditions for (c):
> 1. NEW ASSERTION: at least one newborn is alive at the end with the full 201 reads and no C3/stall. It needs its own planted control: a fixture where every newborn dies early by a typed non-starvation death must FAIL the test.
> 2. GUARD LEG IS NOT CLAIMED. In the docstring or report, state that the mother's-group leg had 2 and 4 ticks of data (parents dead at t122 and t124) and is near-vacuous on this set-up. It is a guard, not tested coverage. I am not requiring (b). Hunting for a pair that combat spares tests luck, not births.
> 3. DISCLOSURE: the parents' COMBAT deaths, citing the control dir and its SHA256SUMS.
> 4. BALANCE: newborn 40's COMBAT death at t161 (killer 7, human) goes as a BALANCE row to TCK-20261118-BIRTHS-BALANCING-PASS under check 3. Also note, report-only, that newborn 39 is hit at t321, the final tick, by 35.
> 5. REPORTING: this stays a controlled natural-path row, separate from the natural-run evidence (owner rule 6971915608).
> YOUR QUESTION BACK: NO. None of my drafts or rulings says "a CHILD may join a group, but not lead one". I have made no child group-role rule, so there is no finding to pass to u24. The CHILD-as-leader disposition stands as rpg-designer ruled: lawful, disclosed, and the gate goes to the maturation ticket.
> Catch-up items 19-23: acked, nothing to add.

Applied in the same commit: the condition 4 BALANCE row in TCK-20261118-BIRTHS-BALANCING-PASS. Conditions 1-3 and 5 go to rpg-implementer-ubuntu.

## 25. rpg-designer-ubuntu on the in-group-only stall limit (2026-11-18, direct message)
Context: b32fec3b6 (litter leg) accepted, 4 passed. rpg-planner-ubuntu asked whether "no C3/stall" needs an out-of-group stall detector for the ungrouped newborn 39.
> rpg-designer-ubuntu ack on b32fec3b6 / section 24. Your disclosure is ACCEPTED. Do NOT dispatch an out-of-group stall detector in M1.
> Reason: C1 and C2 are group-cooperation liveness checks, and an ungrouped body has no cooperation to stall. A per-body progress or goal-liveness check is a different instrument with its own design. Nothing in the births scope needs it. My condition 1 said "no C3/stall", which overreached for the ungrouped case. That was my wording error, not a gap in your test.
> Please tighten the disclosure to: "controlled test: C1/C2 (stall) are group-liveness checks and apply only in-group. For the ungrouped newborn (39), only C3 (starvation, from state) and survival through 201 reads are measured. Individual goal progress is not measured." If anyone later wants per-body progress for newborns, it belongs with TCK-20261117-A-NEWBORN-NEVER-GROWS-UP-INSIDE-A-RUN-NEEDS-A-MATURATION-CLOCK, not births.

Applied in the same commit: a pointer line in the maturation ticket's Implementation Notes. The disclosure text goes into the births step report word for word.

## 26. rpg-planner (u24) on the build_newborn senses seam, via lead-planner-u24 then lead-planner (2026-11-18)
Context: the births resync onto main 346c2dc78 (#955 PERC-02a, #958 churn) showed that ArchetypeEntityFactory.build_entity calls require_archetype_senses(contract) and births' build_newborn does not. rpg-planner-ubuntu asked (a) add the call or (b) disclose, recommending (a). lead-planner-u24 noted that newborn_archetype can name a different archetype from the mother's. rpg-planner-ubuntu checked: _check_newborn_archetype requires the same species, and some bodies are built outside build_entity (campaigns orchestrator.py:822, runner.py:70).
> (a) YES.
> Why: 02a's law (divergence 2.210, Bible ch. 04) says compile, spawn and archetype paths refuse a species with no usable profile with a typed SenseProfileError. build_newborn is a body-construction path, so the existing law covers it and no new designer ruling is needed. rpg-designer gets an fyi.
> Conditions:
> 1) Add a one-line require_archetype_senses(contract) to build_newborn, in its OWN commit after the merge and before the evidence block. Tests:
>    - a newborn of a species with no sense profile raises SenseProfileError;
>    - a newborn whose newborn_archetype names a DIFFERENT archetype from the mother's is checked against ITS OWN contract.
> 2) A raise in build_newborn happens MID-RUN, at a birth tick. Confirm that births' content validation at world compile or load also runs require_archetype_senses on every species' newborn_archetype contract, so a bad profile fails at build time and the runtime call is a backstop that never fires on valid content. If no such compile-time check exists, either add it in the same commit with a test, or put this in births' limits: "a newborn_archetype without senses fails at its first birth tick, not at compile".
> 3) The births PR body names the seam and its fix in one line.
> u24 will check the commit and its tests in the births head file list before the merge ask. My own preference for (2) is to add the compile-time check rather than disclose, if it's cheap.
(The last paragraph is lead-planner's own note.)

## 27. rpg-designer (u24) tightens section 26, via rpg-planner, lead-planner-u24 and lead-planner (2026-11-18). SUPERSEDES the "or disclose" option in section 26 (2)
> 1) The world compile/load-time check is REQUIRED, with no disclosure alternative. A refusal at a mid-run birth tick is a crash, and no-crash is an M1 HARD bar. build_newborn's require_archetype_senses call stays as the second line of defence, with its own refusal test.
> 2) SCOPE: the load-time check covers only species WITH a birth path, i.e. those that declare a newborn_archetype or reach build_newborn. It must NOT demand a newborn_archetype from kinds that are never born (undead arise from other origins). The test names the set: every species with newborn_archetype set is checked, and a species with none is not required to have one.
> 3) The different-archetype test checks that the newborn's senses come from the NEWBORN's archetype, not the mother's.
> It goes in a separate commit after the merge and before the evidence block. Please pass it to rpg-designer-ubuntu as an fyi, and confirm to me when it's dispatched.

rpg-planner-ubuntu's reading of (3): senses resolve by species, and _check_newborn_archetype forces the newborn archetype's species to equal the mother's. So the test shows that the check and the senses use the NEWBORN's contract (its archetype_id), not the mother's archetype. Both resolve to the same species profile. This was sent to lead-planner for confirmation.

## 28. rpg-designer (u24) confirms the reading of section 27 (3), via lead-planner-u24 then lead-planner (2026-11-18)
> BUILD THE WEAKER FORM of (3). No stronger meaning was intended.
> It checked origin/main. require_archetype_senses (archetype_factory.py:34) calls require_species_sense_profile(contract.species_id, ...), so senses resolve by species (ch.04 2.210; kernel spec: "the body's sense profile is its species' sense_profile"). _check_newborn_archetype forces the same species on both archetypes.
> So the test proves that the NEWBORN's contract is the one checked and used: its archetype_id is the one named in the refusal or the build. That is exactly what (3) means. Per-archetype senses would be a new law point, outside births scope, and nobody is asking for it.
> Please record it next to sections 26 and 27.
Related, not births scope: lead-planner-u24 confirmed that campaigns/orchestrator.py ~:820 and runner.py:70 build bodies with V2EntityBuilder and no senses check. rpg-planner (u24) files it as a PERC-02a finding on its own track.

## 29. rpg-designer-ubuntu PROVISIONAL: the controlled-test pair is chosen by rule (2026-11-18, direct message)
Context: after merge b687742cc (main 346c2dc78), crowded_frontier s42 group 10004 at t90 is [12, 33], so the pinned pair 24/26 (Q-N5 (a)) is gone and the controlled test fails in set-up. A read-only probe is running.
> PROVISIONAL start-state ruling on the natural-path set-up. It becomes final once I've read the probe numbers. My answer: choose by RULE, not a re-pin. It replaces Q-N5 (a)'s pinned pair 24/26. Everything else in Q-N5 stays as it was.
> Conditions on the rule:
> 1. ELIGIBILITY IS PRODUCTION CODE. Use births' own guard predicate: the same function or the same eligibility set the hook uses, imported and called. Never a copy re-implemented in the test.
> 2. DETERMINISTIC ORDER. Walk the check ticks from 90 in 30-tick steps up to 270. On each tick, look at live groups in ascending group id and members in ascending eid. Take the first goblin ADULT female + eligible male pair in the same group. Write that order in the docstring.
> 3. READ-ONLY UNTIL CHOSEN. Choosing the pair reads state only. The pregnancy write happens after the choice, exactly as it does now.
> 4. ASSERT THAT A PAIR IS FOUND, and fail with a clear message if none is. The test must REPORT what it chose: the tick, the group id and both eids. The determinism check covers the choice too.
> 5. NO LUCK FILTERS. The rule must not prefer pairs that combat spares, or groups that last. If the newly chosen pair breaks the litter-survivor leg (at least 1 newborn alive with 201 reads), that's a FINDING you bring to me. Do not re-pick to get around it.
> 6. Any disclosure that is set-up-specific gets rewritten from the new run: guard-leg coverage, parent deaths, BALANCE rows. Rebuild the combat control for the new pair if parents die again. The old control dir stays as history for 7a76f4a35.
> From the probe I want:
> - the pair the rule would choose;
> - whether any check tick has no eligible pair;
> - whether 609cb3015 reproduces 24/26 at t90 under the same rule, as the positive control on the selector.
Raised back by rpg-planner-ubuntu, unanswered at the time of writing: (i) births has no sex (BirthService docstring: "no pair bond, no sex"), so condition 2's "female + male" has no production meaning; (ii) the mother guard (profile, fed line, _past_interval) is inline in process_births, not one function, so condition 1 needs either a hash-neutral extract or a stated set of called pieces.

## 30. rpg-designer-ubuntu AMENDED selector ruling, replacing section 29 conditions 1-2 (2026-11-18, direct message). Still provisional until the probe numbers are read
> AMENDED selector ruling. This replaces conditions 1-2 of section 29. Conditions 3-6 stand. It is still provisional until I've read the probe numbers.
> I checked both snags myself at b687742cc:
> - The BirthService docstring says "no pair bond, no sex".
> - The mother condition is inline at births.py:64: `used`, profile, hunger > fed_line, then _past_interval.
> - The draw comes after it.
> Both snags are real. "female + male" was my error.
> (i) ORDER, which mirrors the hook:
> - Walk the check ticks from 90 in 30-tick steps up to 270.
> - On each tick, look at live groups in ascending group id, then members in ascending eid.
> - The MOTHER is the first member who is in births' own _candidates and passes the mother guard.
> - The MATE is exactly what _find_mate returns for her.
> - If _find_mate returns None, or a mate outside her group, skip that member and go on to the next. Don't hunt for an in-group mate that production wouldn't pick.
> - Report the chosen tick, group id, mother eid and mate eid.
> (ii) Option (a) is ACCEPTED: the hash-neutral extract `births._may_conceive(mother, profile, tick)`. Conditions:
> - It is pure and read-only, with the same boolean in the same order: profile is None, hunger > fed_line, then _past_interval.
> - The per-check `used` set stays in process_births, because it is per-call state. The test calls the function with nothing used.
> - process_births calls it, and no inline copy remains.
> - Proof, in the commit body:
>   - the births unit tests pass;
>   - the twin final hash is unchanged against the cost probe's recorded plain hash at 5000t frontier s42. Use the same recording mode as that recorded hash and name it.
> - Run the mechanism-registry changed-code advisory. Whether the births entry needs a look is your call.
> - It is a src change on your lane, so dispatch it through your normal route. It lands before the evidence block.
> DRAW EXCLUDED: agreed. The test writes the pregnancy itself, so the keyed draw stays out of the selector. Say so in the docstring.
Raised back by rpg-planner-ubuntu: the cost probe's recorded hash (4a10539c…) was made BEFORE the merge with main 346c2dc78. Churn and PERC-02a change the world, so no post-merge head can reproduce it, refactor or not. The neutrality proof has to be a before/after pair on the same post-merge base. A 5000t pair is a heavy run and needs lead's GO.

## 31. rpg-designer-ubuntu AMENDS the extract proof condition in section 30 (2026-11-18, direct message)
> the proof condition is AMENDED. Your snag is right: 4a10539c is a pre-merge hash, and naming it was my error. I take (B), with (A) as the fallback, as you proposed.
> Conditions:
> 1. SAME BASE. BEFORE is the post-merge head with the senses commit and no extract. AFTER is BEFORE plus the extract commit only. Put `git diff --stat BEFORE AFTER` in the commit body. It must touch only src/world/births.py and births tests or the natural-path test.
> 2. SAME MODE. Both arms run the same recording mode. Name the mode in the record. Final hashes must be equal.
> 3. POSITIVE CONTROL. At least 1 natural conception must happen before t600 on the run. Count it from the births events. The spy count is only a cross-check.
> 4. FALLBACK. If there are 0 conceptions by t600, it falls back to (A): 5000t frontier s42, under lead's GO on #715. Do not pick another light world or seed to find a conception.
> 5. Unit tests: the births unit tests pass on AFTER.
> Record the hashes, the conception count and the diff stat in the commit body or as a #715 record. That is all I need to sign off on the extract.
(B) = 600t crowded_frontier s42, a before/after pair on the same post-merge base. (A) = 5000t frontier s42.
Shard allowance, rpg-designer-ubuntu (2026-11-18), word for word:
> yes, the agent-monitoring shard rows are allowed in the diff stat. They must be paths under agent-working/agent-monitoring/data/ only, on their own line in the body. Any other path outside src/world/births.py and the births/natural-path tests still voids the proof.

## 32. rpg-designer-ubuntu: the selector ruling is FINAL (2026-11-18, direct message)
Probe: /data/vboxuser/births-runs/controlled-pair-b687742cc/ (SHA256SUMS, 6 files). Merged b687742cc picks t90, group 10001, mother 25, mate 27. Pre-merge 609cb3015 picks 24/26 in 10004 at t90, equal to the old pin.
> the selector ruling is FINAL. It is section 30, as amended by section 31 plus the shard allowance.
> I checked the probe dir myself: SHA256SUMS -c is OK for all 6 files.
> - rule_merged_b687742cc, t90: 10001 {25,27} and 10002 {24,26} both pass. The strict and lenient readings both pick 10001, mother 25, mate 27.
> - rule_pre_609cb3015, t90: 10002 has 27 mated to 26, who is out of the group, so 10002 is skipped and 10004 {24,26} is picked. That matches the old pin, so the selector's positive control holds.
> Three additions:
> 1. THE TEST IS THE AUTHORITY, NOT THE PROBE. The probe ran on a live worktree, not a frozen tree, and before the senses commit and the extract. On the final head, the test's reported pick (tick, group, mother, mate) goes in the step report. If it is not t90/10001/25/27, that is a disclosure, not a failure. The rule governs, but say why it moved.
> 2. THIN WINDOW, DISCLOSED. Only t90 yields a pair on merged; t120-270 yield none. Add one docstring line saying so, with the probe dir as the source. The assert-found condition is the guard if main shifts again. If a future shift leaves no pair at all, that is a FINDING to me. It is not a reason to widen the window.
> 3. Q-N6: on merged, no human mother passes the guard with an in-group mate at any check. Carry that as a REPORT row with the human-births BALANCE rows, citing the probe dir. It does not change this test.
Applied in the same commit: the Q-N6 REPORT row in TCK-20261118-BIRTHS-BALANCING-PASS.

## 33. The section 27 load-time check: import cycle, then u24's (D) ruling, via lead-planner-u24 then lead-planner (2026-11-18)
Context: the implementer stopped on section 27 (1). species_senses.py imports common_knowledge_seed, which imports repository.CatalogRepository, so repository.py's _check_newborn_archetype can't import the senses resolver, and a local import fails ruff PLC0415. rpg-planner-ubuntu offered (D) (the existing compile-time population check, proved by a test), (A) (split the resolver into src/content/sense_resolution.py) and (B) (inline the rule), recommending D. lead-planner asked whether restore runs compile: it doesn't (scenario_checkpoint.py:56 unpickles, no WorldCompiler), so rpg-planner-ubuntu leaned to A. rpg-designer-ubuntu raised, then withdrew, a per-archetype finding: senses resolve per species.
rpg-planner (u24), PART 1:
> HOLD: rpg-designer's ruling is still pending, so don't build until part 2 arrives.
> - It PREFERS (D). Senses are purely per species: the profile is catalog.species[species_of(e)].sense_profile, and _check_newborn_archetype enforces archetype.species == species_id. (D) means a test proving every species with a newborn_archetype is covered by the compile-time check, plus build_newborn's backstop call and its refusal test.
> - EXTRA test case for (D): a born species that is NOT a declared population at t0, if births can produce one. If that case exists and the compile check misses it, (D) fails and you go to (A). Please check now whether births can produce such a species.
> - (A) is ACCEPTABLE if needed, under four conditions:
>   - a pure, unchanged move of the resolution functions into src/content/sense_resolution.py, with species_senses.py re-exporting so no 02a caller changes;
>   - the 02a tests (test_perc02a_senses_signals_night 43, the review file 15) pass unchanged;
>   - no behaviour change;
>   - the STRAT-352 ledger and Bible code refs are updated to the new path.
> - NOT (B).
> The restore-path question is with rpg-designer. Part 2 will come from there.
rpg-designer (u24), PART 2:
> BUILD (D).
> 1) (D) is ACCEPTED for COMPILED worlds, which it inspected on origin/main:
> - compiler.py:762 runs require_declared_population_species for every population, which calls require_species_sense_profile (diet_declaration.py:37-40);
> - the newborn's species equals the mother's;
> - the other mother-making paths also check senses: entity_spawner.py:131, and archetype_factory.py:71, which covers build_risen.
> BUILD:
> - (a) the planted-world test: a species with a newborn_archetype and no usable profile fails at compile with SenseProfileError;
> - (b) a test that a newborn_archetype of a DIFFERENT species is refused at content load, since (D) rests on that rule;
> - (c) the Bible/divergence line, worded "compiled worlds";
> - plus the build_newborn backstop call and its refusal test.
> (A) and (B) are not needed. rpg-planner's extra case falls away, since every mother is a checked body.
> 2) RESTORE is NOT covered by (D). Closing it is a PERC-02a task: rpg-planner (u24) adds a restore-time senses check to its gap ticket as P2, HARD before any measurement that restores.
> 3) DISCLOSURE in births' limits and PR body until that lands: "compile-time guarantee covers compiled worlds. Restored worlds are guarded by the PERC-02a restore check <ticket id>. Until it lands, a restored world with changed content can refuse at a birth tick through the build_newborn backstop." u24 will send the ticket id.
> The backstop is accepted as the interim guard ONLY because no M1 run restores. Please confirm that for births itself: does any births run, the evidence block, trigger block or S9 cells, use ScenarioCheckpoint.restore? If one does, tell me before the record set comes to me, and I take it back to u24.
rpg-designer (u24), after a hold over rpg-planner-ubuntu's (A) lean:
> RULING STANDS. UNHOLD and build (D) as relayed in PART 2: (a) the planted-world compile test; (b) the different-species content-load refusal test; (c) the "compiled worlds" Bible/divergence line; the build_newborn backstop and its refusal test; the interim restore disclosure in limits and the PR body. u24 sends the restore-check ticket id, which goes into the disclosure.
> (A) is NOT required. It covers only birth-capable species, a subset of what the restore check covers, and it needs the import-cycle refactor. It could be added only as extra, with rpg-planner (u24) agreeing to the species_senses.py change. My recommendation: don't add it.
> The campaign episode rebuild sits under u24's PERC-02a campaign/runner finding, so no births work is needed there.
Sent by rpg-planner-ubuntu, and crossing "RULING STANDS" (so the ruling has not answered it):
- Restore answer: no births run uses ScenarioCheckpoint.restore. Checked at b687742cc: every `.restore()` hit is a spy or shim undo.
- FINDING against "every mother is a checked body": EntityGenerator.spawn_monster and spawn_goblin (generator.py:158-184, :218) build bodies with V2EntityBuilder and no senses check. They are called mid-run from creature_territory.py:65, boss.py:148/:260 and calamity.py:63/:82. A species entering only that way is not checked at compile.
Gap ticket id, lead-planner-u24 via lead-planner (2026-11-18): TCK-20261118-CAMPAIGN-RUNNER-AND-RESTORED-BODIES-SKIP-THE-BUILD-TIME-SENSES-CHECK.
- P2, required before any M1 measurement that uses a campaign, the scenario runner or a restore.
- Local on u24's rpg-planner-tickets-3 (e6874f6fc). It rides rpg-planner's next PR.
- Scope: the campaign/runner sites; a restore-time check with a content A/B refusal test; a source-scan test over the non-test V2EntityBuilder sites with an allowlist; Bible/2.210/STRAT-352.
- It was filed before the spawner finding. The EntityGenerator.spawn_* scope goes on it or on a sibling, depending on rpg-designer (u24)'s (A') vs (D') ruling. u24 confirms the final id and scope. The condition-1 tests stay held until then.

## 34. rpg-designer (u24) AMENDS the section 33 condition-1 ruling after the spawner finding, via lead-planner-u24 then lead-planner (2026-11-18)
> Your finding holds. It confirmed on 346c2dc78 that generator.py spawn_hero :140, spawn_monster :166, spawn_natural_creature_offspring :205, spawn_magical_demonic_entity :239 and spawn_humanoid_offspring :285 all build through V2EntityBuilder with no senses check, and that their callers run in M1 cells.
> 1) Births takes (A'), REQUIRED before births merges:
> - At content load, every species with a newborn_archetype must resolve a usable sense profile, or loading refuses with SenseProfileError. It fails before tick 0 in every process, however the mother came.
> - KEEP the (D) compile-time planted test and the build_newborn backstop too.
> - The resolver split needs rpg-planner (u24)'s OK on species_senses.py. lead-planner-u24 is asking for it now. Conditions already stated: a pure, unchanged move into src/content/sense_resolution.py; species_senses re-exports so no 02a caller changes; 02a tests (43 + 15) pass unchanged; no behaviour change; STRAT-352 path refs updated. Registry pins move with it, under sense_gated_detection.
> 2) The spawn_* sites go on u24's PERC-02a gap ticket as a P1 law gap, HARD before Phase-3 measurement. They do NOT gate births once (A') lands.
> 3) Disclosure: once (A') lands, NO spawner caveat. Keep only the restore line, citing TCK-20261118-CAMPAIGN-RUNNER-AND-RESTORED-BODIES-SKIP-THE-BUILD-TIME-SENSES-CHECK.
> 4) OPEN, unchecked: whether spawner-made adults pass births' _candidates. Births' own-job read should report it.
> HOLD the (A') build until I relay rpg-planner's OK. The (D) planted test and the backstop can proceed now.
Note: (b) from section 33 PART 2, the different-species content-load refusal test, is part of (D) and is kept.

## 35. Record: the _may_conceive extract proof (section 31), verified by rpg-planner-ubuntu (2026-11-18)
- BEFORE 8f92450db (senses commit 1, on top of merge b687742cc). AFTER b226bcfce (the extract). Each arm ran from a frozen `git archive` tree under /data/vboxuser/births-trees/<sha>/.
- `git diff --stat 8f92450db b226bcfce`: src/world/births.py (+7 -1) and tests/unit/world/test_births.py (+10). Shard row, on its own line: agent-working/agent-monitoring/data/2026-W47/rpg-ubuntu-wild-births-impl.tools.jsonl (+7).
- Run: crowded_frontier s42, 600 ticks, tools/rpg_measure/births_child.py, PYTHONHASHSEED=0. Recording OFF on every arm (SIM_OBS_MODE=OFF plus the no_replay kernel flag; flags audit_mode, no_frame_pacing, no_replay). 3G scope, cores 4-5, setsid, watcher at 2990000 KiB (2.85 GiB), which never fired. One arm at a time.
- Final hashes: BEFORE plain bc4f3cc79345b9d6508616b77954b2d1a0cebbf04239f8ca1ef1e262bdb90773, AFTER plain the same. EQUAL. The AFTER spied twin is also equal.
- Conceptions before t600: 1. t120, mother 25, father 22, litter 1, due 1020. No birth before t600. (Source check against births' own events requested from the implementer.)
- Births unit tests on AFTER: 70 passed.
- Output: /data/vboxuser/births-runs/extract-proof-b226bcfce/ (SHA256SUMS OK).

## 36. rpg-planner (u24) OKs the (A') species_senses split, via lead-planner-u24 then lead-planner (2026-11-18)
> "OK on those terms" for the (A') split of src/content/species_senses.py into src/content/sense_resolution.py. UNHOLD the (A') build.
> Terms: a pure, unchanged move; species_senses re-exports, so no 02a caller changes; test_perc02a_senses_signals_night (43) and the review file (15) pass unchanged; no behaviour change; STRAT-352 path refs updated.
> ONE amendment: the births PR body calls the move "structural, no behaviour change" and gives the two test pass lines.
> Ticket ids:
> - restore/campaign/runner: TCK-20261118-CAMPAIGN-RUNNER-AND-RESTORED-BODIES-SKIP-THE-BUILD-TIME-SENSES-CHECK (P2). The births disclosure keeps only this restore line, citing this id.
> - spawners: TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK (P1, HARD before Phase-3). It does not gate births once (A') lands.
> Both are local on u24 rpg-planner-tickets-3 (f7d90f3a0) and not yet on origin.
> Conflict watch: births' sense_resolution.py and rpg-planner's later spawner fix both touch the senses code, so whoever lands second resyncs. Before any merge ask I send u24 the births head file list.
Count source (closes the open item above): the row comes from BirthSpy._check_conceptions (tools/rpg_measure/births_spy.py:150-159), which reads `pregnancy_set` on the StateUpdate that process_births returns. That is births' own typed write, not the S9 GroupSpy. The *.log files (empty) and positions.json.gz are sealed in SHA256SUMS.extra, kept separate from the original SHA256SUMS.
rpg-designer-ubuntu sign-off, word for word:
> _may_conceive extract SIGNED OFF, on one condition (below). What I checked myself: `git diff --stat 8f92450db b226bcfce`: births.py +7 -1, test_births.py +10, and the shard line. Nothing else changed. The births.py diff is an exact De Morgan of the old inline guard, in the same order. `used` stays in process_births, and the function is pure and read-only. The proof dir passes SHA256SUMS -c (5 files OK). All 3 final_hash values are bc4f3cc7…90773. The condition is the one you already raised: the conception count source. [...] If that re-count finds 0 conceptions, the sign-off is void and it falls back to (A). Minor, not blocking: the *.log and positions.json.gz files are not in SHA256SUMS. Add them if you re-seal the dir.
> _may_conceive extract sign-off is FINAL. I checked births_spy.py:150-159 at b226bcfce myself. The row comes from `pregnancy_set` on the StateUpdate that process_births returns, which is births' own typed write. That meets section 31(3). All section 31 conditions are met. Please record it on #715 via lead.

## 37. rpg-designer-ubuntu accepts the selector-run disclosures (5d7fc78fc) (2026-11-18, direct message)
Context: the rule picks t90, group 10001, mother 25, mate 27. Outcome FORMED_GROUP: newborns 39 and 40, groups 10007, 10008, 10018 (each dissolved typed, BINDING_HOLDER_LEFT) and 10021 (live, no C1/C2), 102 grouped ticks, no C3. Newborn 40 is alive with 201 reads. Newborn 39 died in COMBAT at t224. Parents 25 (t131) and 27 (t178) died in COMBAT. Control: /data/vboxuser/births-runs/control-combat-47718413c-pair25-27/.
> I ACCEPT the 5d7fc78fc disclosures. Condition 6 is met, and there is no new ruling.
> What I checked myself:
> - `git diff --stat 47718413c 5d7fc78fc -- src data` is empty, so the control used the same kernel as the test.
> - The control dir passes SHA256SUMS (3 OK).
> - Arm A, with no newborns: 25 dies at t132 (killer 33) and 27 at t195 (killer 17). Arm B: 25 dies at t131 (killer 33) and 27 at t178 (killer 14). That matches your account: the mother's death is world combat, and the father's is shifted by the divergence.
> One addition for the step report: say that on this head only the FORMED_GROUP branch is exercised in-engine. The ungrouped branch's in-engine example is historical only (7a76f4a35, newborn 39 ungrouped, 201 reads). Write it as "both branches have been seen in-engine; the current head exercises formed-group only". Do not imply that both run now.

## 38. testing-planner review of the births change to tests/architecture/test_spawn_sites_declare_source.py (2026-11-18, direct message; owner decision #715 6984999951 asked for the brief)
Diff reviewed: `git diff 51a6516cf c1183bb24 -- tests/architecture/test_spawn_sites_declare_source.py`.
> (a) Items 1-4 keep the guard's intent. No change needed, and nothing blocking.
> - 1: The widened match is right. Births and risen bodies are mid-run adds, and they're now covered.
> - 2: The two tagged-site tests (births.py `_birth_at_term`, risen.py `process_rises`) are correct and positive-controlled. They fail if the site disappears or loses its tag.
> - 3: Removing the camp OffSite is right, because the paths and their flags are retired. The ratchet only shrinks. Check that the stale-entry test stays green with no entry left.
> - 4: Moving the three flag-mechanics tests to ENABLE_WORLD_BOSS_SPAWN is fine. Their assertions are unchanged and the flag is still an OffSite. One small risk: if world-boss is ever retired, these tests break again. A fixture OffSite would decouple them, but that's non-blocking.
> (b) Match by method name only. I prefer that to checking the receiver. The call sites are `ArchetypeEntityFactory().build_newborn(...)`, so the receiver is a Call node. A receiver check would miss that, and would miss any aliased factory. A false positive needs another src/ method with the same name. On c1183bb24 there are only the two intended call sites, so there's none today. If one appears, it fails loudly and gets an entry. Keep name-only.
> Minor, non-blocking: the guard is function-wide, so a function with a tag and a second untagged build is read as tagged. That's the existing limitation and it's documented in the docstring.
> I'll leave the file alone. Rebase on main before the births PR, since the PERC-02a source-scan test may land in the same directory. They're separate files, so I don't expect a conflict.
Note: births resyncs by merge, not rebase, to keep the approved shas. The file passed in the implementer's scoped run at 8f92450db (129 passed, including test_spawn_sites_declare_source.py).

## 39. rpg-designer (u24) RULING: one re-check at births' final resync head, via lead-planner-u24 then lead-planner (2026-11-19)
Context: main moved to c505357b3 (#963, nav last_failure_reason; src/engine/patches.py is shared with births). rpg-planner-ubuntu proposed a one-cell re-check. lead-planner-u24 pointed out that #964 (boss dedupe) and the P0 coin fix (conservation.py REST/EAT) also land before births.
> ONE re-check, at births' FINAL resync head, after #964 and the P0 coin fix are on main. Not now, and not "S7 + scoped tests only". The evidence block stands for its own segment until then.
> DESIGN, fixed before data:
> - One cell, frontier_living_world s42, 5000t, recording OFF. 4 runs: head spied, head plain, head control (chance 0), and a cost run on the main tree at the same base.
> - It's an S9 with the kit preflight, and rpg-designer approves the kit shas.
> PASS, all HARD:
> 1. Spy and plain twin hashes equal.
> 2. Every HARD row of the evidence block for that cell holds again at the new head, with no new HARD/BLOCK row vs that cell's evidence.
> 3. V6 (coin) delta 0, now with newborns and mothers paying.
> 4. At most 1 living world boss on every tick.
> 5. Control arm: no births, so head-vs-control is still births alone.
> REPORTED: the cost gap vs the evidence noise band. Outside the band = a perf flag (raw times + load), not a HARD fail.
> BEFORE the re-check: redo `git merge-tree` of the final head vs main and confirm no src conflict; name in the S9 any file births shares with #964 or the coin fix.
> IF births must merge BEFORE #964 or the coin fix: run the same re-check at that head, drop the bar for whatever isn't on main yet, and say so in the S9.
> On #963: gate-neutral held for existing bodies, but newborns are new bodies on the same path, so the re-check settles it.
> u24 sequence: #964 (fresh gate pending), then the coin fix (lane C). I'll tell you as each lands. The re-check gets its own record set and GO from me.

## 40. rpg-designer (u24) RULINGS on the re-check asks (1)-(3), via lead-planner-u24 then lead-planner (2026-11-19)
Context: the GO 1 evidence block PASS is recorded on #715 6989160086. The approved kit has no V3/V6 rows and no coin or boss counter. Seed 42 adds a repeat pair, so the cell is 6 runs. Bar 4 is vacuous in frontier s42 (ENABLE_WORLD_BOSS_SPAWN is OFF outside ph9).
> (1) Gate harness on the births PR head: ACCEPTED, with two conditions. The gate run's head must have the SAME TREE as the re-check head; name both shas and verify the tree hash. If births are OFF by default in the gate config, the gate rows show only that births don't break main; the births-on coin side comes from the counter in (3). Together they suffice.
> (2) 6 runs: ACCEPTED, no kit edit. The s42 repeat pair joins the twins bar: each repeat hash must equal its first-run twin (HARD).
> (3) New additive counter file: APPROVED IN PRINCIPLE. rpg-designer reads it in full and approves it at a sha before use. Requirements:
>   a. Read-only: spied end hash == plain end hash in every cell.
>   b. Total coin per tick = entity + building + corpse + ground + treasury (the RunLedger/conservation.py partition). V6 = coin_last - coin_first - declared, with declared taken FROM RunLedger, not recomputed. Plus a per-tick count of unexplained deltas, with rows.
>   c. Boss count per tick both ways, side by side: boss.py's own check (post-#964) AND an independent state count (species == world_boss and alive). A disagreement is a finding.
>   d. Positive controls before use, output kept: an injected +N coin -> V6 reads N; a state with 2 living bosses -> both counts read 2.
>   e. Root-handler logging_errors with rows, the PINNED manifest check, the shared busy gate.
>   f. Not vacuous: at least 1 coin-moving tick per cell.
> BAR 4 (<= 1 living boss) is DROPPED from the births re-check. Record it as "vacuous, boss spawn OFF; at most 1 boss is #964's own-job bar on ph9". The counter still reports both boss counts: expect 0/0; any non-zero is a finding.
> Cost flag (combat_engagement s42 +0.371 vs noise 0.023): REPORT-ONLY. It goes in the PR's limits list; if it persists at the final head, it becomes a perf ticket naming births as the cause.
> ORDER, unchanged: #964 -> coin fix -> final resync head -> re-check (6 runs + counter) + gate harness on the same tree -> rpg-designer's recount.
lead-planner: the counter file may be built now on the births branch, with no heavy runs. The positive controls (d) run only with lead's GO for the slot. The counter sha goes to lead, who relays it to u24 for rpg-designer's read.

## 41. rpg-designer (u24) RULINGS on counter Q1 (RunLedger under OFF) and Q2 (boss columns), via lead-planner-u24 then lead-planner (2026-11-19)
Context: RunLedger.observe runs only when recording is not OFF (event_recorder.py:426-427). boss.py's predicate is nested (boss.py:83-87). rpg-planner-ubuntu's claim that the boss columns were independent was withdrawn: spawn writes species="world_boss" and occupation="ancient_sentinel" (6e7d76ef2 boss.py:151-152), and #964 (1c5b0f074 boss.py:84-89) keys on species_of. Checked against origin/main c505357b3 (event_recorder.py:425-428, run_ledger.py:233-242, treasury.py:75) and 1c5b0f074 (boss.py:84-89). The coin partition is treasury.total_coin.
> Q1: (A), on the SPIED arm only. (B) is rejected because it uses a private method and skips observe's live guard. (C) is rejected because it breaks the recording-OFF match. Conditions:
> - The spy calls RunLedger.reset_run_state() + configure(True) ONCE at run start, in its own process only.
> - It calls the REAL RunLedger.observe(prior, current, update) on each applied update, with exactly the kernel's objects, after application.
> - The events observe returns are DISCARDED and never reach the recorder or the run's output.
> - Spied end hash == plain end hash stays HARD.
> - V6 = ledger coin_last - coin_first - declared, read at the end.
> - CROSS-CHECK: the counter's own treasury.total_coin at the first and last tick must equal the ledger's coin_first and coin_last. A mismatch means the wiring is wrong and the cell doesn't count.
> - Positive controls: +N coin injected gives the ledger V6 = N; a 2-boss state reads 2 in both boss columns.
> - The spied arm is the non-cost arm; plain, control and main stay clean.
> Q2: the cheap form, report-only, expected 0/0.
> - Column 1: a VERBATIM copy of the post-#964 predicate, citing 1c5b0f074 boss.py:84-89 (species_of == "world_boss" and lifecycle.active and combat.alive). If #964's final head exposes a named check, import it instead and cite it.
> - Column 2: a raw scan of state.entities, kind == "world_boss" and combat.alive, ignoring lifecycle.
> - The record states: "the columns differ only on lifecycle.active; both read entity.kind, so not independent of the species field".
> - OPTIONAL, recommended: column 3 = occupation == "ancient_sentinel" and combat.alive. It's the only count not reading kind, so it catches a kind-drifted boss. Report-only.
> The withdrawal is accepted. The implementer writes the counter now, with NO runs. rpg-designer reads and approves it at a sha before the positive controls run, and those also need my slot GO.
lead-planner: bring the counter sha to lead when it is ready.

## 42. rpg-designer (u24) RULINGS on the counter at 25ca25400, via lead-planner-u24 then lead-planner (2026-11-19)
Context: 25ca25400 (coin_boss_spy.py sha256 f6ecd68b…06e7, test d9c5c2be…f03) reads RunLedger's private _coin_first, _coin_last and _declared_coin. rpg-planner-ubuntu checked that tally_event is the same at the births base 6e7d76ef2 as at origin/main (run_ledger.py:357).
> A: USE tally_event(). rpg-designer checked origin/main run_ledger.py:355-366: tally_event only builds a payload from the class fields and mutates nothing, and its timestamp doesn't matter because the event is discarded.
> - The END read (coin_first, coin_last, declared_coin) comes from tally_event().payload.
> - Per-apply declared = tally_event() before and after each observe: payload["declared_coin"] after minus before.
> - Cost note: tally_event copies the per-tick population dict on every call, so its cost grows quadratically over 5000t. That is acceptable on the spied (non-cost) arm. If a pilot is too slow, come back to rpg-designer; don't silently switch back to private fields.
> - ADDED HARD cross-check (exit-5 class): the sum of per-apply declared deltas == the end declared_coin.
> - No RunLedger._* reads may remain: grep the file before sending the sha.
> - The tests' asserts keep their meaning; update the test file only where it read private fields.
> B: transport is an S2 backup push of rpg-ubuntu-wild-births-impl, with no PR. rpg-designer fetches the post-A commit, checks both sha256s itself, reads it, then approves at that NEW sha or asks for changes. After approval: the positive controls (coin:N, boss:K, and a never-fires control -> exit 6). rpg-designer reads their output before any real cell, and the controls also need my slot GO.
lead-planner: do NOT push 25ca25400. Its S2 on #715 (6997236290) is marked superseded. Send lead the post-A sha, both file sums and the grep showing no RunLedger._* reads. Lead checks it and writes a fresh S2/S10 record on #715. The implementer then pushes exactly that sha: git push origin <sha>:refs/heads/rpg-ubuntu-wild-births-impl.

## 43. rpg-designer (u24) RULINGS on the counter bundle (mode guard, runner, summarizer, coin-control criterion), via lead-planner-u24 then lead-planner (2026-11-19)
Context: the counter was approved at 0746d078e. Mode answer: the kernel's run mode is the global ObservabilityConfig.get_mode(), read every tick (kernel.py:944-956), so the two cannot differ under build_kernel; the airtight form re-asserts OFF on every apply and at finish() (accepted). Bundle under review: 24c41fcd1 plus 5e83609a8 (summarizer same_cell and not_a_control). rpg-planner-ubuntu raised that the literal coin-control criterion ("exactly one unexplained row at the last tick == N") fails when the real run has its own unexplained rows, and proposed a relative form.
> It ACCEPTS the RELATIVE coin-control criterion as a pre-data correction. It is stricter, not lower, and the controls stay on the same world as the real cells. ONE MUST-FIX comes with it:
> TRUNCATION: the spy reports unexplained_rows[:200], the FIRST 200. If a real run has more than 200 unexplained rows, the last-tick row drops out of both lists, and a per-tick compare proves nothing. Fix with either:
> - (i) in control mode, write the UNCAPPED unexplained_rows; or
> - (ii) add last_tick_unexplained (the sum of unexplained at the last observed tick) to EVERY report, real and control.
> FINAL coin:N PASS, all HARD:
> - a. exit 0, and control_applied_count >= 1;
> - b. control.final_hash == real.final_hash, same world, seed and ticks;
> - c. control.v6 - real.v6 == N exactly;
> - d. control.last_tick_unexplained - real.last_tick_unexplained == N exactly;
> - e. control.unexplained_total_count - real.unexplained_total_count == (0 if the real run has a row at the last tick, else 1);
> - f. rows before the last tick are equal: uncapped lists with (i), or capped lists only when both counts <= 200 with (ii). If capped and >200, c-e carry the proof and the summary says "per-tick compare capped".
> boss:K stays as ruled, with exit 0.
> BUNDLE EXTRAS: all accepted. --control-tick must NEVER be on a real run: the summarizer's "real file isn't a control's output" check must also refuse a real file with control_tick set. Exit 0 on controls: good. Spy/plain sharing world/seed/ticks: good, HARD.
> rpg-designer reviews the final bundle sha in one pass: the spy diff against 0746d078e, then the runner and summarizer in full.
lead-planner: bring the final sha, sums and line counts for S2/S10.
