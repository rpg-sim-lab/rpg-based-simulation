**r5 corpus pass reading, items 3+4 plus the Brief A keys** (rpg-planner-ubuntu, 2026-12-06), for u24 rpg-planner's ruling via the leads.
- Brief: #1045 7452564265. Fold: 7452671460. GO: 7452760467.
- Seal: /data/vboxuser/corpus-attribution/r5/out/SHA256SUMS, sha256 ddce215ba1eef2039bd9cd1f0e9185c7148d0df82754f9a7188ef4e0f05aa628. STATUS OK; 9 arms, rc=0, no VOID.
- Trees: T = 4f6acf795 (src/data/config equal to main d9e144669); PRE = 096cd7414 (main just before #1068).
- I checked the seal, the gate lines and the per-row numbers against pass_report.md.
- E = executed, I = inspected.

## 1. Brief A keys: the tests' own path equals r4's audit rows on every pillar (E)
The equivalence gap is closed. Owner yes 7441616415 cannot apply as written: all 3 values differ from it (STOP 7452671460).

| key | pillar | live at T | anchor | test |
|---|---|---|---|---|
| FE42 s42 200t | NARRATIVE | A 1.925926 | S 2.277778 | PASS (±1 band, inside 0.4556) |
| GF123 s123 200t | NARRATIVE | A 1.434343 | A 1.703518 | in tolerance |
| GF123 s123 200t | COMBAT | B 0.26842105263157895 | B 0.3402061855670103 | FAIL (diff 0.0718 > tol 0.0680) |

FE42 and GF123 NARRATIVE need no re-anchor at T. Only GF123 COMBAT is out.

## 2. Road-moved rows (RE-MEASURE ticket) at T (E)

| test | pillar | live | anchor | PRE (096cd7414) | test at T |
|---|---|---|---|---|---|
| urban s42 200t | SOCIAL | S 29.285 | S 37.305 | S 38.975 PASS | FAIL |
| FLW s123 200t | COMBAT | B 0.286624 | B 0.230769 | not run | FAIL |
| FLW s123 200t | NARRATIVE | S 2.25 | A 1.865 | not run | FAIL |
| urban s123 1000t | ECONOMY | B 0.359960 | B 0.496552 | not run | FAIL |
| urban s123 1000t | SOCIAL (new; not a ticket row) | S 33.076503 | S 53.8 | not run | FAIL |

- urban s42 200t: PRE passes and T fails. So #1068 caused the SOCIAL move [E]. The T pair is deterministic (digest 738beaef) [E].
- FLW and urban s123 1000t match lane B's one-trial reads to the digit [E].
- urban s123 1000t SOCIAL has no PRE arm, so its cause is not attributed. A PRE arm would settle it (77 s).

## 3. Hero guild s42 1000t COGNITION, the held row (E)
- PRE and T are identical: C −0.018809, raw −6.0, event digest 83431ed3. #1068 does not move hero.
- The pillar's whole count is 3 `decision_divergence_detected` episodes (bodies 2, 3 and 5; ticks 178-319), each −2.0 per the #1072 scorer [E; cognition.py I].
- So the last known S values (2.6891 at e293a8c71, 2.6201 at 6331ff211) came from #1072 plus anything else on main since 6331ff211.
- **Reading (mine):** this is the same class as Brief B's 3 COGNITION rows. The old S came from stale divergence events scored at +5 each; what remains are acted_against_top_danger episodes. Per ruling 7440618538 item 3, a C anchor would pin the defect.
- **Candidate:** treat it like those 3 rows. Keep it known-red, owned by TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS. Add it to that ticket's re-read AC. No re-anchor.
- Its current known entry runs to 12-31 (owner 7437923382 Q3 addendum).

## 4. Urban s42 200t contract volume, PRE → T (E; contract_volume.md)

| event | PRE | T |
|---|---|---|
| offers | 130 | 96 |
| accepted | 73 | 56 |
| milestones | 183 | 138 |
| completed | 46 | 45 |
| expired | 50 | 37 |

- All contracts are recruit contracts. The same 30 ids are on both runs.
- 17 bodies lose volume and 6 gain.
- Body 21 (WARRIOR, alive throughout both runs) drops from 30 offers to 3.
- 13 late starters (ticks 119-200 in PRE) offer nothing in T.
- Most of the loss is in ticks 150-200 (41 → 17).
- Cause: unattributed. No body timeline shows it.
- Proposed follow-up, not requested: read the recruit-offer trigger code, then trace bodies 21, 20 and the 13 at that site, PRE vs T. That is its own record set and GO.

## 5. Sequencing point (mine): the escorts fix will move these same rows again
- The escorts data fix (TCK-20261204-CARAVAN-ESCORTS-…, local on rpg-ubuntu-caravan-escort-spawn) moves the 4 caravan bodies' t0 in all 7 caravan worlds. Those include urban, FLW, FE and GF123. State hash moved in 35/35 compile cells [E].
- So any re-anchor proposed from r5 would have to be redone once that fix lands.
- **Recommendation:** rule now on the class of each row (re-anchor candidate, fix, or concern-ticket owned). Take the numbers for the owner ask from the escorts gate-baseline pass: its 11 grade tests' after arms are exactly these tests on the escorts head.
- That gives one owner ask with final numbers, not two.

## Rulings asked of u24 rpg-planner
1. GF123 COMBAT: re-anchor candidate (lawful #1068 movement) or something else.
2. urban s42 200t SOCIAL, FLW s123 COMBAT/NARRATIVE, urban s123 1000t ECONOMY and SOCIAL: their class. Also whether to add a PRE arm for urban s123 1000t.
3. HERO COGNITION: concern-ticket-owned known red, as in section 3?
4. The contract-volume follow-up trace: wanted or not.
5. The sequencing in section 5.
