---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, a long fight:** two kinds of attacker (a human hero, an orc given `power_strike`), each against a sturdy enemy, long enough for at least 13 blows. Final result: the skill lands on the first blow and again about every sixth, at least 3 times in 13 to 19 blows, never twice within 60 ticks; no refusal for rest. Control: the same body without the skill lands none and strikes as often. This scene fails on main at the second skill blow; say so in the report.
- **Unit, the crossing point:** a body that knows Power Strike and Fireball at intelligence 5 against defence 4, takes Fireball at attack 16 (18 damage against 17) and Power Strike at attack 20 (23 against 22). At 18 both have attack 27: the tie goes by id. At 19 the damage rounds to the same number, so 19 is no good row.
- **Unit, the plain blow:** against an enemy so armoured that every blow does 1, the body strikes the plain blow.
- **Unit, the hold:** below 100 readiness a skill that will have rested when the swing lands is queued; one that lacks one tick is not. A hungry, slow body too.
- **Unit, reach:** a body with reach 1 and a skill of reach 2 may use it at 2 tiles, not at 3, and never strikes plainly at 2; an archer with a skill of reach 1 shoots plainly at 3. The legality check and the choice agree in each row. Weather that cuts sight never takes a neighbour out of reach.
- **Stamina drained during the hold:** one refusal, then a plain blow; never a second refusal in a row.
- **The target steps from two tiles to three** while a skill of reach 2 is held: the hold ends, nothing is struck.
- **Save and load in the middle of a held `SKILL`:** the same result as the run without the break.
- **A body with two skills:** both land in one long fight, and plain blows still make up most of it.
- **Unit, a believed defence:** `hardest_blow` gives another answer for another number, and reads no body.
- **Unit, order:** the same skills learned in another order give the same blow.
- **One choice:** a search in `src` finds no other sort over skills by power.
- **Lists that move:** the files without a mechanism (one new module: bind it to the mechanism of the tactical choice).
- **Checks:** `tests/unit/combat`, `tests/unit/tactical`, `tests/unit/engine`, `tests/unit/actions`, `tests/unit/content`, `tests/unit/tools`, `tests/integration/pipeline`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
