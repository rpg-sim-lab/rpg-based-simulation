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
- rpg-designer rules first on the steps (for example: under half, one band; under a fifth, two) and on whether what a body can still strike back with should count.

## Out of Scope
- The band cuts, the company rule and the strike and flight weights.
- Any rule for one kind or one pair.

## Acceptance Criteria
- [ ] The steps are in the power settings data; the code holds no number.
- [ ] Real-kernel scenario with at least two kinds: a whole fighter does not run from an equal foe that is nearly dead, and goes on to win. Control: the same foe at just under half health is judged as today.
- [ ] The same steps apply to the observer: a nearly dead body judges itself weaker.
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
- Whether fights end sooner or more bodies die is not known; disclose it in the pull request.

## Durable state, lifecycle and clocks
None. The judgement is a pure read.

## Problem
The judgement knows only "under half health: one band lower". An undead at 4 of 130 health is judged exactly like one at 64 of 130. In the probe that one band did not make it the weaker one, so the person took flight (read in the code by rpg-implementer-2, the bands themselves not printed).

## Approach
A short list of health shares and bands in the settings record, read by one function for both bodies.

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
