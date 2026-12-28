---
status: active
layer: ai
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
date: 2026-12-26
tags: [cognition, combat]
---

# Test plan

Planned only; nothing run. Real-kernel scenarios go in `tests/mechanic_scenarios/`, default flags, using `tests/helpers/scenario.py` where it fits. Numbers are read from data, not copied into assertions.

## Real-kernel scenarios (one new file, e.g. `test_a_defender_waits_for_company_then_strikes.py`)
- **A. Strike with company.** A guard and two companions against an attacker a band too strong for one: the guard lands a hit. **Control:** the same scene with the companions more than 4 tiles off: no hit, and the guard waits.
- **B. Gathering.** Three helpers arrive at different ticks: each stops more than 4 tiles off (HOLD, intent WAIT), then all three land hits on the same attacker. One helper alone: no hit until the report ends, then no fight goal. Run for two kinds (guards against an orc or goblin; a second kind defending its own, e.g. wolves against a person) and once with a hero among guards.
- **C. Renewal.** Own landed hits at ticks 250 and 500: report present at 700. **Control:** no hit after 250: gone after 550. Low health at 400: the defender flees despite its hits. Misses renew nothing.
- **D. Comes at the waiter.** The attacker closes on a waiting body: the ordinary comparison wins (flee or strike), not WAIT.

## Unit
- `tests/unit/engine/test_power_judgement.py`: 0/1/2 companions; radius edge 4 and 5; moving away; dead, unperceived, other faction and species (a mixed-kind party member adds nothing), different verdict about the attacker; same result under any body order; wild and people.
- `tests/unit/core` decision bids: stake term, `StrikeInputs.duty` (three guards vs one band stronger stand; a worker at 0.1 does not stand for duty; duty 0 gives today's bids exactly); `broken_checks` for each new check; WAIT under floor, tie and head start.
- `tests/unit/engine/test_danger_reports.py`: renewal of every report naming the struck source; not others'; not on a miss; place unchanged.
- `company_wait` with a caller-given target and no report held: each false arm (unseen, farther than hold, engaged or closing, can win alone, two companions, dead); the module imports no report code.
- `answered_source`: none without a report step, without a known source, or once the answer is no longer wanted.
- Goal layer: an in-view unbeatable source keeps the answer while waiting; with companions re-points to DEFEAT_ENEMY; two-bands-too-strong with companions abandons the answer.
- Save/load and state hash with a held WAIT; action router refuses an attack under WAIT.

## Architecture and regression
- `tests/architecture`, decision-reads-through-perception, power-reads-through-seam, tuning-literal probe, code-health gate, mypy.
- Existing: `test_town_answers_an_attack.py`, `test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`, `test_an_answered_cry_is_kept_when_the_report_list_is_full.py`, every test naming a changed module, and whole `tests/unit`, `tests/integration`, `tests/mechanic_scenarios` (tuned fields). Slow tests in touched domains.
- Two-run determinism; no order dependence in the companion count.

## Measured after merge (daily batch and milestone, not gating)
Median allied combatants on one attacker within 100 ticks (pass: 2 or more); hero engagements with an ally (50%+); report end causes; came / waited / struck / fled counts; deaths and alive count reported only; town wipe-outs and pack attacks against the pre-change batch.
