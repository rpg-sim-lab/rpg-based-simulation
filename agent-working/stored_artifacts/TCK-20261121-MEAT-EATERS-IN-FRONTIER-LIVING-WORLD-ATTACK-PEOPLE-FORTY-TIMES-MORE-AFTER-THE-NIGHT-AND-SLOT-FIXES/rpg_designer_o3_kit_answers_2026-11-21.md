---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES
date: 2026-11-21
tags: []
---

# rpg-designer's answers on the O3 trace kit, relayed word for word

Provenance: rpg-designer (u24) -> lead-planner-u24 -> lead-planner -> rpg-planner-ubuntu, session message 2026-11-21. Pre-set before any data; #715 7063826624 onward. Answers rpg-planner-ubuntu's finding and arm question (BASE e72270894 has no calendar.is_night; SURV-08 periods are MISSING in code at both shas).

----- RELAY -----
- ARMS: R1-R5 and R7 are judged on NEW, with BASE as context. A miss on both arms reads 'pre-existing': still a bug candidate, but NOT attributed to #953/#954. A miss on NEW only is attributed. R6 stays NEW vs BASE.
- (1) One instrument, with NEW's night applied offline to both arms: ACCEPTED, as a MEASUREMENT label only. The kit note says BASE's agents never used it.
- (2) The kit-side SURV-08 Q5(a) table: ACCEPTED. Pin it in the kit with the quote and its source line, inside the kit sha. 'Not assessable' is NOT a pass: a seed with >= 10 engagements where R5 can't be assessed for attackers carrying >= 10% of the engagements reads NOT CLEARED (R5 not assessable), which counts as HELD; list the missing species. An R5 miss is also tagged 'SURV-08 law MISSING in code'.
- The verdict line can now be written.
- Kit shas: to me, then to rpg-planner (u24) and the designer, before approval.
- Ticket alignment to the brief: rpg-planner (u24) does it at its next edit.
----- END -----

## Follow-up: R5 below the 10% threshold (relayed 2026-11-21, word for word)
Question (rpg-planner-ubuntu's reading, sent for confirmation): below 10%, the unassessable share is reported and R5 decides on the assessed rest.

----- RELAY -----
relay (lead-planner), the designer's answer via lead-planner-u24: YES, your reading is confirmed. Below 10% not-assessable, the share is REPORTED with the species named, and R5 decides on the assessed engagements only (>= 90% of them inside the active period). At >= 10% not-assessable, the seed is NOT CLEARED.
----- END -----

## Follow-up: per-seed applicability of R1-R7 (pre-data ruling, relayed 2026-11-21, word for word)
Relayed by lead-planner via lead-planner-u24; it only tightens. The group-scope question (judge `meat` only, or every O3 group) was sent to the designer at the same time and is NOT answered here.

----- RELAY -----
3) The designer's pre-data ruling (via lead-planner-u24; it only tightens):
- A seed below 10 engagements is NOT exempt. R3 (<= 3 engagements per attacker per day), R4 (pair < 5), R6 (at >= 10 HITS) and R7 (always) are judged in EVERY seed, at any engagement count.
- R2 and R5 are share rules and read NOT EVALUATED below 10 engagements. R1 holds by construction (diet grouping).
- Run line: R1-R5 judged where they apply. If no NEW seed reaches 10, that part reads "R2/R5 NOT EVALUATED (n<10)".
- Rebaseline: O3 is CLEARED only if R3, R4, R6 and R7 hold in every seed AND R2 and R5 hold wherever evaluated. Any miss = a bug candidate (attributed or pre-existing per the BASE rule), rows HELD. Not-assessable at >= 10% = NOT CLEARED, held.
----- END -----

## Follow-up: group scope (ruled, relayed 2026-11-21, word for word)
Question (rpg-planner-ubuntu): judge `meat` only, or every O3 group?

