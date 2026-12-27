---
status: active
layer: ai
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
date: 2026-12-26
tags: [cognition, combat]
---

# Investigation: a defender counts its companions and strikes back

Basis: origin/main `19770e06f`. Every code fact is INSPECTED; nothing was run. Design inputs: the ticket (rulings of 2026-12-25), rpg-designer's note of 2026-12-23 (sha256 f4d41acd, main checkout `.claude/handover/drafts/`, sections 2 and 3), AGENCY-07 amendment "standing for another", CONFLICT-03 amendment "defending one's own side", chapter 04 section 14 and "One comparison". `search_docs` indexes the main checkout; this worktree has no `graphify-out`, so graphify was run from the main checkout.

## How a defender behaves today
1. **Own companions are not counted.** `judge_power` (`src/engine/power_judgement.py`) raises only the other body's band by company. Every "can I win" reader goes through it, so one change there reaches posture, hunting, wariness, the outmatched term, danger harm, chance to win, target order and the report's can-win factor.
2. **Seeing the attacker ends the answer.** `_seen_or_reported` (`src/ai/goals/scorers.py`) drops a reported answer whose source is in view and not worth engaging. A lone helper that cannot win therefore loses its goal on sight. This is the "helpers turn back one by one" of the ruling.
3. **Nothing stops a walking helper.** The report step is a walk toward the report's place. With the attacker only in view there is no danger and no chosen target, so `comparison_due` is false. A held walk also runs no brain until some wake fires.
4. **Nothing can express waiting.** `HeldAction` has FLEE, KEEP_AWAY, STRIKE, EAT_HERE. Company is judged by faction or species only; a mixed-kind party is not company.
5. **Own hits renew nothing.** `DangerReportPhase._learnt` returns None for an attacker (and for the victim), so `last_tick` moves only on hits against others.
6. **Standing is not weighed for another.** `answer_bids` has no defender term; `defend_weight` only scales the goal score.

## Arithmetic (paper, not executed; safety pressure 0.9, bravery 0.5, full stamina)
Three guards against one attacker a band stronger: company makes it a tie (gap 0). Engaged danger 150; strike weight 0.55, flight weight 1.16; strike = 71 + motive 44 + head start 15 = 130 < flight 150. **Company alone does not satisfy the designer's "three guards stand and strike".** A defender term of 1.6 on resolve gives 173 > 150.
A lone guard one band weaker with bravery 1: strike about 149 < flight 180 even with the term. So the designer's required test 1 ("bravery decides") does not hold with these numbers; see plan, open rulings.

## Constraints found
- `HeldAction` docstring: a save holding a member a later build removed fails to load, so a new member lands one change before its first writer.
- `decide.py` and `tactical.py` are large; the wait predicate needs its own module (code-health ceilings). It takes its target from the caller, so it is not tied to reports (design-fit).
- Only 6 of 30 archetypes declare `defend_weight` on main; the rest never answer. The unmerged `rpg-help-values-plan` declares all of them.

## Related work and overlap
- **Help values** (branch `rpg-help-values-plan`, unmerged): `entity_archetypes.yaml`, `content/schema.py`, `content/repository.py`. Overlap with this plan: `content/schema.py` (different class). It widens who answers, so who waits.
- **Own land** (branch `body-holds-its-own-land`, unmerged): `content/schema.py`, `content/repository.py`, `intelligence.py`, `live_record_route.py`, chapter 04, `registries/mechanisms.yaml`, checkpoint and apply files. Overlap: `schema.py`, chapter 04, `mechanisms.yaml`.
- TCK-20261101 (no-partner blocker pulls a guard off) and TCK-20261224 (another body's hit ends the right to strike) stay separate; three helpers striking one body can meet the second.
