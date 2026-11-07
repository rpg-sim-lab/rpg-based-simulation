---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS
phase: open
date: 2026-10-31
tags: [cooperation, social]
---

# TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS

## Title
A pair of entities forms a group and is expelled from it about every 2 ticks. Cause: a same-tick leadership election moves the leader off the entity holding the group's contract, and the dissolution check reads the contract from the current leader. Once group ids stop repeating, each cycle leaves a retained dissolved record. Fix as ruled: a typed contract binding on the group, plus an election cadence that starts at formation.

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Found while verifying TCK-20261031-A-NEW-GROUP-ID-OVERWRITES-A-LIVE-GROUP. rpg-planner agreed this separate ticket, counts first, with rpg-designer to rule (Ruling 2, in that ticket's staging `rpg_designer_ruling_2026-10-31.md`). A retention or bound rule for dissolved records is a lifecycle rule for the designer, not for the group-id PR.

Behaviour finding, on BOTH trees: on lifecycle_full_coverage_world, seed 42, 200t, entities (37,38) form a group and are expelled about every 2 ticks (read in the event lines at t130-140; the implementer reports it from t102). Trees: 6fdfdf555 and branch rpg-ubuntu-group-id-alloc-impl. Data: /data/vboxuser/Work/groups_base/out/tr_{base,branch}.jsonl (scratch; copy what the close needs into staging).

Measured group store on that scenario: at t199, base 20 records (20 dissolved), branch 54 (53 dissolved). Branch 32 records at t158, 54 at t199, about 0.5 per tick while the churn runs. About 950 by 2000t is an extrapolation from one 200t scenario, not a measurement.

Later measurement, s42, 2000t, 3 worlds: formations go from 225 to 571, 185 to 1035 and 96 to 839 (crowded_frontier, frontier_living_world, urban_political), whole tick +5.1%, +35.6%, +14.6%, which holds the group-id PR. So the old id defect may have been suppressing this churn; that reading is untraced. The profiled runs of the group-id ticket test it.

Counts and trace, done 2026-11-01 (raw, scratch: /data/vboxuser/Work/groups_base/out6/ and out_trace/; copy what the close needs into staging). s42, 2000t, audit_mode, FULL, base 6fdfdf555 vs branch edb638b6a; all 6 hashes equal run18.
- Contract-missing dissolutions: crowded_frontier 192 to 464, frontier_living_world 141 to 831, urban_political 50 to 626. FULFILLED: 15 to 84, 26 to 156, 35 to 201. Expired: 0 in all.
- On the branch 1,916 of the 1,921 contract-missing dissolutions end a group formed the tick before. None of the 2,304 across all 6 runs is before t100.
- Trace, entities 19 and 33 on crowded_frontier, and chain `cnt_recruit_1_8_542`: the contract sits only on the source's map and never leaves it. Formation makes `entity_a` leader (`groups.py:322`) and leaves `last_leadership_check_tick` at its default 0 (`groups.py:340-347`, `state.py:735`), so from t100 the 100-tick gate (`party_lifecycle.py:48,76`) is open on the formation tick. A sociability gap of 0.2 or more elects the other member, `groups.py:165` then finds no contract on the new leader, and the group dissolves at t+1. The holder re-forms it at t+2. Same pattern on base for this pair; two chains traced.
- Superseded: the first reading that the old id defect alone suppressed the churn. Base's ghosts do reduce the number of cycles (740 of 850 extra formations on frontier_living_world involve base ghosts), but the cycle itself is older than the id fix.

## Scope
1. Done: counts and one-cycle trace, sent to rpg-designer.
2. Fix as ruled below: the typed binding, the dissolution check that reads it, the three typed reasons, the formation-tick stamp, all in this one ticket.
3. The re-measure in the ruling. Each run set needs lead-planner's go. The final hold rule also stands on top of it: non-audit at FULL, audit figure beside it, alternating 3 per tree.
4. The ruling's OPEN item: re-count the FULFILLED dissolutions and trace one, for the designer to rule before the close.
5. Divergence entry covering the id fix plus the binding (rewrite of 2.146, class Bug Fix), and parity entries.

Batching (rpg-designer): the group-id fix does not land alone. It lands with this fix, in the same batch, with this fix first or together. Designer's lean: a group that forms should not dissolve without a typed end reason that has changed since it formed; re-forming identical membership on unchanged conditions is the defect.

## Out of Scope
- Group id allocation, which stays with TCK-20261031-A-NEW-GROUP-ID-OVERWRITES-A-LIVE-GROUP.
- Why base keeps an overwritten record one tick longer (rpg-planner: base's store is the corrupted one).
- The no-partner blocker growth: TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK.
- Duplicate recruit contracts per pair: TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.

## Acceptance Criteria
1. Counts and the one-cycle trace are in investigation.md, each with the run, seed and commit.
2. rpg-designer's ruling is recorded word for word before implementation (below).
3. `GroupRecord` has the typed binding, set once at formation, one writer, omitted from the canonical dict when None. The dissolution check reads the contract from the binding's holder, never the current leader, with the three typed reasons.
4. The GroupRecord built at formation stamps `last_leadership_check_tick` with the formation tick.
5. Tests on the real code, not the replica: each of the ruling's TESTS items. Including, as positive control, that the same election on the unfixed lookup dissolves.
6. The re-measure's report is complete and its STOP rule is honoured.
7. The designer has ruled on the FULFILLED re-count before the close.
8. The hold rule (Ruling 2's test: total tick time up more than 5% in any of the three worlds, or the store passing 2000 records by 2000t) is judged on the final non-audit measurement. Divergence and parity entries are in.

## Related Tickets
- TCK-20261031-A-NEW-GROUP-ID-OVERWRITES-A-LIVE-GROUP (found here; may be held on this ticket)
- TCK-20260913-GROUP-DISSOLUTION-OUTCOME-NOT-CAPTURED (retains dissolved records)
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK and TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE (found here)

## Related Docs
- docs/parity_ledger/social_narrative.yaml

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/systems/world_systems/groups.py
- src/engine/pipeline_phases/groups.py
- src/systems/social_systems/party_lifecycle.py
- src/core/state.py (GroupRecord)
- src/domains/cooperation/phase.py

## Assumptions / Open Questions
- Priority raised to P1 by rpg-planner: this blocks the s42 re-anchor chain. Owner's go: #715 6552476734, dispatch per the ruling, one batch with the id fix. Heavy runs need lead-planner's go; push and merge are separate.
- PR note, from rpg-planner (u24, relayed by lead-planner): groups that now last feed REGROUP targets, which ties to F3's lodger suppression and to N14. If the churn fix lands before N14-on-F3, the N14 base should sit at or after it, or the order must be disclosed.
- Size of the behaviour change is not known until the re-measure: groups now last, so hashes and timing move.
- Whether BINDING_CONTRACT_NOT_ACTIVE should stay as ruled for FULFILLED is open (see the ruling).

### rpg-designer's ruling, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"SHAPE A, as a typed binding on the group, with the formation-tick stamp folded in. B and C are REJECTED.
RULE: what keeps a contract-formed group together is the contract that formed it, held by the entity that holds it. A leadership change does not change that binding. A group is dissolved for its contract only when the binding contract is no longer ACTIVE (fulfilled, expired or removed), or when its holder has left the group or died. Each of these is a typed dissolution reason.
SHAPE:
1. A typed binding on GroupRecord, e.g. bound_by: Optional[ContractBinding(holder_id, contract_id)].
- It is set once at formation (the groups.py:322 path), from the contract the formation scan used.
- It has one writer (formation) and is cleared only with the group.
- It is omitted from the canonical dict when None, so groups not formed by a contract are unchanged.
2. The dissolution check (groups.py:159-166) reads bound_by.contract_id from bound_by.holder_id's contracts, never from the current leader's.
- Typed reasons: BINDING_CONTRACT_NOT_ACTIVE (with the status), BINDING_CONTRACT_MISSING (with the holder present) and BINDING_HOLDER_LEFT.
- The 'not-found = invalid' path stays for MISSING, which is now a real removal.
3. FOLD IN: the GroupRecord built at formation stamps last_leadership_check_tick = the formation tick (groups.py:340-347).
- A default of 0 that opens the election on the formation tick is a hidden default and arbitrary leader flipping. The cadence starts at formation.
- Both changes go in ONE ticket, as one defect chain.
WHY NOT B: an election would become a contract writer, and a recruit contract with source 19 would sit on 33. That misstates who recruited whom.
WHY NOT C: it changes the leadership law to fix a lookup.
A matches both laws in force: one state basis, and no dissolution without a changed typed reason.
TESTS, on the real code, not the replica:
- An election that moves the leader off the holder does not dissolve a bound group.
- Each of the 3 typed reasons dissolves.
- A group formed at tick t holds no election before t+100.
- bound_by round-trips and is omitted when None.
- Groups not formed by a contract are byte-identical.
- The 19/33 chain on crowded s42: the group formed at about t100 lasts until its contract ends.
RE-MEASURE: groups now last, so hashes and timing move. Run the paired 15 runs (3 worlds x s42-46, base 6fdfdf555) with the id fix AND the churn fix together.
- STOP on any per-world rise in deaths by cause, with victim ids and first diff.
- Report:
- group lifetime p50/p90;
- formations, and dissolutions by typed reason;
- re-formations by the same members within 10 and 50 ticks (expect about 0 for this chain kind);
- overwrites and ghosts (still 0);
- frontier tick time against the 35.6% rise.
OPEN, after the fix (the designer rules from the counts, before the close, not before the fix): re-count the FULFILLED dissolutions (84/156/201) and trace one. Does a fulfilled recruit contract ending its group match the fiction, or is 'recruitment fulfilled' the moment the group should become permanent? This may move the rule for BINDING_CONTRACT_NOT_ACTIVE.
FINDINGS to file (counts first, not in this ticket):
- block_no_partner_<id>_<tick> is one new blocker per tick per entity, grouped or not. That looks like a blocker that is re-created and never deduplicated, and it likely explains the per-living blocker growth. Lean P2: TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK.
- About 12 ACTIVE recruit contracts are held at once for the pair 19->33: duplicate contract creation per pair. Count the active recruit contracts per pair across the runs; P2 if material.
Then the owner go via you. The 2.146 rewrite covers the id fix plus the binding (class Bug Fix; the planner numbers it)."

lead-planner's note, same message: the final hold rule (non-audit at FULL, audit figure beside it, alternating 3 per tree) still stands on top of the re-measure. Each run set needs its go. No code until it relays the owner's yes.

### rpg-designer's ruling in advance for the re-measure, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"RE-FORMATIONS: split the re-forms by the same members at 10 and 50 ticks by binding contract.
- SAME contract_id as the dissolved group: true churn, GATED at about 0.
- DIFFERENT contract (the pair's next ACTIVE duplicate, e.g. _39 then _54): reported, NOT gated, and attributed to TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.
- The duplicates stay OUT of this batch unless a death STOP's first diff traces to a duplicate-driven re-form.
NO REBINDING: a group whose binding contract ends does not quietly rebind to the pair's next ACTIVE contract. That would hide the duplicate defect. The duplicates ticket fixes the source.
Note 1 (12 contracts at t100, before the first churn) goes into the duplicates ticket's counts as it stands."

### rpg-designer on the churn plan at 8f0a5dd74, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"Q1 = A, Q2 = A. The three defaults are accepted, each with one tightening, and the dirty-set risk gets a law in advance.
Q1, A: keep GroupRecord.contract_id as the one stored id and add contract_holder_id. ContractBinding was only an 'e.g.'; the rule is one copy of one fact.
- contract_holder_id is omitted from the canonical dict when None, so squads and unbound groups stay byte-identical.
- The fingerprint includes it for bound groups; their hashes move anyway.
Q2, A: every end of a bound group carries a typed reason: the 3 contract reasons plus LEADER_LOST, MEMBERS_BELOW_TWO and DEFECTION.
- It is an ENUM on the typed dissolution record or event, never a string. Unbound groups stay None.
- FIXED PRECEDENCE when several apply on one tick, one reason per dissolution: BINDING_HOLDER_LEFT > BINDING_CONTRACT_MISSING > BINDING_CONTRACT_NOT_ACTIVE > LEADER_LOST > DEFECTION > MEMBERS_BELOW_TWO.
- The cause outranks the consequence: a pair whose holder dies is HOLDER_LEFT, not MEMBERS_BELOW_TWO.
- Test one tick with several reasons.
DEFAULTS:
- The holder is the leader and dies -> BINDING_HOLDER_LEFT. Accepted; it follows from the precedence.
- A non-holder leader dies -> dissolves as today (SOC-176), reason LEADER_LOST. Accepted.
- No legacy fallback: accepted, but make it EXPLICIT. A GroupRecord with contract_id set and contract_holder_id None is INVALID at construction or validation (a typed error), not silently unbound. Tests build with a holder.
DIRTY-SET RISK, law in advance: a bound group dissolves ON THE TICK its binding contract stops being ACTIVE. Its validity must not depend on whether the group happens to be dirty or on a full-scan tick.
- The implementer's count comes first: live bound groups whose contract has ended, with the lag in ticks.
- If the count is above 0, the fix is IN THIS TICKET, since the binding is what makes the gap reachable. Lean: an expiry is known ahead of time, so a bound group is relevant on the tick its contract's expiry falls due, and a contract status write marks its bound group dirty. Deterministic, with no full scan.
- Re-measure gate: lag = 0.
- If the count is 0 only because the full-scan cadence happens to cover it, that is still a FINDING: send it to the designer with the cadence. A lag hidden by cadence is not a lag of 0 by law."

lead-planner's note, same message: "invalid at construction" means loading an old save or checkpoint with a contract_id and no holder would raise. The load path needs handling, or that's a question back to the designer; don't choose silently.

### rpg-designer on checkpoint restore, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"OPTION A, under one rule that answers both questions. Seed the counter, and refuse a missing holder on a bound group.
RULE: restore may fill a field missing from an older checkpoint ONLY when its value is a pure function of the loaded state that a ruling already defines. Otherwise it refuses with a typed error. It never guesses. It is ONE post-unpickle step in ScenarioCheckpointer's restore (the single authoritative restore path), with no scattered fixups.
APPLIED:
1. next_group_id: SEED it. Addition 4 already defines it as max(10000, the highest non-squad id + 1) from the loaded groups. That is derivation, not a second writer.
2. contract_holder_id on an UNBOUND group (contract_id None): set it to None, the only valid value. NOTE: a slotted record unpickled from an old checkpoint lacks the slot entirely, so without this step EVERY group raises AttributeError, not only bound ones. Test it.
3. contract_holder_id on a BOUND group (contract_id set): REFUSE with a typed error that names the group and says the checkpoint predates the group-contract binding. B's guess from the contract's source fails when the contract is gone, and it adds a second writer. That checkpoint stops being restorable, which is accepted since there are no checkpoint files in git or data/.
TESTS: an old-shape pickle with
- an unbound group: restores, holder None, counter seeded;
- a bound group: raises the typed error;
- a current-shape round-trip: byte-equal.
GENERAL FIX: agreed. A checkpoint-format version in the header, refusing an unknown or older version BEFORE unpickling, is its own ticket, P2, filed by rpg-planner-ubuntu. Any field added to a slotted state record has this hazard today. F3's lodged_in and beds on the u24 rpg side are one case; the designer is telling rpg-planner."

rpg-designer's addendum, same ruling (same relay). Word for word:

"Restore SEEDS next_group_id by calling the existing seeded_next_group_id from the one post-unpickle step. That's the same derivation __post_init__ uses, so there is one definition and no second writer. Restore REJECTS a bound group with no holder (typed error) and sets None on unbound groups. Add a test: an old-shape pickle with the counter slot missing restores with the seeded value, and groups.py:38 and apply.py:350 read it without error."

### rpg-designer on the two corrections, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"1. CHECKPOINT FORMAT: raise TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION to P1. A silently shifted slot is worse than a crash: it corrupts state with no signal and breaks replay. 'Append new fields last' is a convention nobody enforces.
Shape lean (the planner refines):
- The header carries a schema fingerprint: the ordered field names of every slotted state record.
- Restore accepts an exact match.
- It also accepts a mismatch whose ONLY difference is fields appended at the end that FIELD_RULES names. Those are filled by the derive-or-refuse rule.
- Any other difference (an insert, reorder, rename or removal) refuses with a typed error BEFORE any value is used.
- A checkpoint with no header (today's) is treated as the pre-fingerprint schema only if its shape matches; otherwise it is refused.
- The rule stands with one precondition made explicit: 'a pure function of the loaded state' applies only once positional integrity is proven.
- It does NOT block F3 or the churn fix: both append last and test it. It should land soon after the second of them, and its FIELD_RULES rows reuse checkpoint_fields.py.
- If the fingerprint guard belongs in tests/architecture, testing-planner owns that file and gets the ask from the ticket's planner.
2. EXPIRY / FULFILLED: noted. A time expiry writes FULFILLED, so a status write marking the bound group dirty covers it. The lag = 0 gate stays across the 15 runs.
The designer's OPEN item is provisionally CLOSED, as intended:
- A recruit contract is a TERM. ACTIVE reaching expiry_tick -> FULFILLED means the term was served, and the group it bound ends with BINDING_CONTRACT_NOT_ACTIVE(FULFILLED).
- Renewal is a new contract, never a quiet rebind.
- Confirm from the record in the re-measure, not a new trace: for every FULFILLED dissolution of a bound group, the dissolution tick equals the contract's expiry tick (lag 0).
- Any FULFILLED end BEFORE expiry is a non-time fulfilment: count those and trace one to the designer.
- Renewal vs leak for the per-pair duplicates (_54 to _74) stays with TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.
Ubuntu status (pin regenerated last, a STOP if anything moves before t100, helper extraction in its own hash-identical commit, no ratchet raise): no objection."

### rpg-designer on the re-measure STOP, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"BASE: c9b9a50f4 is ACCEPTED (a STOP must not charge #803 to this fix). rpg-planner confirms #803 is behaviour-neutral. F3 and retention measure on 6fdfdf555; whichever of them lands second re-measures on top of the other.
Q1: PER WORLD. That is the designer's rule as written, not option B changing it: a rise in deaths by cause per world, across its 5 seeds. A per-pair check is the driver's choice, not the designer's STOP. One pair in diverged trajectories (total -1, HAZARD +2) can't separate cause from chaos.
- Run the remaining 14 pairs.
- Report per-pair rises with victim ids and the first death diff, WITHOUT stopping on them.
- The STOP is judged per world, on HAZARD, COMBAT and DEFEAT separately.
Q2: HOLD THE TRACE until the 15 runs show whether a world STOP fires.
- If one fires, the trace goes as you approved: the first state diff, and for each extra victim of that cause, grouped at entry or not, and whether the group is a duplicate-driven re-form.
- If none fires, no trace. Report the s42 HAZARD victims 3/11/5 (earlier on the branch) per-pair for the record.
Q3: B. At formation the scan binds the ACTIVE contract with the LATEST expiry_tick, with ties broken by the lowest contract id.
- Binding a contract about to expire when a longer one exists produces 1-tick groups, which is churn in effect.
- The fiction: a pair joins on the term with the most time left.
- Formation only, no rebinding, deterministic. The duplicates stay visible: count ACTIVE recruit contracts per pair (67 is the headline for that ticket).
- C stays out: the source fix belongs to TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE, counted after this fix.
- Test: with two ACTIVE contracts for a pair, the group binds the later-expiring one and lasts until its expiry.
FACT 2: 'ON THE TICK' must not depend on phase scheduling.
- Use ONE shared predicate from the contracts module, e.g. contract_is_live(contract, tick) = ACTIVE and tick < expiry_tick. The groups check uses it, so a bound group whose contract is due ends ON its expiry tick even if the contracts phase skipped.
- The reason is BINDING_CONTRACT_NOT_ACTIVE(FULFILLED), the status an ACTIVE contract takes at expiry via resolve_expirations. Never EXPIRED: EXPIRED is for OFFERED and COUNTERED only.
- The _binding_end backstop reduces to that predicate. The backstop and lag gate stay at 0, and the contracts phase still writes the status when it next runs.
- Test: a contracts-phase skip on the expiry tick still dissolves on that tick with FULFILLED.
FACT 3: HOLDER_LEFT. A non-holder leader's group whose holder drifts away ends because its holder left; the size rule firing the same tick is the consequence. The 15 runs report the count.
THEN: the FINAL tree (latest-expiry pick plus contract_is_live) gets all 15 pairs vs c9b9a50f4. Gates:
- per-world deaths by cause;
- same-contract re-forms about 0;
- lag 0;
- overwrites and ghosts 0;
- group lifetime p50/p90 reported (the designer expects p50 well above 1);
- frontier tick time against the 35.6% rise."

lead-planner's decision, same message: skip the 14 interim pairs on the current tree; make Q3, Fact 2 and Fact 3 first, then run all 15 on the final tree, stopping per world as ruled. "Rise" is to be defined before the runs and sent to it. Each run set needs its go when src is final.

### rpg-designer's world STOP bar, set before the data, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"For each (world, cause) among HAZARD, COMBAT and DEFEAT, against the same seeds on base:
TIER 1, BLOCKING STOP: the fix's total for that cause across the 5 seeds rises by >= max(2, ceil(10% of base's total)) AND rises in >= 3 of the 5 seeds. This stops, and the trace goes as approved.
TIER 2, VICTIM REVIEW (any rise above 0 that misses tier 1): no stop by itself. Each extra victim of that cause gets its first state diff and death path, reported against one test: does the path pass through this fix's mechanism?
- Here that means the victim was in a group formed or dissolved under the new binding, or in a re-form within 50 ticks of its death (same contract or a duplicate).
- ANY victim that passes through the mechanism -> STOP, sent to the designer with the chain.
- If none do, it's divergence, reported.
REPORTED ONLY:
- a rise in a world's all-cause total with no cause in either tier;
- every per-pair rise, with victim ids.
WHY: across 9 comparisons, chance alone moves +1s. A mechanism-traced death counts whatever the size; a chaos-sized rise with no mechanism doesn't. This matches F3's subject 17 (+1, traced, divergence) and the retention exemption (first diffs at cap-exempt adoptions, which is a mechanism, so it was dropped).
It applies to this batch, and the designer uses the same bar for the rpg lanes from now on."

rpg-designer's correction, same relay: "do NOT run the 14 parked pairs on 9e3b07c22. The Q3 pick and Fact 2 change the tree, so run ALL 15 pairs ONCE on the final tree vs c9b9a50f4, with the gates as listed."

lead-planner's note, same message: "extra victim" is fixed per world before the runs: the victims present on the branch and absent on base for that cause, per seed. Tier 2's traces need instrumented runs; list them in the go ask. My draft definition of a rise is dropped.

### rpg-designer on the first-pair trace, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"1. NOT A NEW TICKET: the INTERCEPTING chase along y=40 into terrain draining 20 hp/tick, with no retreat, looks like TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER. The designer ruled that in the N14 s44 analysis: there is no engagement exemption from hazard avoidance (in s44, followers adopted scout 16's target and walked into bandit_road, hazard 2.0).
- Check whether the INTERCEPTING writer (tactical.py:612) is inside that ticket's scope. If its path ignores hazard, it's the same law: a chase is a move, and it avoids hazard like any move.
- Attach entities 3, 11 and 5 there as evidence, and widen the scope if it named only bracketing moves.
- File separately ONLY if the path does respect hazard and the drain comes from something else.
2. MECHANISM TEST, sharpened (the same for every lane): 'passes through the fix's mechanism' = a CAUSAL step in the death chain is behaviour the fix changed. Being in a group, or a diverged world, is NOT enough.
- Churn fix, entity 3 (leader and holder on a fresh contract): did the INTERCEPTING chase come from group engagement (a group target, a follower adopting the leader's target, or similar)? If yes, the fix's longer-lived groups feed a known defect.
- 11 and 5 (ungrouped) FAIL the test as described.
3. AN EXPOSED OLD DEFECT: if the final 15 show a tier-1 HAZARD STOP whose victims share this path, the fix isn't wrong. The older defect then ranks first: the hazard ticket moves AHEAD of the landing (like the id fix landing with the churn fix). It is NOT waived as divergence. Below tier 1, it's tier-2 divergence, reported, with the victims attached to the hazard ticket.
4. FIRST DIFFS: the t176 movement diff is base's overwrite of live group 10021 being removed. That's the id fix doing its job; no action."

### rpg-designer's final Tier 2 wording, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"TIER 2 TEST (final wording): a victim passes the mechanism test ONLY if, within the lane's window before death, a CAUSAL step of its death path is behaviour the fix changed. For the churn fix:
- it was following a group objective of a group formed or dissolved under the new binding; OR
- that group's dissolution or re-form changed its goal or its location.
Merely being grouped, or a diverged world, does NOT pass.
WINDOWS, named in each lane's brief: churn 50t; F3 and retention 200t.
OUTCOMES, three, never two:
- PASS -> STOP, sent to the designer with the chain.
- FAIL -> divergence, reported.
- NOT SHOWN (the trace can't establish the chain either way) -> to the designer with the rows. Neither a pass nor divergence; the designer rules each case.
On the s42 examples: 11 (ungrouped, 29t after its term ended, on a chase) FAILS unless the dissolution changed its goal into that chase. 3 FAILS unless the chase came from its group's objective. The trace states which.
LAG: accepted. The final set records the true expiry tick on each dissolution, with a positive control, and any lag above 0 is a gate failure. The 11 late-by-1-7 cases aren't re-run; contract_is_live should take them to 0."

lead-planner's note, same message: rpg-planner (u24) takes the widening of TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER. Its go is given for the final tree once src is final and reviewed, with the SHA told to it at start.

### rpg-designer on the relevance fix, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"RULES the relevance fix NOW, in this ticket. The positive control proves the gap by construction, so the fix is needed whatever the 15 runs show.
FIX: a bound group is RELEVANT to the groups phase on the tick its binding contract becomes due, using the same due test as contract_is_live and resolve_expirations, regardless of the dirty set and of whether the contracts phase ran.
- Derived from state: the bound groups whose holder's contract is due this tick, by an index or by a scan over bound groups only.
- No new durable field, unless an index is needed for cost. In that case the index is typed, rebuilt on restore, and listed in FIELD_RULES.
- Tests:
- the implementer's positive control (due, outside the dirty set, contracts phase skipped) now dissolves ON that tick with FULFILLED;
- an unbound or not-due group is NOT added to the relevant set.
THE RUNNING BATCH: let it FINISH. Deaths, lifetimes and re-forms on fc22ae71f stay valid evidence. Also report the count of (bound group due, contracts phase skipped, group not dirty) tick-instances; your 'lag 0 with skipped phases' report nearly gives this already.
- Count 0 in all 15: the fix can't change those runs. Prove it with 3 runs byte-equal to fc22ae71f (one per world), and close on the batch.
- Count above 0: re-run ONLY the affected pairs on the fixed tree, and judge the lag gate there.
- Your added stop (lag above 0 -> stop at the end of that pair, to the designer) stays for the current batch.
READINGS ACCEPTED:
- expiry -1 (no expiry) ranks latest;
- 'qualified partner' as defined;
- formation refuses a DUE contract (no born-dead groups);
- resolve_expirations on the shared due test, with no behaviour change.
(Victim reads, also relayed: the designer has entity 3 as NOT SHOWN via the shared-target bonus; if that path recurs on the final tree, the trace must answer it.)"

lead-planner's note, same message: the fix may be coded while the batch runs, on a separate tree from the runs; short test runs may overlap. The 3 byte-equal or re-run sets have its go when the list is sent.

### rpg-designer's correction on hazard deaths, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Replaces the hazard part (items 1 and 3) of its ruling on the first-pair trace. Word for word:

"The designer said a chase 'avoids hazard like any move', and that ENGAGE-BRACKETING meant 'no engagement exemption from hazard avoidance'. That was WRONG: NO move avoids hazard.
- v1 disclosure H1 (docs/plans/systemic_world/v1_disclosure.md): 'Subjects do not leave or avoid a draining regional hazard'. Routes weigh terrain cost only (2.128).
- H1 is owed to the owner after v1, and the ENGAGE-BRACKETING ticket is tied to it (row N3).
- So these deaths are not a lane defect that a lane can rank ahead. They're a disclosed world gap that needs an OWNER decision.
REVISED DECISION RULE for hazard deaths, any lane:
1. A victim whose death path is a walk into a draining hazard with no avoidance is H1 EXPOSURE. Tier 2 then asks only whether the fix's change is a causal step that put it on that walk within the window (a group objective, a dissolution, a leave, a retreat, ...). The hazard itself is never the fix's mechanism.
2. A tier-1 HAZARD rise whose extra victims are H1 exposure FED by the fix's causal step becomes an OWNER ROW via the leads: (a) bring H1 (hazard avoidance, or at least leaving a draining hazard) forward before the landing, or (b) land the fix with the rise disclosed against H1. The designer's lean comes with the numbers; the lane doesn't decide.
3. H1 exposure NOT fed by the fix FAILS Tier 2: divergence.
VICTIMS FILE (old tree, nothing runs for it):
- Entity 3: NOT SHOWN (shared_target 34 until t402, with the target_score bonus). If it recurs as an extra victim on the final tree, the trace must answer whether the group's shared-target bonus picked 34.
- Entity 5: NOT SHOWN (left its group the tick before; writer not shown).
- Entity 11: FAILS (ungrouped INTERCEPTING; H1 exposure).
- Entity 32 on base: a panic retreat into the hazard, also H1, on base."

### rpg-designer on Tier 2's scope and crowded_frontier, 2026-11-01 (u24; relayed by lead-planner-u24 and lead-planner). Word for word:

"A, with the exception, as both of you prefer.
- Tier 2 applies to a (world, cause) whose 5-seed TOTAL rose above 0 and missed tier 1.
- A per-seed rise inside a world total that did NOT rise is reported only (the 'per-pair rises reported' line), with victim ids. The implementer's per-seed reading is corrected.
CROWDED: no STOP and no Tier 2 (HAZARD 22->21, COMBAT 89->86, DEFEAT 48->40, all causes 159->147). The gates hold.
EXCEPTION, NOT GATING: trace the crowded s42 HAZARD cluster (2 at t417; 6, 5, 1, 7 and 13 at t444-453) if a trace pair is left after the other worlds. It is H1 evidence, not a STOP test.
- The question: did the group objective (a shared target or bracketing), or a group ending, put them on the walk (the N3 shape)?
- If yes, it goes to ENGAGE-BRACKETING and to the H1 owner row, as the mechanism H1's first step must cover.
- Report the outcome as PASS, FAIL or NOT SHOWN, for the record.
Noted:
- s45 audit tick +27% (single run): report it in the frontier tick-time line; not gating on single runs.
- The byte-equal runs remain the proof for the relevance fix."

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary

### rpg-designer's ack on the 15 paired runs (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

1. URBAN Tier 2 (6, 16, 17 on s42; 14 on s44), standing reading:
- FED needs a CAUSAL step, within 50t of death, where the churn fix's changed behaviour selects the victim's walk or target: a group objective or shared target of a group formed under the new binding, or a goal or location change from its dissolution or re-form.
- Fight participation shifted by longer-lived groups is trajectory (NOT FED).
- Outcomes: PASS -> STOP to the designer; FAIL -> divergence; NOT SHOWN -> rows to the designer.
2. H1 CLUSTERS: entities 5, 1, 7 and 13 appear in both crowded s42 and frontier s43. Ids are spawn order, so these are DIFFERENT entities with the same spawn slot.
- Record each one's spawn role (starting party or faction slot), and whether the two clusters are the same contract kind and group shape.
- A spawn-slot pattern would mean a starting-group configuration walks into hazard on its first long-lived group, which is useful for H1's first step.
3. LAG: the independent check (all 741 FULFILLED ends 101-109 ticks after the contract's id tick, none early) stands alongside the _binding_end instrument. The 3 byte-equal runs plus the positive-control test carry the dirty-set law. No further proof is needed.

### rpg-designer on Tier 2 close and the hazard window (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

The churn Tier 2 is CLOSED as divergence. Urban s42 16, 6 and 17 FAIL, and s44 14 is not an extra. The relevance fix is proven byte-equal. Nothing gates the churn landing on the designer's side beyond the final non-audit measurement.
After that, the close/push ask carries: the 2.146 rewrite (the id fix plus the binding); the disclosures: the duplicates ticket for different-contract re-forms, the lag instrument caveat, single-run audit timing, and the H1 clusters.
HAZARD / WINDOW: no fresh probe now, and the window stays at 50t. The NOT SHOWN cases (crowded 1, 6, 7; frontier 1, 7) are recorded as H1 evidence as they stand and don't gate. What they show, enough for H1's design: novice workers in recruit pairs follow a group's shared target into a chase that ends beside a draining hazard. The last leg is their own pick, and nothing on the way weighs hazard.
A read (not measured) finding goes to ENGAGE-BRACKETING (rpg-planner u24 owns it): target_score ranks group_bias directly after adjacency (tactical.py:428). That ticket's counts-first step takes the target_score probe at the pick tick when it's scheduled. The designer is adding both to the H1 owner-row draft.

### rpg-planner on the final measurement's method (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

(d) is the deterministic way to meet the rule's intent, the cost of normal computation at FULL with no audit-only work. Conditions:
1. Installed by the wrapper ONLY, on PROD_SMALL, with no src change on either tree. Both arms (base c9b9a50f4 and the fix) use the same wrapper and pin.
2. Before any arm runs: one smoke run per world AND per tree must show mode FULL on EVERY tick. Any non-FULL tick is a STOP to rpg-planner.
3. The report calls it 'non-audit, pinned FULL (PinnedNormalGovernor)', never plain 'non-audit'. It discloses that production on this host isn't measured, and cites the smoke rows (frontier s42 600t: FULL 66 / MINIMAL 281 / OFF 253) as the only evidence on that.
4. The hash comparison with the audit runs is informational only, not a gate. Any mismatch goes to rpg-planner before anyone reads anything into it.
5. Run18's +35.6% (audit, 6fdfdf555 vs edb638b6a) is NOT compared with this result: a different mode and base, stated in the report.
6. Heavy slot: on ubuntu, no u24 slot is needed.

lead-planner's terms, same message: go stands on those terms, including the smokes: 3 worlds x 2 trees first, short. Then the 18. Message lead when the 18 actually start, after the smokes have passed. Other terms unchanged, stop at 90 min.

### rpg-planner adds a smoke check (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

No objection to rpg-planner-ubuntu's (d) picks, including the default ConcurrentExecutionAdapter. The hold rule doesn't assume the sequential executor; it assumes both arms run the same setup, so keeping the audit runs' executor is the better match.
One cheap check is added, since the helper's docstring says 'Pair it with LocalSequentialExecutor' without giving a reason:
- In the smoke step, run ONE world TWICE on the same tree with the concurrent adapter and the pin. The final hashes must be IDENTICAL. If they aren't, it's a STOP to rpg-planner before any arm runs, because the concurrent path would be bringing host timing back in.
- The report names the executor next to 'pinned FULL'.
The other picks are fine: inject governor= from the wrapper, NORMAL maps to FULL with policy recorded per tick, and the zeroed signals are disclosed under condition 3.

### rpg-planner on the final measurement's outcome (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

1. Crowded persistence -10.9 ms is NOT a hold. The rule guards cost the fix ADDS: a resolved rise in a total or in a phase beyond its bar. A resolved fall never fires, named phase or not, so rpg-planner-ubuntu's reading is right and the implementer's 'fired' is wrong. Two conditions:
- The hashes are identical, so state is identical, but the report should still say WHY persistence fell. Most likely fewer group/contract records to persist after the churn fix; the store figures move the other way, so name it. The work count below should show it. If no one can explain it: 'resolved fall, cause not shown', not a gain.
- It is NOT offered as a speed claim in the PR.
2. Overall: NO HOLD FIRES, with frontier UNRESOLVED. That is not a pass, and the push ask WAITS for the pending count.
- Totals: crowded is a resolved fall; urban +2.3% is within spread; frontier +9.7% median is UNRESOLVED (overlap 1.7 s, resting on one base rep; the fix was slower in 3/3 pairs). Phases: largest +3.31 ms vs a 6.72 ms bar, under. Store: at most 110 of 2000, within.
- REQUIRED before the push ask: the deterministic work count, base vs fix per world, summed over 2000t (records sorted and walked per tick by groups and by cooperation), plus the groups phase's own row. The 6 runs on ubuntu are fine.
- How the count decides the frontier line:
(i) Frontier's count RISES, attributable to the fix's shape (the ContractBinding holder lookup or contract_is_live walks). Disclose 'frontier: expected real cost rise, estimated <median>% (UNRESOLVED by timing), from <N> extra records walked per tick', and cite the groups phase row. Not a hold, UNLESS that phase row is itself a resolved rise beyond its bar, which is a STOP to rpg-planner.
(ii) The count is FLAT or LOWER on frontier. Disclose 'frontier +9.7% median UNRESOLVED; no extra work counted; timing spread (one base rep)'. Not a hold.
(iii) The count rises by more than about 2x what the timing rise suggests, OR rises in a world where timing didn't move: STOP to rpg-planner before the push ask.
- The disclosure keeps: non-audit pinned FULL with ConcurrentExecutionAdapter; production on this host not measured (smoke row only); no comparison with +35.6%; the audit figures from different single runs as context only.
The push ask goes once the count is in and sorted into (i) or (ii). (iii) comes back through me to rpg-planner first.

lead-planner's note, same message: fix (iii)'s "about 2x" before reading the count, in plain numbers, so the sort isn't chosen after seeing it; send lead the reading. A count rising in urban or crowded also reaches (iii) as written.

### rpg-planner fixes the (iii) thresholds and the frontier wording (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

The (iii) thresholds are FIXED NOW, before any count is seen.
A (frontier): CONFIRMED as written. The time-equivalent is right; rpg-planner did not mean a plain 19.4% on the count. It fires if R x T > 52.2 s (R > 4.66), with T = 11.2 s from base rep 1.
B (crowded/urban): CHANGED, because 1% would fire on the fix's intended effect.
- It fires per world and per phase alone (C_g and C_c separately) if C_fix / C_base > 2 x that world's STORE RATIO.
- Store ratios: crowded 45/19 = 2.37, urban 79/19 = 4.16, so it fires above 4.74x and 8.32x base.
- Frontier ALSO gets the same per-phase check (110/28 = 3.93, fires above 7.86x), alongside A.
- Rationale: the work should scale roughly with the live records the fix keeps, and more than twice that is the 'work far beyond what the design explains' case that (iii) exists for.
- A rise at or below the bar is NOT a STOP. It's disclosed with its rows, as 'groups/cooperation work rises with the live-group store (C ratio x vs store ratio y), as designed'.
- rpg-planner's prediction, stated first: C_g rises in every world, below the bar; C_c is roughly flat.
ATTRIBUTION: CONFIRMED. The frontier line uses (i) or (ii) for the count, but the cause claim is limited to what the count shows. Wording:
'frontier +9.7% median, UNRESOLVED by timing (fix slower in 3/3 pairs; overlap 1.7 s on one base rep). Groups and cooperation account for about 2 s of the 26 s (C ratio <x>); the rest is not attributed. By median difference, resolution_overhead +3.3, persistence +2.1 and combat_engagement +1.7 ms/tick moved; their cause is not shown.'
- Do NOT name 'trajectory' or 'longer-lived groups' as a cause. It's a reasonable guess, but nothing measured it. A ticket is optional if the designer wants that attribution later.
- Unchanged: crowded's persistence fall needs a stated cause or 'cause not shown', and is not offered as a gain.

lead-planner's note, same message: "store" here is at t2000; if the count uses another store basis, say so before reading.

### rpg-planner confirms the corrections, the lifecycle disclosure and the order (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

ALL THREE corrections are CONFIRMED, and the outcome stands: (i), no hold, (iii) doesn't fire.
1. Frontier line, CONFIRMED: 'Groups rose about 1.4 s and cooperation fell about 1.5 s, net about 0 of the 26 s (store-visit ratio x1.92); the rest is not attributed. By median difference, resolution_overhead +3.3, persistence +2.1 and combat_engagement +1.7 ms/tick moved; their cause is not shown.' ADD: 'groups phase median 0.270 -> 0.990 ms/tick on frontier, a resolved rise, under its 6.72 ms bar.'
2. ONE quantity, CONFIRMED: 'store records visited per tick, summed'. State that cooperation's own walk wasn't separately counted, and that cooperation's time fell. No further count is needed.
3. CONFIRMED: 'groups/cooperation work rises with the group store, mostly retained dissolved records (visit ratio x vs store ratio y)'. (i)'s 'attributable to the fix's shape (holder lookup / contract_is_live)' is DROPPED. The bars stand.
Crowded persistence: 'resolved fall, cause not shown; persisted-record counts rose 36,449 -> 55,465'. Not offered as a gain. CONFIRMED.
RETAINED DISSOLVED RECORDS: more than an awareness line. Durable state needs a defined lifecycle, and this store now grows without bound and is visited every tick; the fix introduced that by ending the overwrite. It does NOT block the churn push. The disclosure states the rate: 'the group store keeps every dissolved record; at 2000t it holds 43-104 records and the groups and cooperation phases visit each one every tick (about 1 ms/tick on frontier at 2000t); this grows with run length.' rpg-planner is filing TCK-20261101-DISSOLVED-GROUP-RECORDS-ARE-KEPT-AND-VISITED-EVERY-TICK (counts-first, linked to TCK-20261020-TERMINAL-PROJECTS-ARE-RECORDS-WITH-NO-RETENTION-BOUND) and asking rpg-designer for priority, including whether it must land before 5000t sets read the groups cost. The PR body cites that id.
ORDER: F3 lands FIRST (its owner ask is pending a re-sync after #822, which is awaiting the owner's merge), so the churn lane re-measures on F3 per the cross-lane rule. Push ask: when your PR notes carry these lines, after F3 is on main.

lead-planner's note, same message: wait for F3 on main before syncing. Send the re-measure list and estimate for what "re-measures on F3" needs; the 15 pairs and the 18 are both candidates, so ask rpg-planner through lead which applies. Keep the raw until the PR lands.

### rpg-planner on the re-measure on F3 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

Skip A (F3 moves the hashes). Scope:
1. GATING: the full 15 pairs with the Tier death gates.
- Base = main with F3 landed; arm = the churn fix merged onto that main.
- Same worlds, seeds 42-46 and run length as the original Tier set, the standing death bar (tier 1/tier 2; FED/PASS only when the fix's changed behaviour selects the walk), and hard law {}.
- ADD one cross-lane row per world: lodger counts (lodged_in set ticks, leaves) base vs arm, plus group members who are lodged at a group decision. That's where the two fixes meet, since a lodged member is invisible and untargetable.
- Any tier-1 row, or a victim who was lodged or had just left a bed within 50t, is a STOP to rpg-planner.
2. WORK COUNT, cheap and deterministic: rerun the 6 s42 work-count runs on the new base and arm, and apply the same bars fixed earlier: A on frontier (R x 11.2 s > 52.2 s), and per phase > 2 x the store ratio. No noise; about 20 min.
3. TIMING, the 18 pinned runs: ONLY IF the work count's visit ratio moves by more than 25% in any world vs the pre-F3 ratios (x1.52 / x1.92 / x2.13), or (iii) fires. Otherwise the pre-F3 timing disclosure stands, plus one line: 'timing measured before F3; work count re-checked on F3, ratio within 25%'.
4. If the designer's step (a) (live-groups-only iteration, TCK-20261101-DISSOLVED-GROUP-RECORDS-ARE-KEPT-AND-VISITED-EVERY-TICK, P2) lands WITH the churn fix, hash-equal on 3 worlds at 2000t, the timing question goes away: the 6 count runs would then show the visit count tracking live groups.
Host: all on ubuntu, no u24 slot needed. The u24 slot is lane C's (retention 15x2, running now).
D (identity on the merged src) is implied before the runs.

lead-planner's terms, same message: go for 1, 2 and D, starting after F3 is on main and the branch has synced; message lead first. The base for the (iii) store ratio changes on F3, so state the new ratios before reading the count.

### rpg-planner's final ruling on the re-measure on F3; SUPERSEDES the scope above (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

Final ruling: SKIP A; RUN B + C + D.
- A (hash probe): SKIP. F3 moves all three worlds, so the hashes will change. C is never skippable: the death bar was judged on a world that no longer exists once F3 lands, which is exactly what the cross-lane rule is for.
- C (15 pairs, death bar, audit): REQUIRED, the gating part.
- Same seeds and length as the original churn set, the standing tier-1/tier-2 bar, and hard law {}.
- PLUS the cross-lane row per world: lodged-member ticks at a group decision, and leaves, base vs arm.
- STOP to rpg-planner on any tier-1 row, or any victim who was lodged or had left a bed within 50t.
- The up-to-6 trace pairs are fine.
- B (18 timing runs + store-visit count + smokes and repeat): RUN IT. This REPLACES the 25%-trigger idea: the hold rule reads the cost on what actually lands, and it may also resolve frontier's UNRESOLVED line.
- Same setup: non-audit, pinned FULL, ConcurrentExecutionAdapter, the same smoke and repeat-hash check.
- The bars fixed earlier apply unchanged: totals >5% resolved; per phase vs its bar; A on frontier R x 11.2 s > 52.2 s; per-phase count > 2 x the store ratio.
- The PR disclosure takes B's numbers and DROPS the pre-F3 ones.
- D (identity on the merged src): yes.
If the designer's step (a) (live-groups-only iteration) is ready and hash-equal before B starts, B runs with it, and the store-visit count then shows it.
Base = main with F3 landed; arm = the churn fix merged onto that main. All on ubuntu.

lead-planner's terms, same message: go covers B, C and D, starting after F3 is on main and the branch has synced; message lead first, C before B. About 3.5 hours total. On B, measure with the host quiet.

### rpg-planner's rider: step (a) joins the batch, owner's go #715 6555733640 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

TCK-20261101-DISSOLVED-GROUP-RECORDS-ARE-KEPT-AND-VISITED-EVERY-TICK (P2, rpg-designer ruling 2026-11-01), STEP (a) ONLY:
- The groups and cooperation phases iterate LIVE groups only, through a derived view (a status filter, or an index rebuilt from state).
- No new durable field unless cost forces one; if so, it's typed and has a FIELD_RULES row.
ACCEPTANCE:
- hash-equal to the churn tree on 3 worlds at 2000t;
- the frontier groups phase back near base per tick.
- Any hash move is a FINDING to the designer, named with its reader, and not patched past.
LANDING:
- With the churn fix if it's hash-equal before B starts (then B measures it); otherwise right after.
- It MUST land before any 5000t set that reports tick time (N14-on-F3, A'). If it isn't in when one runs, that set reports groups and cooperation ms separately, with the end store size.
NOT in this rider: step (b) (retention), which waits on the one retention policy with TERMINAL-PROJECTS, and step (c) (the id-reuse round-trip test).

lead-planner's terms, same message: implement before the F3 sync, so C and B run on the final tree. The 3-world hash check at 2000t has its go. The run-without-(a) default is withdrawn unless the hash check fails.

### rpg-planner's binding sections of TCK-20261101-DISSOLVED-GROUP-RECORDS-ARE-KEPT-AND-VISITED-EVERY-TICK and the count bar with (a) (via lead-planner-u24 and lead-planner, 2026-11-01, word for word; the file is on rpg-planner's seat, uncommitted)

## Acceptance Criteria
- (a) live-only iteration (rider on the ubuntu churn lane, ubuntu owner #715 6555733640):
- The groups and cooperation phases do per-group work for LIVE groups only, through a derived view. No new durable field without a typed FIELD_RULES row.
- Final state hash equal to the churn tree (without (a)) on 3 worlds, s42, 2000t. Any difference is a finding to rpg-designer naming the reader, not patched past.
- Count bar, deterministic and from the same run: per-group work visits (groups and cooperation, each) EQUAL the summed live-group count per tick. Any excess is a finding naming what it visits. The derived view's own scan (filtering the store) is reported separately as 'store records scanned per tick, summed', disclosed, with no bar.
- Timing: frontier groups-phase median ms/tick at most 1.5 x base's median (base 0.270, so at most 0.405), or within base's spread. If not met, it is disclosed with the rows. It is not a STOP.
- Frontier bar A unchanged: R x 11.2 s > 52.2 s fires (iii).
- (b) retention: counts (every reader of a dissolved record, and store growth per 1000t at 5000t). One policy shared with TCK-20261020-TERMINAL-PROJECTS-ARE-RECORDS-WITH-NO-RETENTION-BOUND. Not on the critical path, and not in the rider.
- (c) id-reuse test: drop dissolved records, round-trip a checkpoint, and the next id issued is above every id ever issued. Not in the rider.
## Designer ruling (rpg-designer, 2026-11-01), P2
- (a) ITERATION, now: iterate LIVE groups only, since a dissolved record has no behaviour. Use a derived live view (a status filter or an index rebuilt from state), with no new durable field unless cost needs one (typed, through FIELD_RULES on restore). Acceptance: hash-equal to the churn tree on 3 worlds at 2000t, and the frontier groups phase back near base per tick. Any hash move means a phase reads dissolved records for behaviour, and that is a finding named with its reader. Land before any 5000t set that reports tick time (N14-on-F3, A'), with the churn fix if hash-equal or right after. If it isn't ready when such a set runs, that set reports groups and cooperation ms separately with the end store size, and discloses it.
- (b) RETENTION: one policy with TERMINAL-PROJECTS, counts first (contracts holding a group id, memory or beliefs, reputation, SimQ, read models, replay; growth per 1000t at 5000t).
- (c) ID REUSE: no reuse while next_group_id is persisted typed state. The load seed max(10000, the highest non-squad id + 1) applies only to an old checkpoint without the counter, through FIELD_RULES.
Related code: src/systems/world_systems/groups.py, src/engine/pipeline_phases/groups.py, src/systems/social_systems/group_service.py, and cooperation/GroupEvaluator.

COUNT BAR WITH (a): rpg-planner-ubuntu's 'at or below 2 x the live-group visits' is TIGHTENED to EQUAL. With live-only iteration, the per-group work visits are deterministic and should equal the summed live count exactly; 2x would hide up to one full extra pass. The filter scan is counted apart and disclosed, with no bar. The store-ratio bars are RETIRED for (a). Frontier A stays R x 11.2 s > 52.2 s. The timing bar is in the AC above, and it is disclosure, not a STOP.

### rpg-planner on the counter definition and the two expected excess sources (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

rpg-planner-ubuntu's counter definition is ACCEPTED as stated, before any reading (a loop-body entry before any dissolved-skip guard; per pass: election, defection, update_groups, cohesion; live count from state at phase start; compared per pass; counter not redefined).
The two expected sources are ruled NOW. Per pass, excess = visits - live_at_start must decompose EXACTLY into:
(A) Dirty-set dissolved ids read and skipped at the guard. Expected; disclosed as a named count per pass.
- BOUND: each dissolved id appears at most ONCE per pass, and only on its dissolve tick or the next.
- A dissolved id visited on any LATER tick is a FINDING to the designer: the dirty set keeps dissolved ids, so the work stays O(store).
(B) Rows created or dissolved THIS tick, entering election and defection. Expected; disclosed.
- BOUND: per pass and per tick, at most that tick's creations + dissolutions (from typed records in the same run).
RESIDUAL = excess - (A) - (B) must be 0 in EVERY pass of EVERY run. Any residual is a FINDING to the designer, naming what the visit was.
Within their bounds, neither (A) nor (B) goes to the designer. The disclosure line: 'per-pass visits = live at phase start + (A) <n> dirty dissolved ids skipped at the guard + (B) <m> same-tick adds/dissolves; residual 0'.
The implementation note is fine: 5 store walks move to a dict-order-preserving filter; the id allocator, hash and checkpoint readers stay whole-store. Hash-equal acceptance is unchanged and covers the dict-order point.

### rpg-planner on step (a) at a6902557b (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

Hash and count MET, and the timing miss is disclosed. That matches the ruling.
(1) Changed test expectation: OK, with conditions.
- The test's name and docstring say what it now asserts: 'a full-scan tick yields LIVE group ids; dissolved records stay in the store'.
- ADD one test pinning what didn't change: after a dissolve, the record is still in the store, the id allocator's next id is above it, and the state hash and checkpoint include it.
- If that test is cited by a parity-ledger or Bible entry, the entry's evidence line changes with it. Say which.
(2) Wording, AMENDED. Carry this everywhere, including the PR disclosure:
'The group store keeps every dissolved record (43-104 at t2000 on s42). With step (a), the groups and cooperation phases do per-group work for live groups only (per pass: live at phase start + same-tick adds; residual 0). The live filter scans the whole store 3 times per tick (83-154 records/tick at 2000t on s42), and that scan grows with run length. Frontier's groups phase is about 1.0 ms/tick with or without (a), against base's 0.27; where that time goes is not yet shown (attribution runs pending).'
The earlier '(about 1 ms/tick on frontier at 2000t)' is WITHDRAWN as a cost attribution. rpg-planner is amending the DISSOLVED-GROUP-RECORDS ticket's rationale the same way: the visit count is cut, and the cost cause is open.
On the 2 frontier runs: fine. A whole-store step that still costs per tick and grows with the store is the case that matters for 5000t sets. If attribution finds one, it's a FINDING to the designer, and it joins step (a)'s scope only by the designer's ruling.

### rpg-planner on attribution, the runtime seed and the second lander (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

1. Attribution ACCEPTED as no finding: the whole-store sites are about 10-20 us/tick (1-2%), and update_groups per call FALLS as the store grows. The rest is activity plus the formation scan, which grows with contracts per ungrouped entity.
Disclosure line: 'frontier groups phase about 0.98 ms/tick vs base 0.27, with or without (a). Whole-store work is about 1-2% of it. The difference is not yet named; the base profile is pending. The rising item over the run is the formation scan, growing with contracts per ungrouped entity (pre-existing loop shape; see TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE).'
- After the base profile names the difference, the line names it.
- Adding the formation-scan rows to that ticket is fine.
2. YOUR OBJECTION is UPHELD: no seeded fallback for next_group_id in update_groups. A runtime fallback hides a missing counter and can REISSUE ids, which is the very defect the groups-id fix exists to stop.
- Seeding happens ONLY on load, through FIELD_RULES.
- At runtime, next_group_id is a NON-OPTIONAL typed field on AuthoritativeState, so mypy is satisfied by the type, not by a default.
- If it can genuinely be absent at a call site, raise a typed error (an Error-suffixed name, per N818) and add a test that exercises it.
- Re-run the 3 pinned hashes after that change; they must be equal.
3. CheckpointFieldMissingError: F3 makes the same rename in src/engine/checkpoint_fields.py, and both lanes add FIELD_RULES rows. Whichever lands SECOND merges the module. Expect a textual conflict there: keep both sets of rows and the single class name. F3 is likely first (#823, being fixed for code-health and mypy).
4. Changed test: no parity or Bible citation, so no ledger change. Noted.

lead-planner's note, same message: 'non-optional' with a load seed has one catch: the old-shape slot is absent until restore's fill runs, so the fill step must run before any kernel read, and an old-shape test already covers that. Confirm it does.

### rpg-planner rules next_group_id's shape (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

next_group_id is RULED (3) plus your check. Not (1).
The ruling's intent was 'no runtime value that hides a MISSING counter for a state that HAS groups', not 'no initial value ever'. 10000 is the correct counter for an EMPTY store, so it's a fresh-state value, not a cover, provided every state with groups is guarded. (1)'s ~1,560 edits buy nothing beyond that and collide with every open lane.
CONDITIONS:
1. next_group_id: int = 10000 (non-optional), and __post_init__ seeds NOTHING. Restore seeds an absent slot only through FIELD_RULES, as now. The interim update_groups GroupCounterMissingError GOES AWAY, since the field can't be absent; keep a test that the type is int and never None after restore.
2. (i) Every src builder that constructs a state WITH groups passes the counter explicitly. The implementer's list goes in the PR body.
3. (ii) GroupCounterBehindStoreError (typed, Error suffix) is raised at load and in those builders if the counter is not above every non-squad stored id. NOT in __post_init__ or replace. Tests: one that raises, one that passes.
4. Your guard: a check that FAILS when a src construction of AuthoritativeState (or a builder) supplies groups without next_group_id, so the list can't silently go stale. ROUTING: if it lives in tests/architecture/**, that's testing-planner's area and needs its OK through me (u24). Otherwise put it under tests/unit/ as a static scan of src. Either is fine with rpg-planner.
5. Hashes: canonical omits the counter at 10000. Report any pinned hash that moves on a hand-built state, with the test name. The 3 pinned world hashes must stay EQUAL.
6. Retention reissue risk: rpg-planner is writing it into step (b)'s AC on TCK-20261101-DISSOLVED-GROUP-RECORDS-ARE-KEPT-AND-VISITED-EVERY-TICK.
- A drop must never lower next_group_id.
- A state that has had records dropped must never be re-seeded from stored ids: FIELD_RULES' max(10000, the highest non-squad id + 1) applies only to pre-counter checkpoints, which predate any drop.
- Test: drop, round-trip, and the next id is above every id ever issued (already in (c)).
Then the 3 pinned hash runs proceed on that head.
If the guard goes in tests/architecture, send me the file and I'll get testing-planner's OK.

lead-planner's note, same message: suggests tests/unit/, to avoid the extra review round. Go for the hash runs stands on that head.

### rpg-planner confirms the restore-only reading (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

A restore-only GroupCounterBehindStoreError (after fill_missing_fields) plus condition 4's guard satisfies conditions 2 and 3, given the AST scan.
- Condition 2 becomes: 'the list is empty today; the guard enforces it for any future builder'. The PR body states the 19-site scan result.
- Condition 3: RESTORE ONLY. NOT in the apply copy: the allocator already steps past every stored id, and an O(store) check per apply isn't wanted.
- The guard (condition 4) must flag any src construction of AuthoritativeState (or replace on it) that supplies groups without next_group_id, with the apply copy and to_readonly excepted BY NAME. Its own test shows it failing on a planted example.
- Tests: run the 72 + 30 hand-built sites and report any that need a counter (ids at or above 10000 reaching restore), with names. No expectation edits without listing them.
- The gap is named: a hand-built runtime state with groups above 10000 and no counter keeps 10000. That's safe while records are kept, since the allocator skips taken ids. rpg-planner is adding to step (b)'s AC on the DISSOLVED ticket: 'a drop must never lower next_group_id, and a state with stored ids at or above the counter is refused at restore (GroupCounterBehindStoreError)'.
Your 3 pinned hash runs can PROCEED on that head.

### rpg-planner on the one test edit (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

The one test edit is OK. It encodes the ruled behaviour (construction doesn't seed) and doesn't loosen a check. Two small conditions:
1. SPLIT it, so each test name says what it asserts.
- Keep test_seed_skips_squads_and_covers_the_highest_non_squad_id for the load-time seed (the three seeded_next_group_id assertions).
- Move the changed line into its own test, e.g. test_construction_does_not_seed_next_group_id, asserting == GROUP_ID_BASE with groups present.
2. Next to it, add ONE assertion that the same state restored from a checkpoint without the counter IS seeded to 10042, or is refused with GroupCounterBehindStoreError if the fill leaves it behind. Whichever the restore path does, PIN it, so the gap is visible in one place.
Otherwise the implementer's results stand: 412 tests, no pinned hash moved, the static scan clean with its planted example failing, and to_readonly the only exemption. The hash runs proceed after the base profile.

### rpg-planner accepts the groups-phase disclosure (via lead-planner-u24 and lead-planner, 2026-11-01, word for word)

It doesn't break the ruling: it states measured counts (live group-ticks, call counts) and says plainly that the rise wasn't apportioned. That's a disclosed correlation, not a named cause. Use it as written, plus this clause after '(about 7,340 vs 1,600)': '; base's figure is approximate, as its id overwrites can merge group lifetimes'. The TOTAL line stays 'the rest is not attributed'. Don't carry 'longer-lived groups' into the total.

The accepted line, with that clause: "frontier groups phase about 0.98 ms/tick vs base 0.27, with or without (a). Whole-store work is about 1-2% of it. The fix has about 4.6x the live group-ticks over the run (about 7,340 vs 1,600; base's figure is approximate, as its id overwrites can merge group lifetimes), and more replace and merge calls in the phase (late window 18,281 vs 1,537 replace calls); the rise fits per-live-group work, but it was not apportioned by function. The rising item over the run is the formation scan, growing with contracts per ungrouped entity (pre-existing loop shape; see TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE)."

### rpg-planner on the STOP at frontier s43 entity 12 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

YES to the trace pair (frontier s43, entities 12 and 6, t1360-1433). It's one of the 6 pre-approved pairs on your existing go, with no new owner ask, and the slot is yours until `urban_political` ends.
Conditions:
(1) The verdict is FED / NOT FED / NOT SHOWN, never PASS/FAIL. FED means a causal step in the 50t window is behaviour the fix changed: the BINDING_HOLDER_LEFT end, 10088 forming one tick after 10085 FULFILLED, or a lodged-member group decision. Name the killer and say whether it was visible and targetable.
(2) If FED: STOP, don't run `urban_political`, and report to rpg-planner. If NOT FED or NOT SHOWN: finish `urban_political` on the same go.
(3) In the same trace, say whether e12's leave at t1392 or the 10088 holder binding put e12 on the tile or route where it died, compared with base at the same ticks.
(4) The lodged-at-group-decision rise (s43 0->70, s44 0->738, s45 0->1192) is a new behaviour signal and must be explained before close, whatever the trace says. From existing rows only, no extra run, split those decisions by whether the member's goal or location changed within 10t. It goes in the close report beside s43 DEFEAT 3->10.
rpg-designer reads the verdict before any close ruling. Send your verdict to me; I'll relay it.

### rpg-planner on NOT SHOWN for entity 12 and the extra runs (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed, cc rpg-designer)

`urban_political` proceeds, and yes to both the entity 30 trace and the 3 extra runs. You have my slot go for both, one at a time, after urban and before B.
(1) e12: NOT SHOWN is accepted as the working verdict, but NOT SHOWN cannot close a STOP victim. So YES to the e30 trace from the pair allowance: target_score and candidate list for e12 and e30, t1395-1401. A role-gated branch firing (`tactical.py:351`/`:372`) means FED. A range entry, with the role-free path picking the same target, means NOT FED. rpg-designer rules the final verdict.
(2) Point 4: YES to the scope change. 3 arm runs, frontier s43/s44/s45, 2000t, audit, hash-neutral; confirm the hash equals the unprobed arm run. One row per lodged member at each group decision: entity, group, decision kind, and goal plus location at t and t+10.
(3) In the same 3 runs, for s43 DEFEAT 3->10, add one row per DEFEAT death: in a group within 50t (id, role), lodged or left bed within 50t, and killer id. No extra slot time.
rpg-designer's ruling is needed before any close of the groups ticket. Send the results and the memory figures to me before B. Your report on (1) decides whether B runs at all, so I'd expect FED to stop there rather than go on to B; confirm with rpg-planner's wording if it's unclear.

### rpg-planner on the second STOP and Tier 2 traces (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed, cc rpg-designer)

B stays held, and the traces and extra run below have my slot go, one at a time.
1. YES, e23 goes in the same test as e12. One trace pair: urban s42, e23 and e24, t1630-1687, with role-branch (`tactical.py:351`/`:372`) and target_score rows. ADD to both e12 and e23: for each lodging LEAVE, the writer and reason. The ~10-tick enter/leave flap in both cases is what needs explaining. A leave caused by a group/recruit decision the fix changed counts as FED, the same as a role-gated pick.
2. The second STOP doesn't change the running jobs: the e30 trace and the 3 frontier probe runs finish as they are. ADD ONE probe run, urban s42, with the same hash-neutral rows (one per lodged member at each group decision, plus per-death group/lodge rows). Run it after the frontier three, one at a time.
3. YES to the Tier 2 proposal: crowded s43, frontier s45 and urban s44, reusing the urban s42 and frontier s43 pairs. With e23 that is 6 of 6, and the allowance closes at 6. A 7th needs a fresh ask through rpg-planner. Order: e30 (running) -> e23 -> urban s42 probe -> crowded s43 -> frontier s45 -> urban s44.
B stays held until rpg-designer rules on both STOP victims and the Tier 2 set. If memory drops under 3 GB available, pause between jobs, not mid-run.
Send results to me for relay.

### rpg-designer's ruling criteria for groups C (via rpg-planner, lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed; criteria, not a ruling yet)

1. FED = the fix's own changed behaviour selected the walk or the target within the 50t window, acting on the victim OR the killer. Changed behaviour means one of: a Shape-A formation/end with a typed reason, holder binding, a leadership stamp, a role-gated target branch (`tactical.py:351`/`:372`), or group_bias in target_score (`tactical.py:428`).
- So trace rows must cover the KILLER too (e30 for e12; e23's killer) and include target_score's group_bias term.
- A lodging leave is FED only if its writer or reason traces to one of those decisions.
- A plain REST end or wake is F3 lodging churn and NOT fed. Log it as a re-lodge churn row for N14.
2. Surviving past the base death is trajectory, not FED by itself.
3. The lodged-at-decision probe runs (frontier s43/44/45, urban s42) need these fields per row: phase; decider (the lodged member itself, or another member); decision kind (formation / election / target / end); two flags, CHOSEN as leader and BOUND as holder. Report counts split by kind and by those flags.
- A lodged stayer that is chosen as leader or bound as holder is a lodger making a social choice indoors: a candidate F3×churn defect, independent of the victims. That split decides STOP or row.
- If the frontier runs already started without the decider/kind/flag fields, say whether those can be derived from what is logged. If not, the urban s42 run carries the full field set, and rpg-planner decides whether one frontier run repeats.
4. Tier 2 outcomes: FED -> STOP to rpg-planner; NOT FED -> divergence row; NOT SHOWN -> rows to rpg-designer. The allowance closes at 6.

### rpg-designer clears STOP victim 1 (via rpg-planner, lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

rpg-designer rules frontier s43 e12 NOT FED. The s43 seam check is clean: group 10088 formed 5t after the leave, so e12 was not lodged when chosen. STOP victim 1 is CLEARED.
- The e30 cluster (s43 DEFEAT 3->10) is report-only, since frontier's 5-seed DEFEAT fell 35->31. No slot. It goes in batch C's close disclosure as "per-seed cluster, untraced", with evidence on ENGAGE-BRACKETING.
- e12's leave/re-claim cadence goes as an F3 churn row on N14. Both are filed on rpg-planner's local seat branch.
Still open: victim 2 (e23) and the s44/s45 lodged splits. B stays held.

### rpg-designer on the lodged-leader formations (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed, cc rpg-planner)

The frontier s44 lodged-leader formations are a ROW, not a STOP. The queue keeps running; s45 and urban s42 carry on as planned.
WHY A ROW: no victim; no walk or target selected; hash-neutral; the gap is on both trees (designer confirmed: `domains/cooperation/services.py:280` builds cnt_recruit_{src}_{partner}_{tick} with no lodging check). The churn fix only makes groups last long enough to show it. Batch C's disclosure counts it as a row: 3 formations, 328 rows with a lodged leader.
SEMANTIC RULING: may a lodger take a social decision? NO, for NEW decisions. F3 ruled that a lodged stayer emits no intent, but the suppression sits at only two entries (fused_strategic_pass, cognition.evaluate_entity_intent). Cooperation is a third decision path F3 missed, so this is an F3 seam defect (2.155), not a group defect. Rule:
(1) A lodged stayer makes no new social decision: no offer, accept or counter of a contract, no help request. Same suppression as F3 class (a); time, needs and wake still run.
(2) Standing membership persists: a member that goes to bed stays a member, and its group keeps its contract and holder.
(3) Formation needs an accepted contract, so lodger-led formations fall to about 0. Election doesn't pick a lodged member while a non-lodged one is eligible; if every member is lodged, the current leader stays.
NEXT:
- The code read goes now (no slot). It lists EVERY path that can emit a decision or record for a lodged stayer outside F3's two suppressed entries (cooperation offer/accept, contract accept/counter, formation, election, trade, quest, social, other), each with a lodging answer. That list is the scope of a new P2 ticket on the F3 seam, which rpg-planner files. Suggested id: TCK-20261101-A-LODGER-OFFERS-AND-ACCEPTS-RECRUIT-CONTRACTS.
- Ticket acceptance: lodged contract creations and acceptances = 0; lodged-leader formations about 0; membership persists through lodging (test); hash-identical where there are no lodgers; deaths paired under the bar.
- For the probe rows: record the lodging state of BOTH offerer and target at contract creation and at acceptance, to show whether offers, accepts or both leak.
It does not gate batch C. Send the list to me for relay.

### rpg-designer adds rule (4) on lodged leaders (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed, cc rpg-planner)

The code read is ACCEPTED and the ROW confirmed. CooperationPhase is a third path; it doesn't leak through F3's two entries.
- Base probe: NOT needed. Cite base reachability as "by code, unmeasured".
- Mechanism: the distance-10 check. Lodgers share the building tile, so formation sees them as side by side. The fix reads lodging; it doesn't adjust distance.
New rule (4): while a leader is lodged, it is ABSENT for following and regrouping. Followers outside don't take its building tile as a follow or REGROUP target; they act on their own until it leaves. An election in that time picks a non-lodged member. Otherwise followers walk to the inn door to regroup with a sleeper and rebuild the door jam F3 removed.
ASK for the s45 and urban s42 rows: count outside-follower ticks whose follow or REGROUP target is a lodged leader's building tile or reach tile. Above 0 means (4) is needed now; 0 means it goes into the ticket as a guard with a test only.
The ticket is filed by rpg-planner under lane F3 (2.155). Scope: rules (1)-(4); cooperation offer/accept, formation, election, follow/regroup. Evidence: the code read plus the s44/s45/urban s42 rows. Acceptance adds: outside follow targets on a lodged leader = 0.
If s45 has already started or finished without that count, say whether it can be derived; a repeat would be a new ask. Send the counts to me for relay.

### rpg-designer clears STOP victim 2 and sharpens FED (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

e23 (urban s42) = NOT FED. Both STOP victims are now CLEARED; B is held only for the 3 Tier 2 pairs.
New precise FED criterion, replacing ":351/:372" alone. A role-gated or group branch is FED only if it (i) changes the victim's or the killer's target, (ii) moves the victim into first contact with, or into range of, an attacker it wasn't already engaged with, or (iii) moves it into a hazard or onto a walk that leads to a new exposure. A reposition inside an engagement already chosen on a NOT FED pick, against the same target and the same attacker, is fight participation: NOT FED. The fix keeping a group alive makes a branch reachable; reachability is trajectory. Tier 2 marks the BRACKETING branch under the same (i)-(iii) test.
ENGAGE-BRACKETING evidence (a finding, not a fix cause): "urban s42 churn-on-F3 e23: VANGUARD BRACKETING (tactical.py:542/:552) repositions a hp-32 vanguard around its target while hit 4 times; killed t1687; NOT FED (participation)". The branch reads role, not own hp.
Rule (4): by the designer's definition (a follow/REGROUP TARGET on a lodged leader) the urban s42 count is 0, so it's a GUARD with a test, not "needed now". The 193 co-presence ticks can't separate following from walking to the same inn to rest.
Contracts: offers and accepts leak; FULFILLED with a lodged party is the term running out, allowed under (c). Ticket 1's acceptance: CREATED and OFFERED->ACTIVE with a lodged party = 0.
When the Tier 2 pairs finish, send me the results and memory and swap figures before anything on B.

### rpg-designer and rpg-planner on e23 item 1 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

e23 item 1 is CLOSED, NOT FED. All 6 hits are e17's. e17 was at distance 1 at the first BRACKETING decision (state tick 1669), and that's what the test reads, so the exact t1668 distance isn't needed. The hostile list is [17] alone, so (i) and (ii) aren't met.
Only (iii) is open, via the running probe: [41,31] against [41,30] at t1679/1681, (A) free exit or (B) a group-member blocker on a group-branch tile.
PRE-CHECK FIRST (rpg-planner): is AVOID_NO_ROUTE a route_search failure to a far avoid target (give the avoid target and refusal reason), or were all neighbours blocked? If it's a far-target failure with a free neighbour, the box isn't the mechanism: the verdict rests on (B), and the no-route goes to the nav family.
B stays held on this and the 3 Tier 2 pairs. rpg-planner has no further asks on e23.

### rpg-designer recasts test (A) for e23 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

Your correction is accepted and its one-tile-block inference withdrawn. (A) is recast as you proposed.
- STRICT (A), FED (iii): with e17's ACTUAL position at the same tick (t1679 and t1681), `retreat_destination` returns non-None from [41,31] and None from [41,30]. That means the group-role bracket step decided at t1677 moved e23 from a tile where flight was possible to a cornered one: a new exposure, STOP to rpg-planner.
- None from both tiles, or non-None from both: NOT FED. The bracket step didn't change whether e23 could flee.
- Not computable: NOT SHOWN, disclosed; on its own it doesn't hold B.
- (B) CONFIRMED NOT MET.
- Also in the probe: what moved e23 at t1680 and t1681 (writer and reason). If [41,31] at t1680 gave a destination but something else moved e23 back, name that writer. A group writer is (B)-like, FED; a combat push or other non-group writer is NOT FED.
LOW-HP-RETREAT findings, whatever the verdict (rpg-planner records them): (1) a cornered low-hp subject with no home_region holds still under an adjacent attacker and dies (e23: 6 hits, hp 32 at t1681), the same fallback gap as e9's "why no town_center"; (2) AVOID_NO_ROUTE means "no destination", so a rename row (NO_RETREAT_DESTINATION) goes on that ticket as a cheap separate fix.

### rpg-designer rules crowded s43 e10 FED (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

crowded s43 e10 = FED under (i). The tuples in code order show group_bias deciding (30 at 0.1 vs 27 at 1.0); the designer is not rewriting the test after the result.
- An OWNER ROW goes to the owner IN ANY CASE, because landing would ship a known fix-fed death. A second same-shape victim, or all-cause deaths up at the bar, only flip the designer's lean from (b) to (a):
 (a) hold churn behind a self-defence rider, "a hostile attacking you outranks the group's shared target";
 (b) DESIGNER'S LEAN: land churn with disclosure, with the rider ordered next as a P1 ENGAGE-BRACKETING child.
- lead-planner-u24 carries the row. The designer fills it once these land, so please send them to me: e27's positions t888-893 (ii); v34 plus the same-shape count across the 3 pairs; all-cause deaths in the 3 Tier 2 pairs vs base; e23's `retreat_destination` probe. Your base and v9 answers are already relayed.
- If base has the same group, target and pick at t894, the designer re-rules before the row goes; your rows say it doesn't.
B stays held until the owner answers. Please also still send the raw 7-field tuples and the trust value, since the designer's reading rests on relayed tuples.

### rpg-designer on the flip and e22 (via lead-planner-u24 and lead-planner, 2026-11-01, word for word as relayed)

The flip counts the NARROW shape only, so the count is 1 (e10). Option (a) holds behind a rider that wouldn't save a different-shape death.
e22 (frontier s45) = FED by the letter of (i), with its limit disclosed (11 and 5 both at distance 12, positions unknown). Its killers weren't the bias target, so the rider wouldn't have saved it.
The row presents 2 fix-fed deaths (1 of the rider's shape, 1 other). All-cause is down at 5 seeds, so lean (b) holds.
e22 is the second low-hp VANGUARD BRACKETING into a fight (hp 35; e23 was hp 32), so rpg-planner files a second ENGAGE-BRACKETING child: "a VANGUARD below a hp line does not take role-gated moves (BRACKETING) into contact", counts first.
ONE ASK for the row: e22's fate on base (when and how it dies there, from existing rows). Still pending as well: e27 t888-893 and e23's retreat probe.

### Owner's answer on the row: #715 6560083151 (via lead-planner-u24 and lead-planner, 2026-11-01)

"(b) Land now, disclose". Churn lands with both fix-fed deaths disclosed (e10 crowded s43; e22 frontier s45, by the letter). The rider (TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET, P1) is ordered next, measured on top of churn; then TCK-20261101-A-LOW-HP-VANGUARD-TAKES-ROLE-GATED-MOVES-INTO-CONTACT (P2, counts first). The comment also records e23 NOT FED and e10's trust of 0.8. This does NOT approve the push or merge, which stay as a separate ask.
lead-planner's terms for B: slot go; message lead the moment the timing set actually starts, don't start until it confirms the hold; record memory and swap activity across the set; implementer runs nothing else during the set on any core; B's numbers replace the pre-F3 ones; frontier stays UNRESOLVED unless B shows otherwise; after B the push ask goes to lead with the disclosure text.

### Churn close disclosure list (rpg-planner via lead-planner-u24 and lead-planner, from rpg-designer's ruling under owner (b) #715 6560083151, 2026-11-01, word for word)

The churn ticket's close disclosures must carry:
1. crowded s43 e10: FED by (i), pre-existing focus-fire group_bias. The rider is not shown to save it (bias held t894-897 only; e10 picked 27 from t901 and died anyway).
2. frontier s45 e22: FED by the letter only (the walk into range was its own congestion redirect; it dies on base too, t1029).
3. v17 and v24: NOT SHOWN.
4. Per-seed rises with totals down: frontier s43 21->35, urban s42 8->10.
5. The e30 kill cluster (frontier s43, 4 group members, untraced; ENGAGE-BRACKETING evidence).
6. The lodged-leader seam (2.155) -> TCK-20261101-A-LODGER-OFFERS-AND-ACCEPTS-RECRUIT-CONTRACTS (+ audit TCK-20261101-A-LODGER-DECISION-PATH-AUDIT).
7. FULFILLED with a lodged party = term expiry (exception (c)).
8. The 2.146 rewrite as already agreed.
9. Rider ids: TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET (P1, next, measured on top of churn) and TCK-20261101-A-LOW-HP-VANGUARD-TAKES-ROLE-GATED-MOVES-INTO-CONTACT (P2, counts first).
e12 and e23 are final NOT FED, and v9 NOT FED.
The rider and lodger ticket files are on rpg-planner's local seat branch rpg-planner-seat-3, not on main yet: cite them by id.

rpg-planner's amendment to item 1 of the list above (via lead-planner-u24 and lead-planner, 2026-11-01): use "t898 (traced pick; target rows from t901)", since the traced call is the primary row.

### rpg-planner's accepted frontier disclosure after B (via lead-planner-u24 and lead-planner, 2026-11-02, word for word, then one correction)

"Timing (B, ubuntu host, non-audit pinned FULL, s42 2000t, 3 paired reps; base 30307228c vs arm effd2e8fc): crowded -7.6%, urban -0.1%, frontier +6.7% median, slower in all 3 pairs (+9.8/+6.2/+7.8) but UNRESOLVED under the overlap rule (5.0 s overlap on one base run). Groups rises (0.27→0.40 ms/tick median band, under the bars) and cooperation falls net to about 0; frontier's ~8 ms/tick is not attributed (resolution_overhead +2.0, combat_engagement +1.4, advancement +0.9 shown, not explained). Host swap burst during frontier arm rep 1 reported; the other two pairs still read +6.2/+7.8. Production timing not measured; perf checkpoint (a) covers it."
- Don't write "a real rise is expected" in the close; at most say "likely real, unresolved".
- Visit-count (a) residual 0, with the same-tick adds named, is good.
- The base count runs not running is a disclosure, not a gap (no sim lost).

Correction agreed by lead-planner and rpg-planner-ubuntu: "0.27→0.40" is crowded's alone; the line carries crowded 0.27→0.40, frontier 0.26→0.85, urban 0.32→0.51.

### rpg-planner on the landing order and the composition check (via lead-planner-u24 and lead-planner, 2026-11-02, word for word as relayed; the branch's ticket is closed, so this goes to the branch's rulings file at the re-sync)

The order is #827 -> #826 -> #828. Its #828 review is at 828#issuecomment-6562630692.
Facts:
- Neither PR is hash-neutral on the other's worlds (retention moved 9 of 15 hashes), so the second lander needs a check on top; the precedent rule stands.
- The `checkpoint_fields.py` conflict is MECHANICAL: both append FIELD_RULES rows. Keep retention's cleared_since row, then churn's 4 group rows unchanged.
What churn needs on top of retention: a COMPOSITION CHECK, not a full re-measure.
- C's 15 audit pairs: base = main-with-retention, arm = re-synced #828, about 1h50.
- Gates: Tier 1; hard law empty; churn's own counters (0 duplicate ids, visit residual 0, lag 0 on FULFILLED); retention's counter on the arm (never-threatened adoptions stay 0). A rise there = STOP to rpg-planner.
- Tier 2: trace only victims where a group term or group-gated branch selected the target or walk (the e10 shape). Others are counted, not traced. The 6-pair allowance is reset for this check.
- e10/e22: re-read only whether the same entities still die by the same shape. If the trajectory moved them away, the disclosure says "measured pre-retention; the post-retention composition shows X".
- NO B timing re-run (perf pause). Timing is disclosed as measured on F3 without retention, with checkpoint (a) covering it.
Expected cost: ubuntu about 1h50 plus targeted traces (likely under 1h).
Next: #827 merges -> lane C re-syncs #826 -> #826 merges -> you re-sync #828 (conflict as above; tests/health/typecheck) -> composition check -> fresh owner ask with the disclosures, through me.
Don't re-sync until I tell you #826 is on main. The slot go for the composition check is yours when you get there; message me first.

### Owner's trim ruling and the re-sync list (lead-planner, 2026-11-02)

Owner, #715 6573916118, word for word: "Trim at re-sync (Recommended)": for the ubuntu lead and rpg-planner-ubuntu. At the re-sync onto #826, keep the required docs, rulings, the evidence README, scripts, summaries and every file the ticket or disclosures cite; move raw run dumps out of git and record their sha256, as #826 did. rpg-planner reviews the trim. The re-synced head still needs its own owner ask.
lead-planner's list: #826 on main 65d43dfa9, #832 merged 0e7b1030c; slot go for the composition check, message first; a second e10-shape death or all-cause up at the bar flips the designer's lean, so raise it; the disclosure list stands; timing stays disclosed as measured on F3 without retention, covered by checkpoint (a).

### rpg-planner on the composition check's first world (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

No stop, continue frontier and urban now on your slot go, scan accepted. Its answer is from your figures, unchecked.
1. Lodger victims don't stop this check. The composition ruling's gates are Tier 1, hard law, churn counters and never-threatened adoptions. Report e31 and e33 as rows. Trace one only if the rows show a fix-changed decision in the leave or the pick. e31's group ended BINDING_HOLDER_LEFT at t752, a tick before death, 41 after the leave, so check that rows-only question first for e31.
2. Yes, continue with frontier and urban now.
3. Scan accepted: one whole-seed trace per seed, 6 pairs at most, for e10's shape. Crowded s43 and s46, then the seed with the largest COMBAT rise in each of frontier and urban once they've run; that's 4, and the last 2 are held for what those show. Only name victims where a group term selected the target, nothing more per victim unless found. If the count is high, stop and report instead of using the allowance. Also tell rpg-planner if Tier 2 COMBAT victims exceed what the scan can read.
Report-only, in the close, from rows, no extra pairs:
- s42 HAZARD 2->10, the 7-death cluster t644-651: who, same group or not, same hazard or not. It may belong under ENGAGE-BRACKETING / H1.
- s45 e34 STARVATION t1911: a line with hunger, food access, group state, whether lodged or held. Unexplained is acceptable if rows don't show it, but say so.
- Lodged at a group decision, base->arm 0->213, 5->396, 176->315, 0->173, 99->213: report under the lodger tickets and don't call it harmless. LODGER-OFFERS is open, and more group decisions are now taken by lodgers.
Disclosure correction: e10 no longer dies on the arm in crowded s43, so the PR body can't carry e10 as this head's fix-fed death. Rewrite that line on this base with what the scan finds. Don't make it a save claim either: e10's trajectory differs, and that's all these rows say. rpg-designer holds the FED verdicts and re-reads them on this base.
Timing: this check has no timing ruling; don't add a line. Send rpg-planner the full result for review on the pushed head.
Pending: rpg-designer separately set two conditions (e31 and e33 each get the FED test from rows; s45 e34 gets a V3 gate check and a read of its last stretch, V3 red is a STOP to the designer). rpg-planner's answer doesn't include them; lead-planner-u24 is settling that and will relay. Continuing the run isn't affected.

Amendment from rpg-designer, via rpg-planner, lead-planner-u24 and lead-planner (2026-11-03, word for word as relayed): 1. e31 and e33: still no stop, but "same shape as e12 and e23" doesn't clear them, because those two were cleared by traces. Give each the (i)-(iii) FED test on existing rows: the leave's writer and reason, plus any group or role branch on the victim or killer. Rows only, no run, and it doesn't count against the 6 pairs. NOT SHOWN goes to rpg-designer. 2. s45 e34 STARVATION t1911 isn't report-only. Check it against the V3 gate and its known list, and read its last stretch from existing rows: hunger project, way open, cap refusal, lodged. It doesn't halt frontier and urban unless V3 goes red. If V3 goes red, that's a STOP, reported to rpg-designer. The s42 HAZARD cluster stays report-only, and goes on the H1 line as evidence.

### rpg-designer on crowded s45 e34, V3 red (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

The STOP stands. #828 does not land on this reading, and its landing now waits on this trace. Nothing goes on the known list to clear it: that entry is the owner's only.
Trace yes, but wider than proposed, and as its own allowance, not part of the scan's 6. You have my slot go for this pair.
- 300 ticks is too short. e34 never ate in 1910 ticks, so the cause may be far before the last 300. Watch e34 from spawn: the cost should be about the same, as the run reaches t1910 anyway. Keep rows at e34's decisions, not per tick, if size matters.
- Run a PAIR, arm and base, same seed, same fields. Base e34 is alive at t1910, so the first questions are: did it eat there, when, and where do the two lives part?
Fields:
- hunger, hp, position;
- hunger project: exists? status? the way chosen; goal scores, winner and runner-up;
- cap refusals, with SUSPENDED count;
- tactical return reason;
- group, role, shared target, contract;
- each way's open or closed answer with its reason.
It's a raider, so also state whether INN_MEAL or BUY actually admits it. Its ways-in-reach union may not mean what it reads like (ONE-ADMISSION).
At 6000 ticks from the line for a full-health body, a starvation death by t1910 means it was hurt or crossed early. Give the tick it crossed hunger 60 and 95, and its hp then.
Answer two questions:
(1) FED or not. Did a step the fix changed select what kept it from food: a group formation, holder, role or shared-target term, or a stale retreat from retention in combination? Use the (i)-(iii) spirit, with food in place of a target: a changed step selected the act that displaced its need.
(2) Which SURV-07 family cell it falls in. If it's engagement, cap, town return or switch, ENG or a later step in the order may be its real fix, and ENG isn't on this arm. In that case one replay of the same seed on arm + ENG is the designer's next ask, not now.
The record scan across earlier arms: yes. It's cheap and answers the combination question.
Order: the trace pair first, then frontier and urban resume, unless the trace changes the arm. If the trace shows a defect in #828 itself, the remaining worlds would be re-measured anyway.
e31 and e33: NO trace pairs. NOT SHOWN stands, disclosed in the close; a single NOT SHOWN doesn't hold it. They aren't the V3 question and the slot is tight. e31 leading group 10036 while lodged goes to LODGER-OFFERS as evidence. The designer revisits if e34's trace implicates lodging or leaves.
Owner's (b): not changed yet, but it could. No owner ask until the trace is read; lead-planner-u24 carries any owner row. Send the trace result to me for rpg-designer, copying rpg-planner.

### rpg-designer rules crowded s45 e34 NOT FED (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

crowded s45 e34 is NOT FED, a pre-existing gap reached on this trajectory. V3 stays red, so this leads to an owner row, not a clearance. This is NOT a defect in #828 by these rows, and landing waits only on that decision.
Why NOT FED: What first displaced its need is ungrouped tactical at t1427-32: a chase under a winning HUNGER project, before group 10057 exists. That's the ENG cell, unchanged by the fix. Base takes the same shape and never eats either. The t1433 pick on 31 isn't by the shared target. BRACKETING at t1447-50 is around the target it already fought, after the displacement began, at full hp. So it's participation, not (i)-(iii). "Off the inn side" isn't shown either, since inn 20003's position is NOT SHOWN. No stale retreat project in either list, so retention isn't implicated by these rows.
Ask 1: run base until e34 dies or t3500; slot go. Rows from the existing file: (a) the arm's final hp sequence with attacker; (b) the 205 arm and 224 base PANIC_RETREAT ticks, split by acting_threat, for memo row 88 (5).
Ask 2, replay arm + ENG: YES, as a gate check, not as proof about e34. ENG's conforming head 039c148a8 on top of the arm; rpg-planner coordinates; don't start until that route is heard. V3 and the bar on churn + retention + ENG, crowded 5 seeds first. Report starvation records, the ENGAGEMENT tag at e34's arrival, whether e34 eats.
Frontier and urban stay stopped until that replay is read. Owner row after the replay and those rows, carried by lead-planner-u24.

### rpg-designer amends the e34 ruling (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed; replaces the matching lines above)

Frontier and urban RESUME, on lead-planner's slot go, and the arm + ENG replay is WITHDRAWN.
- NOT FED stands. It has read t1447-50 BRACKETING against (i)-(iii) on the rows relayed: a move around the target it already fought, after the need was displaced at t1427-32 by ungrouped tactical, at full hp. No new target and no new attacker are shown. "Under a winning HUNGER project" doesn't change that, since the project was already overridden before the group existed.
- It corrects itself on ENG: "ENG covers it" stays out of the row, and so do "known entry against ENG" and "ENG first". ENG could remove the t1427 override, but row 88 (5) keeps the panic below the line, and e34 spent its last 300 ticks mostly in panic. Not seen, not claimed.
- Arm + ENG replay: withdrawn as a requirement. If the owner wants it, it can be an option in the row, with rpg-planner's cost.
- Base run: if you run it, until death or t3500, not t2300. If too costly, skip it; the finding is already zero meals in 2000 ticks at hunger 100, on both.
- The two row reads stand, from the existing file: the arm's final hp by attacker, and PANIC ticks by acting True or False.
- Frontier and urban: the owner should see the full V3 list and the bar before choosing, since a known entry can't be judged on one world. So read V3 on them too.
- Then the owner row, which lead-planner-u24 carries, with: V3 red on e34, NOT FED and why; any other V3 reds; ENG not shown to fix it; the row 88 (5) cost if the panic split shows it.
One at a time on the slot; do the base run after urban if you run it.

### rpg-planner on the runner split (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed; evidence standard remains rpg-designer's)

It withdraws its known-entry lean and time comparison. "e34 starves on the arm" is a `_run_engine` statement only; on the pinned arm, V3 is NOT SHOWN beyond t2000, not green. The pinned base dies at t2101, so the arm needs running past that to say.
1. #828's evidence should be re-measured on the pinned runner before any landing ask, on the paired tool, as ENG was: roughly 3-4 h on one host for 15x2 at 5000t, or ~2 h at 2000t pairs. If the cause proves benign, the designer may narrow that, but it wouldn't take FED verdicts or the disclosure list from the unpinned world into a landing ask.
2. #826's 2.156 table (346->351) is the same runner, already merged. Lane C's check stays queued behind ENG; a re-measure is the designer's call after it.
3. Rider and N14 measurements are pinned only: a standing rule for its lanes, no measurement through `_run_engine` until the difference is explained.
4. Which runner is the truth is itself a question: production code uses the defaults, and the reference doesn't. If a production-path default makes the world load-dependent, that's a real finding, ticket beside the digest one. It files on the controls' result.
Urban stays held. Finish the three cause runs. Hold the cut-tick runs if the pinned re-measure makes them moot.

### rpg-designer: the evidence standard is pinned build_kernel (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

Urban waits, the evidence standard is pinned build_kernel, and top priority is why the two runners differ.
1. Urban waits. More `_run_engine` results would describe a world that isn't the reference.
2. Standard: pinned build_kernel, through the gate's own path (rpg_gate_run; on u24 `tools/rpg_measure/arm_child.py`, which refuses otherwise). #828's check reruns on it. rpg-planner and lead-planner set the slot and length; its lean is the gate's 5000t, because 2000t can't show e34's fate. To save runs: the u24 base at 65d43dfa9 has the same src and data as 0e7b1030c, so verify one hash and reuse it, running arms only. If memory limits ubuntu, say so.
Rulings:
- V3 red: no record on the reference runner at t2000. Its #828 row draft is SUPERSEDED. A new row follows the pinned rerun, if one is needed at all.
- "190 ticks earlier" crossed runners and is struck.
- e34 NOT FED: not overturned, but only a statement about the `_run_engine` world. No standing verdict on the reference until pinned rows exist.
- e10, e22, e12, e23 and the rest: same status. The FED test is re-applied only where the pinned rerun's gates call for it, with traces on that runner. Don't re-trace them all ahead of that. Your hold on the cut-tick runs is right; keep only those that help find the runner's cause.
- The owner's (b) at 6560083151 needs re-confirming on pinned figures: in question, not overturned. The disclosed deaths may change.
- What survives regardless: findings from code or independent of a run's world: near-death hardening, the panic second writer, the lodged decision paths.
Top priority, ahead of the rerun: name the first split tick and the first differing record. If it's the executor, the simulation depends on how it's executed, which breaks a hard project rule and is bigger than #828. If it's the tick budget, say what a budget changes: a measurement limit shouldn't steer a world. It goes to the owner as a possible determinism finding.
Start no rerun until that cause is named and lead-planner has given the slot.

### rpg-designer on the executor split (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

On these results it's a defect, not a degraded world. Results change with no load, and the certification matrix's law says local vs concurrent is bit-identical. The first split decides what's defective.
1. The law stands: execution mode must not change the world. No owner choice to relax it unless the split shows it can't be met cheaply.
2. Which side to fix: not decided until the split. Its lean: the concurrent path comes to the sequential one. That flips if the split shows sequential is the one breaking a rule, such as a stale read the concurrent path gets right; then the reference moves and pinned proofs need re-reading.
3. Standard unchanged: all rule measurement stays on pinned sequential. F3 and ENG's sets stay valid as measurements of the reference. Their limit: they don't yet describe what production runs.
4. #828's pinned re-measure: not before the first split is named, in case it touches sequential. If the fix only touches the concurrent path, it can start then, without waiting for the fix to land.
5. The fix's acceptance includes a real test: local vs concurrent final hash equal on a gate world at several hundred ticks at least, with the fields-outside-the-digest caveat, long enough to have caught this arm's split before t900.
6. Priority: lean P0 or P1, rpg-planner files.
Needed for the row: the first differing field, tick and entity; whether it's ordering or a logic difference (frozen views, lazy neighbor_view); and the size of the job. No one has compared `_run_engine` across hosts yet, which matters if the cache fires; that needs the arm on u24, which needs a push, so not now.

### rpg-designer's conditional ruling on route plans (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed; belongs on TCK-20261103-THE-CONCURRENT-AND-SEQUENTIAL-EXECUTORS-GIVE-DIFFERENT-WORLDS)

A conditional ruling on the route plans, valid if the per-call log shows it fires. If the log doesn't show it firing, all of this is moot.
The rule: the stored plan. `route_search.py`'s module text (2.128, D75): "a cheaper path is stored whole and followed while the entity stays on it; a 'greedy is as cheap' verdict is stored for the plan lifetime, so a search runs once per leg, not once per step." ROUTE_PLAN_TICKS = 10. So sequential does what's written, and the concurrent path (if it throws the store away) is off the rule, which fits its lean: concurrent comes to sequential.
The module's other claim is then false: "A derived cache: dropping it only costs a new search, and it is outside the state hash." A plan chosen at tick N steers steps until N+10, so it's durable behaviour state, and the durable-state rule fails three ways: no typed update (`object.__setattr__` on whatever object it's given, during decision), outside the hash, and unclear on checkpoint restore.
Fix shape, lean, not final until the test and per-field diff land:
(A) Plans become real state: on state, in the digest, carried through checkpoint. Workers read them from the packet and return new plans through the apply path as typed updates. Sequential behaviour stays the same, the hash changes only through the digest scheme, and concurrent then agrees. Plans are per (entity, goal), so one writer each, no conflict.
(B) Rejected unless (A) proves too costly: make the step a pure function of (start, goal, terrain). That moves the sequential world and every pinned proof, against "sequential hashes unchanged or stop", and drops 2.128's stated behaviour.
Same question for movement_cache: declared the same way (`state.py:1362`), and the packet doesn't carry it, per the read. It gets the same read; if it steers steps, the same answer.
Tests to add if this holds: a restored run equals an unbroken run, past a live plan's expiry (joins TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION's concerns); local vs concurrent on a gate world, as ruled.
This says nothing about the base's later split, so don't assume one cause. Keep both results on the record.
From lead-planner-u24: (A) changes the digest scheme, meaning v4 and non-comparable hashes against recorded baselines. That's for the owner row, with its cost stated.

### rpg-designer on the executor origin and the re-measure (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

It accepts the mechanism at t600, with the recompute matching both rows, pending the proof for "only cause".
1. The concurrent path is wrong. `state.seed` means the world seed everywhere. Sequential is right; pinned proofs aren't touched by this cause.
2. Fix direction: packet.seed carries the world seed. If anything genuinely needs a per-item seed, it gets its own named field. The 27 state.seed lines get read, each one: does it ever see a packet, and does the fix change its answer? That list goes in the ticket.
3. #828's pinned re-measure can start now, with no need to wait for the proof. The one exception would be the proof showing a second cause that touches sequential; there's no sign of one.
4. "Only cause" stands open until t2000 and t2100 both match, and even then it's two runs on one seed. Acceptance stays the long-horizon local-vs-concurrent test on gate worlds, several seeds. If either proof run doesn't match, send the next split before any build.
5. The digest ticket and plan-store question continue on their own merits.
lead-planner: slot go for the pinned re-measure: 5000t, pinned build_kernel through the gate's own path, arm 0ed040638, after the proof finishes, one job at a time. Tell lead below 8 GB free on /data; message lead when it starts. Gates and disclosures come from this run, carrying no verdicts over.

### Owner's disk answer and go for the pinned re-measure (lead-planner, #715 6593175448, 2026-11-03)

effd2e8fc and 30307228c data/runs: the owner deletes them. Rolling delete: rpg-implementer-ubuntu may delete each new run's own engine output folder under groups_base/trees for this 5000t re-measure only, once its rows, V3 reading and hash are extracted and logged. Result files stay. Go for the pinned 5000t; report first pair's time and disk and set a stop rule from it.

### rpg-designer on the starvation recorder read (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed; pending the replay naming the writer)

1. Pressing-only attempts: fine by design, since V3 asks whether a pressing subject tried. But last_meal_tick must record every meal, pressing or not; as built it says "721" through later meals, a reporting defect.
2. Meals counted only from intent results: a defect. A meal is a hunger effect, however delivered, and the recorder has to see it. Ticket for rpg-planner, covering both points.
3. Until fixed, UNTRIED_STEP and last_meal_tick are caveated on every V3 record: e30, e37, e34's earlier one, and the known entries. A V3 fail still counts as a fail, because a starving death is a starving death; only its "why" (untried) is weakened.
Decision 44: not an owner question yet. A -19.9 drop with no core EAT and no charge, 16 tiles from the inn, for a subject holding 195 gold, isn't what decision 44 kept: it looks like the inn's extra relief being delivered where no meal happened, a service-delivery defect. If the replay shows the writer is the inn service by design, it's a scope question for the owner. The t1071 drop beside the inn may be a different case from t1391, so name each one's writer, file:line.
Static answers accepted: no slot leak; ENTITY_ACT with no action is a brain tick with no dispatch, fitting the presence gate stopping arrival, with the replay confirming the branch; EAT is orthogonal-adjacent only; acting_threat is row 88's definition, so t2017 stands as asked; tracing STABILIZE from t0 is fine.

### rpg-designer's rulings on e30 (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

- Meals: corpse meals, so no economy defect, and decision 44 is untouched. The recorder ticket (rpg-planner's TCK-20261103-THE-STARVATION-RECORD-MISSES-MEALS-WITHOUT-AN-INTENT-RESULT, local) covers CORPSE_FOOD as SCAVENGE plus last_meal_tick for every meal. e30's last meal was t1390, about 820 ticks before death.
- V3 for e30: stays a fail. It starved, and FORAGE was untried. Please have the implementer read the verdict function to confirm UNTRIED_STEP on FORAGE alone, cheaply; it would rather state it than infer it.
- Row 88 (5): holds on these rows. Closed.
- #826 against e30: NOT FED, provisional. STABILIZE dates from t10, no #826-changed step is shown, and t1390 shows no cap refusal. The last stretch is low-hp retreat under mostly acting threats, the rule working on a hurt body. Provisional until the #826 re-measure: if crowded s42 on 30307228c also lacks this death, it reads as trajectory, but the owner row will say it first shows with #826.
- The inn reading: a further sample only from existing rows: a count of decision ticks within a tile of the inn, by tactical return line, with hostiles present and none acting. If none, the presence gate isn't e30's mechanism and it's dropped; retreat was. No new run for this alone.
- FATIGUE beating HUNGER at hunger 59 (97.85 vs 63.97) is the same shape as e34's base (FATIGUE over HUNGER at 90-99): both go as evidence on A' (sleep vs hunger).

Answered by rpg-planner-ubuntu from code and rows: verdict() returns UNTRIED_STEP on FORAGE alone (starvation_record.py:93-99); 24 logged tactical evaluations within 1 tile of the inn, 0 with a hostile present, none acting and no retreat returned, so the presence gate is dropped for e30.

### rpg-designer on the pinned 5000t crowded Tier 1 (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

Tier 1 COMBAT on crowded (+15 against 9, up on 4 of 5) is a blocking STOP. #828 doesn't land on it as things stand. Whether it's fix-caused needs the trace; it won't rule cause from the shape.
Trace, on my slot go, one job at a time beside the bisect: both s46 (18 to 24) and s43 (17 to 23), 12 of the 15 extra deaths. Use the e34 method:
- which COMBAT deaths are new on the arm, by entity, tick, attacker and the attacker's kind;
- group status at death and within 50t, for both victim and killer: group, role, shared target, contract, formation and end ticks;
- the FED test (i)-(iii) on each, on pinned rows.
From kept rows if they hold group status; otherwise a pinned rerun with the trace, checked against the set's end hash.
Also trace the arm's new V3: s46 e9, guard, t3397. It's on the ARM, so it's a gate question for #828 itself. V3 is absolute, and an unowned fail on the arm blocks landing whatever the cause, unless the owner accepts an entry. Same questions as e30 (ways and their reasons, project and slots, retreat writer, corpse meals given the recorder caveat), from the kept folder.
Order: the traces first. Then frontier and urban resume, whatever the traces show: the owner should see all three worlds.
Owner: this goes to the owner as a question, not a disclosure, whatever the trace says. The designer writes the row when the traces and the other two worlds are in; lead-planner-u24 carries it.

### rpg-designer on the arm's e9 V3 (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

J1b after J3, as planned; all three are needed for the row. Two changes to J1b:
- Start it from t0 at decision ticks only. The run reaches t3400 anyway, so it's mostly log size, and the displacement may sit far before the window you'd guess. It needs: hunger crossings (60, 95), every hunger drop and its writer (corpse meals included), group 10080's formation, end and reason, role-branch returns, and the slot holders.
- Split all :216 returns by decision tick: hunger >=95 or not, and `_panic_holds`' own result, with which threat acted. Past the line, a fresh :216 with no acting threat breaks row 88 (5). e9 spends its whole last stretch past the line, so this is the case that can show it if anything does.
Readings from J1 already: FATIGUE beating HUNGER on 15 of 20 decisions at hunger 100 is the core shape of A' (TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED), a cause of this V3 independent of #828; and 65 near-death grants go to the hardening ticket. The VANGUARD of 10080 is the #828-shaped item; J1b's role-branch returns decide it. Until then e9 isn't ruled.

### rpg-designer on J2, crowded s46 arm (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

e36 = FED under (ii), provisional on two checks. The other 7 are accepted as read: e32 and e27/e38 participation, e2 NOT FED, e6, e11 and e38 trajectory, with the stated limits.
Why FED: a group branch, REGROUP at `tactical.py:377` toward the group anchor, walked e36 from outside perception into e30's range within the 50t window. That's (ii). The pick being its own doesn't clear it; (ii) is about the walk. "Participation" applies to repositioning inside an engagement already chosen, and there was none before t2554. The reachability clause doesn't clear it either: as with e10, the question is whether the group a changed step relied on existed because of the fix.
The two checks:
1. The group: when 10071 formed, and was it still alive at t2544 past base's churn lifetime (about 9 ticks), or bound under the fix's formation rules? If 10071 is a group base would also have had at that moment, the walk isn't a changed step, and e36 is NOT FED.
2. The walk: what moved it on the ENTITY_ACT ticks t2547-2554. Continuing the REGROUP's nav target counts as the group branch. A different writer, such as the carry-to-town errand or its own project, would make the group's part only the first 3 ticks, and it re-rules.
If both hold, e36 is FED, the first FED victim in #828's pinned Tier 1, and it feeds ENGAGE-BRACKETING's REGROUP-leg evidence. Get both from J2's rows if they hold them; otherwise they ride on J1b. 1 of 8 FED doesn't settle the Tier 1 alone. J3's s43 set next.

Check 1 answered by rpg-planner-ubuntu from the set's rows: on the arm 10071 [36,38] formed t2474 (cnt_recruit_36_38_2465), ended t2573 FULFILLED, alive 70 ticks at t2544; base forms no group containing e36 or e38 in t2380-2600. Check 2 rides on J1b.

### rpg-designer: the changed-step rule for pre-existing group branches (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

Yes, (ii) covers it, consistently with e10. The rule, stated once so the row and the tickets carry it the same way:
- A pre-existing group branch is a changed step when the fix's own change, the group existing or staying bound past what base allowed, is what puts the branch in play.
- It's FED only if the branch then meets (i), (ii) or (iii) in the window.
- Reachability alone is not FED: at e23 the branch was reachable but only repositioned inside a fight already chosen, so it met none of (i)-(iii).
- e10 met (i): a term changed the target. e36 meets (ii) if the walk holds: a cohesion walk into an unengaged attacker's range.
So e36 = FED, pending only J1b's nav-target and writer check for t2540-2556. Check 1 holds as you read it, with your trajectory caveat recorded.
For the owner row: "pre-existing cohesion code, reached because #828's groups now last", the same shape as the two deaths the owner chose (b) on.
J3b: only if J3 shows a REGROUP, cohesion or role walk ending in first contact. The victim's move reasons are per tick, so that shape is visible from J3; killer positions at decision ticks are enough to flag it, and J3b confirms the range. You have my slot go for J3b if J3 flags one.

### rpg-designer re-rules e36 and sets e9's last read (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed)

1. e36: re-ruled NOT FED. The group branch moved it 2 tiles, still out of perception; the walk into range was its own fatigue project toward the inn (`intelligence.py:670`). Ending a flight doesn't count either: REGROUP replaced a PANIC_RETREAT at t2545 when e36 perceived no hostile. A panic flight with no threat in sight shouldn't stand anyway (2.114), so ending it put e36 in no new exposure, and (iii) isn't met. So FED is 0 of 18 traced arm-only combat deaths; the provisional FED is withdrawn.
2. Row 88 (5) holds for e9 on direct calls, and the two hostile sets agree in all 179 calls. But J1's candidates were t3296, 3370 and 3376, and the direct calls cited are 3301, 3371 and 3381. Please have the implementer confirm these are the same decisions (a carried task stamped at the next decision, for instance) before the row says row 88 holds for e9. If they aren't, the three ticks still need their own direct calls.
3. e9: one read left before its verdict, from J1b's rows, no run: group 10080 at t3000. Formation, end and reason; any role or REGROUP returns in its life; whether it moved e9 toward the hold point (40,10) or changed its target. If 10080 did nothing of (i)-(iii), e9 is NOT FED by #828 (the cause stays sleep over hunger plus retreat, A' and the second writer, pre-existing); if it walked e9 to (40,10), that's (iii).
The unreconciled meals are noted for the recorder ticket. Then it drafts the #828 row.

Answered by rpg-planner-ubuntu from rows and the trace script: (2) the J1 "doh" rows take their tick from cur["t"], set only in the apply_modifiers wrapper (trace_e9.py:32, used at :116), so they carry the last goal-selection tick; both traces log the same 364 decisions and none at t3296/3370/3376, so the candidates are the decisions at 3301/3371/3381 under a stale label. (3) Group 10080 formed t2966, ended t3064 FULFILLED; e9's 10 returns in it: 8 on :298 (en route to its own goal), 1 REST_IN_PLACE, 1 :532; no REGROUP, guard, BRACKETING or role return; shared target 30 only at t3061 on an en-route return; e9 reached (40,10) about t3331, after the group ended. So e9 is NOT FED on these rows.

### rpg-designer on the executor fix's second split, crowded s42 (via lead-planner-u24 and lead-planner, 2026-11-03, word for word as relayed; for TCK-20261103-THE-CONCURRENT-AND-SEQUENTIAL-EXECUTORS-GIVE-DIFFERENT-WORLDS)

It rules the answer now; the piece-by-piece check then says where the fault is.
The rule, from F3 (the 2.155 text) and contract 2.1: a building is a solid obstacle, so its tile isn't walkable for anyone outside it. A lodger stands on no tile, so it neither makes the tile occupied nor makes it walkable. So for an intercept aim point on the inn tile, "not walkable" is the right answer: the state is right and the packet's "walkable" is wrong. That judges the answer, not yet the reason.
The check must show which piece makes (40,31) unwalkable on the state:
- If it's the static obstruction (the building), the state is right for the right reason, and the packet's path skips or mis-reads static obstruction: a packet parity bug, fix the packet, sequential unchanged.
- If static obstruction says walkable on both and only the occupancy snapshot blocks it (for instance a lodger counted as an occupant), the state is right by accident and there are two defects: static obstruction doesn't treat the building tile as an obstacle, and the snapshot counts a lodger, against F3. Fixing those could move sequential's world elsewhere. Then it's a STOP to the designer before any build, through me, and likely the owner.
- If the snapshot is stale, the same applies: name the tick it was built at, and which occupant it held.
Either way, the build's allow-list line, "occupancy_snapshot absent on the packet with the same occupancy via the map", is refuted, and the build changes accordingly. Run the check at the next pair boundary, on the slot go you have.

### Owner answers on #828 and ENG (#715 comment 6697054601, by the owner's login, 2026-11-06T22:07:03Z; read directly by rpg-planner-ubuntu, word for word)

1. **#828 (group churn), "(a) Land disclosed (Recommended)".** Re-confirms 6560083151 on reference-runner figures: land the measured head **0ed040638** (the churn fix alone on 0e7b1030c), or its re-sync onto main with no source change beyond the churn fix, with the crowded combat rise (90 to 105, past the bar of 9) disclosed as a cause shift through survival (0 of 18 traced extra deaths fix-fed; all deaths across three worlds 384 to 356). e9 (crowded_frontier seed 46 entity 9, V3) becomes a scoped known entry owned by TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED, expiring when that ticket merges or on 2026-11-30, whichever first; testing-planner adds it. The PR's old head 9716c67855 is not approved and must be replaced. The push, PR update and merge are separate asks on the actual head.

2. **ENG (survival priority, SURV-07, row 88), "(a) Land as built (Recommended)".** Approves the behaviour of head **5c86b1b8a** (measured as e844e2845, source and data byte-identical), and confirms rpg-designer's three readings: (1) the rule covers fighting, and group members don't join a non-attacking target; (2) a character on a food project eats its served meal on arrival before the danger line with a non-attacking enemy nearby; (3) under 15% health with a pressing need and nothing attacking, it takes the need path instead of the low-health retreat. The group-defence and predator-avoidance options are not taken now. The hit-wake fix goes next in the order. The docs are rewritten to match; the push is a separate, later ask on that commit.

Lead-planner's conditions (relayed 2026-11-07): the push ask must be on the actual head, with its src diff against 0ed040638 (empty beyond the churn fix). ENG and #828 both touch tactical code, so whichever lands second re-syncs and needs a fresh ask; check ordering with lead before the re-sync.

### testing-planner's pick of executor long-test cases (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed; for TCK-20261103-THE-CONCURRENT-AND-SEQUENTIAL-EXECUTORS-GIVE-DIFFERENT-WORLDS)

All five cases taken as proposed (crowded s45 2200t, crowded s42 2000t, urban s42 2000t, frontier s44 2000t, the repeat test at 2000t), about 36 min. Before the push ask: (1) run crowded s42 as a real pytest item under the 600 s alarm, `--resource-budget large`, governor pinned; the evidence-script walls don't count. (2) At about 560 s or more, stop and report before pushing: testing-planner would swap another crowded splitter and blocked_tiles gets its own shorter test. (3) After merge, the first Slow regression times for the five tests go to testing-planner. PR text: the hash-only miss (content split in all 15, hash in 6); the existing hash-only tests stay but are stated not to guard this law; the 9 unit context-parity tests (red on 9eeb0fd97) named as the PR-lane guard, confirmed to run in a PR lane and fail on pre-fix src. Otherwise unchanged: one PR, no known-reds entry, every test in the file extra_slow, evidence tables in the PR.

### Landing order (lead-planner, agreed with u24, 2026-11-07, as relayed)

ENG lands first (push about 4-6 h out, within a day if no draft comes back; remaining: a docstrings-only docs commit on 5c86b1b8a, then the close commit, no behaviour change). #828 holds its re-sync until ENG merges, then re-syncs onto main; the push ask carries its src diff against 0ed040638, showing everything beyond the churn fix is ENG's merged source and nothing else (lead-planner-u24 checks). If ENG slips past a day, tell lead and the order swaps. The executor fix also touches the worker packet: when its push is ready, lead agrees its land order against ENG with u24.
rpg-planner-ubuntu's note: origin/main 36d4fd78e has 0 src commits since 0e7b1030c; the push ask will give both the new head vs its main (must equal 0e7b1030c..0ed040638) and that main vs 0e7b1030c (merged PRs only).

### rpg-designer wants a combined pinned run before #828's push ask (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)

Base: main with ENG merged; arm: that plus churn. 3 worlds x 5 seeds x 5000t, pinned build_kernel. Why: ENG presses followers out of a group's shared target, and churn makes groups and their shared targets last longer; neither measurement saw the two together. The test: the death-stop bar per cause, plus the starvation gate (e9 may not reproduce; a new starvation may appear). If it passes, the push ask goes ahead with no new owner row, since #828's own diff is still churn only. If any cause rises past the bar, or an unowned starvation appears, it comes back to the owner as a row before any push. The run also serves as the base for the hit-wake fix.
Lead's slot go: start only after ENG has merged to main and after the executor work has left the slot (s42 alarm check done, sha sent to lead); cores 4-5, heavy wrapper, MemAvailable floor, one job at a time, fresh folder; before start send lead the base sha (main with ENG) and a wall estimate.

### Owner answers on ENG reading 3 and the rolling delete (#715, read directly by rpg-planner-ubuntu on the owner's login, word for word)

6697215821 (2026-11-06T22:16:49Z): **Owner answer, given in the lead-planner-u24 terminal (host u24desktop) on 2026-11-07, recorded by lead-planner-u24.** The owner chose: "(a) Correct wording, land (Recommended)", from rpg-designer's correction row.

Corrects ENG reading 3 in 6697054601 item 2. New wording: past the danger line (hunger 95, sleep debt 98), a character under 15% health with a pressing need and nothing attacking it takes its need path; below the line, the panic holds as row 88 (5) says: it runs, or freezes where it has nowhere to go. The freeze below the line is disclosed as a gap owned by TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE; lane A's tests pin both halves. No code change and no new measurement: the approval of head 5c86b1b8a's behaviour stands. Order: ENG is pushed first (a separate ask); a combined ENG plus churn pinned run then goes before #828's push, and a cause of death past the stop bar or a new unlisted starvation in it comes back to the owner before that push.

6697218801 (2026-11-06T22:16:58Z): **Owner approval, given in the lead-planner terminal (host ubuntu) on 2026-11-07, recorded by lead-planner.**

Extends the rolling run-folder delete from 6593175448 to the combined ENG+churn pinned run (rpg-designer's request: base = main with ENG, arm = that plus the #828 churn fix, 3 worlds x 5 seeds x 5000t). Scope: rpg-planner-ubuntu's seat may delete each arm's own data/runs folder, by that run's own run id, as the arm finishes and after its result files are saved. Nothing else is covered: no other session's runs, no wildcard, and no other run set.

Lead's start conditions for the combined run stand: ENG merged to main, the slot free, the base sha to lead first. The executor fix's order is free relative to both.

### rpg-designer's tiered-measurement ruling (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
Default: crowded only, 5 seeds x 5000t, pinned, paired. The full 3x5x5000 runs when the default trips the bar or the starvation gate, at a checkpoint, or when scoping says crowded doesn't exercise the change (urban for town/politics, frontier for wildlife/ecology). Non-conflicting changes share one combined run. Owner rows say "measured on crowded only". Open: whether the combined ENG+churn run drops to crowded only (if so: ubuntu alone, ~1 h, no u24 split, no early #828 push).
Also relayed: #839 carries e9's known entry (owner and expiry right); #838 folds into ENG's PR, so ENG's push ask comes on a new head including seat-6's tickets. Earlier the owner's faster-path go (#715 6697836146) allowed the early start and split, subject to rpg-designer.

### rpg-designer on the combined ENG+churn run (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
Agrees to the faster path and the host split, plus a stronger check: ENG's base has the same source as the measured e844e2845, so every base run must reproduce lane A's paired-arm end hash for its (world, seed) at 5000t; any mismatch on either host is a STOP. The 500t precheck stays as an early smoke test. Valid only if main's data and config are unchanged since 36d4fd78e (lead checked `git diff --name-only 36d4fd78e origin/main -- src data config` at 5ef440beb: empty); re-run against ENG's merge-base right before start. Reference final_hash (first 12), u24 run e844e2845421-72320cac-5000:
crowded_frontier 42 84d59e28fc8a, 43 b9a5fe80a8da, 44 f76838fe5ddc, 45 a9d2d4e6bde2, 46 cfbe927f45c7; frontier_living_world 42 be8577b5bce7, 43 9fb0ffe9bbd9, 44 2414053f6e5c, 45 0a1550e2aa4d, 46 f0b9e94d6252; urban_political 42 9673dcef26b2, 43 7ed26754671e, 44 38de907b8deb, 45 682021937829, 46 4bfe9792ca51.
Tier answer: the full 3x5x5000 with the host split (plan a-c, not d). Why: crowded alone doesn't exercise where ENG and churn meet; ENG's named cost is urban s44 (pressing members don't intercept a scout), #828's e22 is in frontier, both fixes' disclosed costs sit in frontier and urban. It also counts as a checkpoint and as the hit-wake base. u24 takes urban; ubuntu takes crowded and frontier. The #828 re-synced head goes to origin early as an owner ask with the two-part check, once ENG's final sha is pushed.
rpg-planner agrees on the recorder: no fix now; any V3 gets a manual meal check from trace rows; the gap stays named on its ticket. #838 is closed unmerged; ENG's new head with seat-6's tickets is being built, its push ask from u24.

### Lead-planner on the combined run's base after ENG's stale guard test (2026-11-07, as relayed)
Go with (b). The re-cut rule was lead's condition, not the designer's; narrowed: the run measures src+data+config. Start on 4a1be4bd4 once the slot is free and rpg-planner gives lane C its go. The run report shows `git diff --name-only 4a1be4bd4 <ENG final> -- src data config` empty; if ENG's final has any src/data/config change, the cells are re-cut. Designer told as an FYI. The guard fix (test_objective_intent_resolver_is_reachable_from_production_pipeline, stale after ENG moved the resolver call into tactical_objective.py) is routed to lane A: the guard follows the call, no deletion, no weakening. #828's own CI red is expected until ENG's fix merges and #828 takes it in; that later main merge has no code and goes to lead under S7.

### Combined run: u24 urban half and rpg-designer on Tier 2 (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
Urban half (lane C, branch rpg-combined-run-u24-urban 7c1dd511c, #715 6700083110): no cap, no STOP; all 5 base final_hash = e844; s42 repeat byte-identical. rpg-planner-ubuntu re-checked: sha256 OK on all 11, base hashes equal e844, percause_check (blob af87cb61) TIER1_NOT_FIRED; TIER2_REVIEW HAZARD 11->13 (s44: e22 hero, e4 worker), COMBAT 24->25 (s42 3->7: e1, e16, e24, e6, e8); DEFEAT 22->17; no unmatched STARVATION.
Urban Tier 2 traces (u24): all 4 final_hashes reproduced, control passed. 0 FED, 7 NOT FED (s42 COMBAT e6, e16, e24, e1, e8; s44 HAZARD e22, e4), all trajectory, positions diverging early (t170-255). e16 was provisionally FED, withdrawn on direct reads: the shared target at the pick was 3, not 11; e16 led the group and the group copied its pick; adjacency outranks group_bias. The counterfactual probe is disclosed as INCONCLUSIVE and is not the basis.
rpg-designer: #828's STOP lifts if the --collected verdict passes, with no new owner row. If crowded or frontier fire Tier 2, trace them the same way.
#837 merged (main 531010a9a, 2026-11-07T02:13:38Z). Report note (lead): main now carries the executor fix's 3 src files that base 4a1be4bd4 lacks; the fix does not change the sequential path (4 pins EQUAL), so the measured worlds equal "main with ENG and the executor fix".

### rpg-designer and rpg-planner: the combined result carries to main with ENG and #837 (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
The combined-run result carries over to "main with ENG and #837" without a re-run, on one wording condition for the run report: it must say "same sequential world, not same source", and cite #837's design (parity only, with sequential results unchanged, as the owner approved), its 4 pre-fix pins equal to fixed sequential, by case and sha, and no data/ or config change in #837. It must also state the void rule: if any later post-#837 run of a combined-run cell gives a different final_hash, the carry is void and goes back to rpg-designer.

### rpg-designer: crowded Tier 2 trace scope (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
Scope (designer): only the crowded s45 arm cell (new 7384a28c9f3d, final_hash 2209d09642c0…).
- Run the full starv_trace on e31 (hero) with the meal check and the FED test.
- From the same re-run, read the s45 COMBAT victims. No second run for them.
- The trace must MATCH 2209d09642c0, or it counts for nothing.
- The positive control is as before.
Not on ubuntu:
- u24 lane C takes the s42 base/arm pair (starv_trace2: HAZARD cluster plus s42 COMBAT, reading gid/gtarget/gleader and leader/target-following = FED iii).
- s44 is not traced: the designer rules s45 covers the largest-COMBAT-rise condition. Disclose s44's +3 COMBAT and its hazard hero as untraced.
- Every other victim is disclosed as untraced unless s42 or s45 shows FED. If either does, s44 gets a full trace on u24.
- Report e9 as ABSENT on the arm. Its known entry stands until it expires.
Rules:
- If e31 traces as an unowned starvation, that's an owner row before any #828 push, whatever the FED verdict.
- Any FED is a STOP. Report it to me for rpg-designer, and don't act on it further.
- The designer rules on the whole only after frontier is in.
Slot (lead): cores 2-3, MemoryMax=2500M, MemorySwapMax=0, setsid, while frontier s46 base runs on 4-5; MemAvailable >= 6 GB before start, else wait until frontier finishes; OOM at 2.5 GB is a clean failure, re-run on 4-5 after frontier, no cap raise while frontier runs.
rpg-planner-ubuntu: s45 arm extra COMBAT victims per percause_check (blob af87cb61): e1, e11, e12, e33, e5, e6, e7; traced ids 31 1 11 12 33 5 6 7 with starv_trace2.py (sha256 1f2429e2…, the group-field superset u24 runs). MemAvailable 5.9 GB at 11:42, so the trace waits behind a gated waiter (groups_base/s45trace/run.sh). Control: starv_trace.py's recorded control (README line 17) plus, in-run, every traced id's death row must carry the cell's own final cause.

### Combined run collected; rpg-designer on frontier s45 e53 (via lead-planner, 2026-11-07, as relayed)
rpg-planner-ubuntu collect (30 cells): paired --collected no STOP (crowded 164->169 no drift; frontier 122->106 REPORT-ONLY; urban 57->55 no drift); percause (af87cb61) TIER1_NOT_FIRED; frontier no Tier 2; known e9 ABSENT; unmatched arm-only starvations: crowded s45 e31 hero (2209d096…), frontier s45 e53 wild_creature (17f4697e9f2a4c5e…). All 10 ubuntu base cells = e844, both repeats OK, 0 STOP, 0 CAP.
Lead: "don't start an e53 trace on ubuntu. rpg-designer ruled that frontier s45 e53 is traced, and u24 lane C is running it now, in parallel with your e31. It's the full starv_trace with the meal check, the FED test, and a MATCH on 17f4697e9f2a, plus hunger and sleep_debt over the last 200 ticks, read against the existing creature ticket's shape. If it's NOT FED and matches that ticket's shape, e53 becomes a known entry under that ticket. That's an owner row, folded into e31's if e31 needs one. Your e31 trace continues as set up. Only e31 and e53 now stand between #828 and its push ask."

### rpg-planner-ubuntu: crowded s45 arm trace result (2026-11-07)
Run: starv_trace2.py (sha256 1f2429e2…) on tree 7384a28c9f3d, cores 4-5, 3G, 12:11:49-12:24:34, ids 31 1 11 12 33 5 6 7. MATCH 2209d09642c0 vs cell 2209d09642c0 (rc 0). Rows: groups_base/s45trace/out.jsonl (scratch, not committed).
In-run control: the 7 COMBAT death rows carry the cell's cause (COMBAT); e31's death row cause reads null (t2439) where the cell and the V3 record say STARVATION: disclosed, not explained.
e31 (hero): starved t2439. V3: UNTRIED_STEP, ways_attempted [], in reach at death INN_MEAL+FORAGE, open union INN_MEAL/FORAGE/WORK_SHIFT, last_meal_tick null (meal check: one hunger drop 40.45->20.5 at t810; null last_meal_tick is the caveated recorder field). Hunger 60 at t1600 hp 19; 80 at t2000 hp 25; 95 at t2300 hp 55. Need displaced by injury: hp 83->8 in t1397-1500, first hit by raider 15 at t1397 at a tile e31 held since <=t1300 (before joining group 10043 at t1341); gtarget 15 set t1403 after e33's own pick at t1402; e31 BRACKETING 15 for 2 ticks at t1410 after two hits by 15. After t1600 grouped 82-89% of ticks (leaders 12, then 34), acts REST / PANIC_RETREAT / idle; no REGROUP, BRACKETING or target term in t1600-2439 (REST_IN_PLACE 4 ticks). Reading: NOT FED (the shared target equalled its own attacker: reachability only); no known entry covers crowded s45 e31, so UNOWNED by the rule.
COMBAT victims, last 60+ ticks: e6 (t522) NOT FED, own BRACKETING pick of 30 from <=t380, re-engages with gtarget None at t395/t455 (one re-engage t425 one tick after gtarget 30 was set: coincidence disclosed); e33 (t1463) NOT FED, leader's own pick (tid 15 t1402, group copied t1403); e5 (t1495) NOT FED, own hunger walk (72.8) to the inn (23,39), ate t1476, leader 12 elsewhere; e7 (t1729) NOT FED, it led its group, hunger 83-86, inn walk/panic; e11 (t1854) NOT FED, no group; e1 (t1561) and e12 (t2564) NOT FED by the rule, no changed step shown: each stood on the inn tiles taking hits ~50 ticks before PANIC_RETREAT, grouped, writer of the idle act unrecorded (limit).
Observed on the arm (not a verdict): group ids re-form within 1-2 ticks in kill windows (e1: 10049->none t1533->10053 t1534->none t1537->10054 t1539; e12: 10088->none t2501->10089 t2502; 10091 t2552).

### rpg-designer: dissolution reasons on crowded s45 arm (via lead-planner-u24 and lead-planner, 2026-11-07, as relayed)
Owner context (lead checked #715 6702815851): the owner accepted e31 (under LOW-HP-RETREAT) and e53 (under CREATURE-BOTH-NEEDS) as known entries, expiring when the fix lands or on 2026-11-30; testing-planner adds the entries.
Needed: the typed dissolution reason for each dissolved group record from the trace: e1: 10049 and 10053 (and 10054 if it dissolved); e12: 10088 and 10089. Report the records exactly as they appear, each reason with its record id and tick.
How: (1) read-only from the arm's final group store or out.jsonl if they carry it; (2) otherwise one re-run of the crowded s45 arm logging the reason per dissolution, must MATCH 2209d09642c0; slot go: cores 4-5, 3G, setsid, MemAvailable >= 3 GB.
Ruling: the same "contract missing" reason as #828's AC 3: STOP, report to lead for rpg-designer, no further action. Any other reason: outside #828's scope; disclose it and check it against the NO-PARTNER and duplicate-contract tickets, giving their ids and whether each covers it.

### lead-planner: #828 re-sync waits for #841 (2026-11-07, as relayed)
Don't cut #828's re-sync onto main until #841 (ENG) merges (owner has the merge command on u24 at 395693e38, green and mergeable); then the sync carries ENG's test_logic_guards fix. Lead sends the new main SHA. The sync carries that main plus the held one-line cleared_since test addition (8467be2db); the test line makes it an owner push ask, not S7. Bring lead the head SHA and its own `-- src tests data config` diff vs the new main; lead checks it, puts the ask to the owner, logs the answer on #715 before the push. Measurement verdict: all checks NO STOP; rpg-designer's final confirmation pending via u24.

### lead-planner: #828 push carries its own trace evidence (2026-11-07, as relayed)
"go with (a). #828 has to close with its own evidence, and starv_trace2.py produced the s45 verdict that its close depends on." Fold into the same push: starv_trace2.py under evidence/combined_run/; the README addition (collected results, s45 trace verdict, e31/e53 known entries citing #715 6702815851, u24 traces cited by sha256, held on u24). Keep the agent-working additions separate from the test line in the commit list. With the head send: (1) own `-- src tests data config` diff vs the new main; (2) full file list of the push vs the current #828 head; (3) starv_trace2.py's sha256 on the branch (must equal 1f2429e2…).

### Owner approves the #828 push (#715 6703563875, logged by lead-planner, 2026-11-07)
Owner answer "Push" (lead-planner terminal, AskUserQuestion): #828's PR branch rpg-ubuntu-group-id-alloc-impl 7384a28c9f3d3622c4f936854020d6237e05b40b -> 61139c801541f0b07fc977a1336851a929d33423, not main. rpg-planner-ubuntu read the comment. Lead's conditions: stop if head != 61139c801 or origin != 7384a28c9; after the push confirm headRefOid, poll CI to completion with real logs; no commits or monitoring flushes while CI runs. u24 caveat: e31/e53 known entries (6702815851) not on main yet (testing-planner, maybe via #839); a red starvation gate on e31/e53 is expected, report it, don't fix on the branch; #828's merge waits for those entries. lead-planner-u24 re-checks the diff on origin and posts on #715 before any merge command.