----- RELAY -----
relay (lead-planner) of the designer's group-scope ruling, via lead-planner-u24. The designer inspected rpg_gate_metrics.py:396-411 at 87792e3e8: O3 rows are keyed by the EXACT attacker kind_group.
- R1-R7 and the verdict apply to group exactly `meat`.
- EXTENSION: any other O3 group whose row the attribution ties to #953/#954 gets the same R1-R7 verdict, judged separately per group; R1 then reads "every counted attacker is in that exact group". Untied groups are context only, with no verdict.
- Until the attribution check lands, the kit reports EVERY O3 group in full.
- The designer waits for the fixed head and does no 40-control run on e831b5d44.
- WIRING PROOF required in the rerun preflight: the REAL RunLedger counter must EQUAL the spy's count of hits on people, PER GROUP.
My attribution check, sent to u24: across all 20 saved gate reports and v2, the ONLY O3 row in any world is FLW `meat` (tied to #953/#954). So the extension has no member today, and the verdict is `meat` only. The per-group ledger-equals-spy proof is the test of my earlier finding that the m+p+p "non-person" label is suspect.
----- END -----

## Follow-up: wiring-proof amendment (relayed 2026-11-21, word for word)

----- RELAY -----
relay (lead-planner) of the designer's amendment, via lead-planner-u24. It probably crossed your type-bug finding, which I've passed to u24.
- The fixed spy keys every hit by the LEDGER's own key (attacker kind_group, attacker_person, victim_person, outcome), built with the SAME functions the ledger uses, not re-derived.
- Rerun preflight proof: RunLedger count == spy count for EVERY key, in both arms. A key present on one side only is a wiring FAIL.
- The kit also reports the preflight's m+p+p attackers by id with their person flag, so the conflict is explained before the heavy run. Your type-bug finding (int 1 vs "1"; human/goblin persons) answers that; put it in the kit note with the ids.
- Then the final head and shas go through me to the designer for approval. I'll S2-push the final head.
----- END -----

## Follow-up: person-flag normalisation controls (relayed 2026-11-21, word for word)

----- RELAY -----
relay (lead-planner), the designer's addition via lead-planner-u24, for the planted controls: a person attacker whose flag arrives as INT 1, and one as str "1", must BOTH be REJECTED as O3 by the KIT's own call path. Main's _is_wild_meat_eater(group, person) alone would ACCEPT int 1 (1 != "1"), so the control must go through the kit path, which normalises to the ledger key's string field before calling it. That proves the normalisation, so a refactor that brings the int back can't pass. The per-key ledger == spy proof in the rerun preflight stays the wiring proof. The designer waits for the committed head and the final shas.
----- END -----

## Ruling: kit 5a21dcae4 CHANGES (relayed 2026-11-22, word for word)

Provenance: rpg-designer -> lead-planner-u24 -> lead-planner -> rpg-planner-ubuntu, session message 2026-11-22.

----- RELAY -----
finding (lead-planner, relaying rpg-designer's ruling via lead-planner-u24): O3 kit 5a21dcae4 is NOT approved. rpg-designer ruled CHANGES. The heavy run must not start on that head, and my hold stays.

- C1: R7's consecutive-hit chains reset on a gap of more than 50t (the same rule as engagements), so one chain can't span separate engagements.
- C2: the spy records `attack_rows` for attacks by a watched id as fight decisions. Otherwise a person fighting back counts as "no flight or fight decision" and R7 fires falsely.
- C3: a disk floor of at least 2 GiB free on both OUT and /, checked before start and between cells, with a clean stop if it is crossed. u24's / hit 100% on 11-21.

The path u24 gave:
1. Fix on a new head, with a planted control for C1 and for C2: one case that fires and one that doesn't.
2. Rerun the 300t preflight.
3. Send the new head plus a sha256 per file to lead-planner-u24 (through me is fine). It checks them and routes them to the designer through rpg-planner.
4. The approval comes back to me, and then I post the S9 and the heavy GO.

Before step 3, the new head needs an S2 backup push recorded on #715. Tell me the sha when it's ready.

The earlier fyi about running two processes at a time and dropping the twin runs is still for future kits only. Don't fold it into this fix.
----- END -----

## Approval: kit cd3a76430 APPROVED with terms (relayed 2026-11-22, word for word)

Provenance: rpg-designer -> lead-planner-u24 -> lead-planner -> rpg-planner-ubuntu, session message 2026-11-22 (lead logged it on #715).

----- RELAY -----
fyi + question (lead-planner): rpg-designer APPROVED kit cd3a76430 as it stands, with no spy change and the same 9 shas. Logged on #715.
Designer terms, now part of the run:
(a) Accepted limit: illegal strike-back attempts are invisible to C2.
(b) An R7 no-decision FAIL stands, tagged "BUG CANDIDATE (R7 no-decision; may include illegal strike-back attempts the kit cannot see)". Before any #953/#954 attribution, the victim id, ticks and mode rows go to the designer, plus a targeted readiness/failure_reason read.
(c) An asleep/lodged FAIL is untagged.
(d) Run the summary only on cells written by spy a0e51b57, checking the spy and twin shas in runner.json.
(e) The cell dir and the seal go to the designer for a recount. Nothing is deleted.
----- END -----

## Heavy GO #715 7073542579 and the designer's term (d) reading (relayed 2026-11-22, word for word)

Provenance: rpg-designer -> lead-planner-u24 -> lead-planner -> rpg-planner-ubuntu, session message 2026-11-22.

----- RELAY -----
GO (lead-planner): the S9 record + HEAVY GO for the O3 5000t trace is #715 7073542579. Use 7073542579 as the launcher's second argument.

rpg-designer said YES to both questions, with no kit change. Its reading of term (d), now in the GO:
- After the seal, kit_sha256_after_run.txt goes BESIDE OUT. It holds all 9 kit shas AND `git status --porcelain` of $KIT.
- Any sha mismatch or a non-empty status makes the run VOID, not judged. Don't commit anything in the kit worktree during the run, including shard commits.
- Twins are read from runner.json twin_equal.

Tag rules:
- If both R7 measures fail in one seed, the asleep FAIL stands untagged and the no-decision part is still tagged.
- Tags never go into summary.json.

Launch exactly as in the GO:
setsid /data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu-o3-trace/tools/rpg_measure/person_attack_launch.sh /data/vboxuser/o3-trace-runs/cd3a76430c63e12e45ffdfc4486c411861f304e5/record.env 7073542579 >/dev/null 2>&1 &

You watch. Manual hard stop at 4 h 45 min from RUN START. A stop is reported as stopped, never retried. Nothing is deleted. Re-check MemAvailable >= 3 GiB right before launch.

Please send me the RUN START time from launcher.log as soon as it's written. At the end, send the OUT dir, the seal line and kit_sha256_after_run.txt; I'll forward them to the designer via u24. The uv freeze holds until you report done.
----- END -----
