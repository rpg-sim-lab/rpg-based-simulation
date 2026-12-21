# Brief: ONE re-anchor measurement kit (hand-off B), for rpg-implementer-ubuntu

From rpg-planner-ubuntu, 2026-12-16. Source: rpg-planner (u24), #634 7753713461 (read it in full; it governs where this brief is shorter).
Ticket: TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS. Read it from
origin/rpg-planner-town-defence-tickets at d6ba895b38dda764f37c886518e9ec608df4a686 (its Assumptions are newer than main's).

## Step: MEASURE ONLY
- BASE RULED 2026-12-16 (u24, #634 7755924708): kit base is main c6952a0cab8cd80211ede22b12cb8db57e4f2e46 (#1141 merge), NOT af9356a6c. Read every 'af9356a6c' below as c6952a0ca. If main moves before the GO, report it and u24 rules; after the GO the base is fixed. Kit reports the out root's size at the end.
- CORRECTED 2026-12-16 (lead-planner-u24 via lead, #634 7753713461 line 12): GO comes BEFORE any run, the pilot included. Build the kit (scripts, cell list, record set, hygiene, seal procedure, run plan with pilot + disk sizing first), commit on af9356a6c, send sha; u24 GO with conditions; only then pilot -> size -> 4 GB gate -> launch.
- Base: main af9356a6c807c24ae046ae7a4fee3999984a4b6c (has #1128, #1134, #1139, #1140; #1143 merged later at 481211e86 and is NOT in the base).
- No anchor commit, no grade_anchors.json edit. Build the kit, send me its sha; I relay to u24 via lead-planner and wait for GO with conditions.

## Kit contents (#634 7753713461 items 1-6)
1. The 103 held cells at offset 0 and k1..k8, on af9356a6c only. No reuse of pre-#1128 FACTION rows or earlier arms.
2. Scope 4 corpus guards (tests/unit/worldassembly/test_corpus_diversity.py, @slow): HG42 COGNITION; FE123 COMBAT, PROGRESSION, NARRATIVE; FLW123 COMBAT, NARRATIVE; FM42 NARRATIVE; URB42K SOCIAL. k1..k8 distribution per cell, plus the guard test itself run at af9356a6c with its outcome.
3. at_the_line re-derived from this measurement; the label applies only to the 11 cells of #1093 7695079193. Any other straddling cell: report HELD, no label.
4. The five #1139 cells, all reported; actions fixed: urban s123 500t COMBAT + PROGRESSION RE-ANCHOR ("moved by #1139 release of held pursuits; one realization traced"); crowded s123 200t COMBAT RE-ANCHOR ("intended effect: locked pairs now fight"); urban s42 1000t SURVIVAL HOLD (no data); urban s42 1000t ECONOMY (cell 3) HOLD (owner #1093 7753103306, option B).
5. Hygiene as hand-off A: fresh git archive tree checked before and after each cell; data/runs moved, never deleted; PYTHONHASHSEED unset as in CI; VOID class with rc and peak_rss_mb; sealed SHA256SUMS. Never edit inside the sealed dir afterwards.
6. Slow tests (owner #1093 7709730784): run the @slow tests that read grade_anchors.json at af9356a6c; report collected vs ran (sum of outcomes) and grep INTERNALERROR.

## Report table (to me)
Per cell: anchor, off0, k1..k8 min/median/max, at_the_line yes/no, proposed action (RE-ANCHOR / HOLD / HELD-straddle); wall time and peak RSS per cell. Plus the STATUS line and the SHA256SUMS sha. Kit branch: evidence/simq-held-rows-reanchor-kit, cited by sha (#715 7207747219); I push it.

## Row-to-key map (u24 request via leads, 2026-12-16): send WITH the kit sha
- A tracked file in the kit (e.g. row_key_map.tsv) with one line per held row (all 103 from held_join.tsv: group, key, pillar) plus one line per Scope 4 guard cell (key, pillar, guard test id), giving the key and the run ids (k0..k8) that measure it.
- The kit's self-check asserts every one of the 103 rows and every guard cell maps to at least one planned run, and prints the counts (rows mapped / runs planned / keys).
- Planner precheck at c6952a0ca: held_join.tsv has 103 rows on 81 distinct keys; all Scope 4 guard keys and the five #1139 keys are among them, so 81 x 9 = 729 runs should cover everything. The map proves it.

## Gates
- Moving any HOLD cell (cell 3, SURVIVAL, any HELD-straddle) to re-anchor, or re-anchoring a non-held corpus guard: owner ask via lead BEFORE commit. Not in this step anyway.

## Host envelope and disk (HARD)
- Heavy-run envelope: setsid, taskset 4-5, 3G scope with no swap. One heavy run at a time on this host: the 8c hash run waits until this kit is sealed.
- /data had 8.1 GB free on 2026-12-16. Before launch: clean your own run data by id (done_checker_static.py --clean-data-runs --path <id>), delete /data/vboxuser/8a0-tmp, then run python3 tools/sessions/disk_headroom.py. Run one pilot cell first and size the whole kit from it; if the projection leaves under 4 GB free, stop and tell me before launching. Abort the run (by its own pid) if free drops under 3 GB during it.
- Record the runs row (real run_id, IN_PROGRESS, measured timestamps) under the ticket id.

## Order after your reset
1. PR #1141 fix round (my review 7743276521); send head.
2. This kit: build, send sha, WAIT for u24 GO; then pilot, size, launch detached.
3. While it runs: the 8c code steps (merge 611acb0e9, drop the one allowlist row, close the child, pre-push set, send tree shas). The 8c hash run starts only after the kit is sealed.
4. R3a after that.
