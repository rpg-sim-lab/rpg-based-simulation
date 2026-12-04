---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
date: 2026-12-04
tags: []
---

# rpg-designer-ubuntu ruling on the #992 wolf-starvation read (2026-12-04), byte copy

Source: `.claude/handover/drafts/rpg-planner-ubuntu-992-ruling-2026-12-04.md` in the main checkout (written by rpg-planner-ubuntu from the designer's cross-session message), sha256 `5c8cc9b531c789a1efeacb77d9110e9c266f5821da603f7716e0b2977df390b5`, 16 lines. The block below is that file byte for byte; only this header was added.

````markdown
# rpg-designer-ubuntu ruling on the #992 wolf-starvation read, 2026-12-04 (received by rpg-planner-ubuntu, cross-session message; recorded verbatim in substance)
Ticket: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX (todos/ on rpg-ubuntu-planner-filings). Evidence: transfer-wolfstarve-992-ecd6f8d8 (87849eb3c), seal fd4aae34…; kit ecd6f8d8a.

VERDICT: the NEW cells count as evidence; (a) EXPOSED, not a #992 regression. #992 needs no fix.

1. Cell validity (rule 1 asks: same cause, tick within ±2; not on which row the spy first sees the record). NEW s42 spy rows from t3554: typed record {cause STARVATION, tick 3553, last_attacker_id 30}; passive cause STARVATION at t3553; delta 0. s45 the same at t3969. Twins equal in all 4 cells. NEW s42 and s45 satisfy rule 1; the VOID comes from the instrument (the spy keeps the null record from first sight and never updates it). The sealed cell_validity.json stays as it is; this ruling overrides it for this read. Spy defect = nit for the next kit, not a re-run.

2. (a) vs (b).
- (b) predicts hunting attacks refused with FRIENDLY_FIRE_ILLEGAL. Not shown: every refused call at hunt target 30 is OUT_OF_RANGE (11 of 15 on s42, 16 of 20 on s45); 0 FRIENDLY_FIRE rows on s45, same death.
- The 3 FRIENDLY_FIRE rows on NEW s42 (t3151 target 38; t3481, t3482 target 37) fall where open_food_steps is empty (t3132-3161, t3322-3553); no food step aimed at those targets, so no refusal blocked a meal. They count under rule 2; nothing ties them to the death. Open (does not change the verdict): what kind are 37 and 38.
- (a) fits both wolves: prey 30 strikes back (s42 2 hits, 36 dmg, hp 23->6 by t2975, 3 after t3186; s45 3 hits, 48 dmg, hp 52->3, t3626-3664); hunt ends with prey 12 tiles away, beyond HUNT_RADIUS 10; all food ways closed at hunger 100 (s42 t3322-3553, s45 t3709-3969); starvation drain takes the last 1-3 hp.
- BASE shows the same gap with no ways at all (s45 t3642-3841 at hunger 100; last hunt of 30 also ends beyond the radius); that wolf survives only on hp 39-44. The missing fallback predates #992; #992's lawful strike-back only lowers hp enough for the gap to kill.

3. Consequence. #992 needs no fix. A wounded predator that cannot catch prey and has no other food way is a design/balance question (rest, regenerate, scavenge further), under the owner's no-balance-in-M1 rule; an occasional wounded wolf starving is a reasonable outcome in genre terms. Not filed. If parked, form: "Parked: waits on decision <ref> since 2026-12-04". The levelling series does not change the verdict (only the hp margin may have moved).

Kit nits for the next kit (not a re-run): spy death_records stored at first sight never updated; hunt-end classifier labels OUT_OF_RANGE as hunt_refused.
````
