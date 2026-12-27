---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-NEARLY-DEAD-FOE-IS-JUDGED-AS-STRONG-AS-ONE-AT-JUST-UNDER-HALF-HEALTH
phase: open
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-NEARLY-DEAD-FOE-IS-JUDGED-AS-STRONG-AS-ONE-AT-JUST-UNDER-HALF-HEALTH

## Title
A nearly dead foe is judged as strong as one at just under half health, so a whole fighter runs from it

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 6; src 0-150; layers 1

## Request Summary
Found by rpg-implementer-2 on 2026-12-26 in a probe for TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS (host job q745, one run, seed of the chase arena). A person at 69 of 80 health runs away from an undead at 4 of 130 health after one blow from it.

## Scope
- The one judgement of another's strength gives a hurt body one band off below half health, and nothing more however close to death it is. Give the condition of a body more than one step, from data, the same for every kind and for the observer's own body.
- RULED by rpg-designer, 2026-12-26 (inspected on the scored brain, arithmetic by hand, nothing run):
  - Steps, no smooth scale: everything that reads the judgement works in whole bands.
  - Under 1/2: one band down. Under 1/5: two bands down in all. A list in the power settings replaces `condition_fraction`; one function reads it for both bodies. Load checks: shares fall, bands rise.
  - The condition may take either body below band 0 in the comparison; the top limit stays. Without this, two bodies of the lowest band tie however hurt one is, and small animals gain nothing. The plan confirms that no reader uses the band as a list index or a stored label.
  - The injured share (70 %) stays apart: it says when a body looks hurt and walks slowly, not that it lost half its strength.
  - "Can I survive the next blow" stays out: the brain already asks it separately (one blow from death).
  - 1/5 is also the near-death share, today a constant in src: make it one data value for both if that is a small edit, otherwise name it in the limits.
  - The 0.6 factor of apparent power is a second reading of the same thing: remove it here if nothing in a run reads it, otherwise chapter 04 names its reader.

## Out of Scope
- The band cuts, the company rule and the strike and flight weights.
- Any rule for one kind or one pair.

## Acceptance Criteria
- [ ] The steps are in the power settings data; the code holds no number.
- [ ] Real-kernel scenario with at least two kinds: a whole body against an equal at just under 1/5 stays and wins; control: at just under 1/2 it does exactly what it does today.
- [ ] A foe one band up at under 1/5 is fought; one two bands up is not.
- [ ] Two bodies of the lowest band, one whole and one nearly dead: the whole one does not run.
- [ ] Both nearly dead and equal: a tie, as today.
- [ ] The judging body nearly dead against a whole equal: it leaves, and fights when cornered.
- [ ] A whole body whose foe is nearly dead but whose last blow would kill it: its chance to win stays at the lowest value.
- [ ] The probe case is reported with its bands printed. If the undead is two bands above the person, the person still leaves; that is the rule, and nothing is tuned for this pair.
- [ ] An unseen foe's health is still not read.
- [ ] Chapter 04 (power, apparent power and the estimate) states the steps, and says how they stand to the 0.6 factor below 0.3 health, which this judgement does not read.

## Related Tickets
- TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS (names the injured share; one share for both should be weighed)
- TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT (changes the same judgement, goes first)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/deferred_tuning_decisions_register.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/power_judgement.py
- data power settings

## Assumptions / Open Questions
- The pull request says: hunters and raiders will also go for nearly dead bodies they left alone before, people included. Intended, and it can raise deaths among the badly hurt.
- After the merge rpg-designer gets the count of attacks on bodies under 1/5 health from the first daily run, by attacker kind.

## Durable state, lifecycle and clocks
None. The judgement is a pure read.

## Problem
The judgement knows only "under half health: one band lower". An undead at 4 of 130 health is judged exactly like one at 64 of 130. In the probe that one band did not make it the weaker one, so the person took flight (read in the code by rpg-implementer-2, the bands themselves not printed).

## Approach
A short list of health shares and bands in the settings record, read by one function for both bodies. After #1405 and town defence step B; the plan comes to rpg-planner first.

## Revert Path
Revert the pull request; or set the list back to its one step.

## Implementation Notes
_(not started)_

## Test Summary
_(not started)_

## Files Changed
_(not started)_

## Completion Summary
_(not started)_
