---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read at db671f63b2, nothing run.

- `calculate_damage`: attack squared / (attack + 2 x defence + 1), whole number, at least 1, all inside. Live callers: plain attack, skill, free swing (multi attack), area with splash. The skill path throws its trace away.
- The blow in the record: `FightBlow`, built from the combat update. The live damage event is one row per attacker and tick with damages added up.
- `evasion`: base 0.05 + 0.001 x agility + gear + Swift Reflexes + 0.02 Quick, cut to 0.95, saved and in the digest; no combat reader. `crit_chance`, `crit_multiplier`: in the profile schema and every row, no reader, no test.
- Readiness: gain max(1, 10 + (agility - 5)), no upper end; cut at 100 when gained and in the patch, so nothing is left over. Worked out again only when stats are dirty. Half when weak.
- Acts at 100; most acts take 100, refusals 10 to 50. The rule applies to all of them alike: what is left is under one tick's gain.
- Two ready in one tick: the action phase goes by lowest id; one killed earlier in the pass does not strike.
- Hold between blows: 21 ticks, checked at load. Bodies with agility under 5 are slower than it today.
- Random numbers: seed, domain, tick, body, sub-id under 65536. No central list of sub-ids; constants in modules.
- Text to change: Bible 02 (hit always, whole numbers, readiness), 01 (perception promises critical hits), damage contract ("not random"), attribute contract; engine combat contract and minimal kernel (100% hits). Divergences 2.8 (to supersede), 2.36, 2.86, 2.297. Ledger COMB-318, 298, 266 at the milestone.
- Tests: readiness regeneration, COMB-006, area splash, armour of skill blows, direct outcomes, matrix, engagement hold, base stats by species; scenes on readiness and damage values.

Not confirmed: which readers divide readiness by 100 and would show more than all of it.
