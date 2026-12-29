---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
Four stored numbers become fractional: attack, defence and the base term of each. Everything that cuts them on the way goes; the damage sum keeps its one cut at the end.

## Decisions
1. **Always a decimal number.** The four fields are floats, also when whole. Two places write them, the build of a body and the derivation, and both write floats. Otherwise a body spawned with 10 and one derived to 10.0 would hash differently.
2. **One rounding against noise.** 0.3 is not exact in a computer: `5 - 1.5 + 1.5` is, `6 - 2.1 + 2.1` may be not. The home of the attribute terms gets one small function that rounds to six decimals; the residual at spawn and the end of the derivation use it. So a spawned value comes back exactly. The damage is cut down, so without this a 3.0 could become a 2.
3. **What goes:** the two cuts in the attribute terms; the cuts of attack and defence at spawn by the generator and in class growth; the cut of the splash's half attack; the cut of the magic skill's number. The penalties of wounds and scars are whole numbers where they are made and stay so. Health stays whole: half a point of health per endurance is still cut down there.
4. **What stays whole:** the numbers written in content (kinds, items, classes) stay whole-number fields. A row that wants a fraction changes its field when it comes.
5. **The least of 1** for attack and defence after wounds stays.
6. **Shown numbers:** the state page and the hit report give at most one decimal. The review record keeps the full number. The page's own text prints what it gets.
7. **Saves.** No field appears or disappears, so no new version of the saved form or of the hash. An old save holds whole numbers; they load as floats. Its base terms were worked out with the old cut, so the first derivation after loading may give up to 0.9 more attack or defence. Accepted, written in the divergence.
8. **Order of a sum** stays fixed: base, attribute, gear by slot in the order of today, traits.

**Found in run 1.** (a) The build of a body rounds the four numbers with the same function as it makes them floats, else a spawned value with noise would not come back bit for bit. (b) A saved state is a pickle: its whole numbers stay whole until the body's first derivation. Nothing converts them on load, so a loaded state hashes as it was saved (this corrects "load as floats" in 7). (c) There is no cut of attack or defence in class growth: class tier and breakthrough bonuses add whole attribute points.

## Steps
**Run 1, code:** state, attribute terms, residual, derivation; spawn, class growth, splash, magic skill; page and hit report; their unit tests. One queued check of the unit folders.
**Run 2, proof and words:** the scene; the reds of that check, where a test names a cut value: change the expected number only where the new one follows from the rule, and list each in the ticket with old, new and why. A damage that moves by 1 is expected; one that moves by more is a finding, stop. Bible 01 and 02, damage contract, attribute contract, divergence 2.339.

## Scene
Real kernel through `run_scenario`, default flags. A human and an orc, each twice: once with strength 5, once with strength 6 against an enemy chosen so that the half point changes the number of blows to the end. The control is the strength 5 body. Final result: who is down, and after how many blows.

## Tests that find the places
Every test that names attack or defence (34 files) or damage (56 files); most will not change. The spawn round trip for every kind in the daily worlds.

## Scope guards
No formula changes, no new field, no data number changes. Do not touch how agility is used.

## Risks
Bodies grow a little stronger than before at odd heights, never weaker. Judged strength moves by less than one point.

## Revert path
Revert the PR.

## Design review
Not a new record or mechanism. One verdict line comes from the review of the table that builds on it.
