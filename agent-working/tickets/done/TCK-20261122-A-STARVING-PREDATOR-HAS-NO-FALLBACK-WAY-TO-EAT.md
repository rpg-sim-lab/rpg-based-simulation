---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT

## Title
A starving predator has no fallback way to eat (no carcass, no food node, and its hunt belief says it cannot win)

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Exposed by PR #992 (TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS). #992's gate re-run (dffe0a6e1 vs main 67c65321) shows two NEW unowned V3 rows: wolves starving with HUNT_EAT_RAW and SCAVENGE untried.

| world | seed | entity | kind | tick |
|---|---|---|---|---|
| frontier_living_world | 42 | 47 | wolf | 3553 |
| frontier_living_world | 45 | 49 | wolf | 3969 |

rpg-designer ruled them EXPOSED and pre-existing, not a #992 regression (#715 7081215688; the sealed read at /mnt/data2/rpg-measure/wolfstarve_992_run/, SEAL fd4aae34…). Its evidence (executed, the 4 spy cells):
- The wolves' hunts were NOT refused by permission. s42 wolf 47 against goblin 30: 4 LEGAL and 11 OUT_OF_RANGE. s45 wolf 49: 4 LEGAL and 16 OUT_OF_RANGE. No FRIENDLY_FIRE against the prey.
- The 3 NEW-only FRIENDLY_FIRE rows (s42) are swings at a HUMAN while the HUNT step was closed. They were correctly refused under CONFLICT-03's pair rule. BASE has about 25 such refusals for wolf 49.
- At death, both wolves have hunger 100, hp 1, and EVERY food step closed: FORAGE (no food node with charges), SCAVENGE (no carcass in reach; 0 carcasses), HUNT ("no creature it can eat and believes it can overcome"), EARN / ASK.
- In BASE, the same wolf 49 is at hunger 100 with no ways open at t4069 (hp 39), heading the same way, only slower.
- #992's lawful change (the goblin strikes back: 2-3 hits taken) makes its hp fall faster, so it dies inside the window.

## Scope
1. Read why a starving predator has no fallback: is it the ecology (no carcasses, no meat source), the hunt belief (CONFLICT-03 can_overcome, which the power-judgement seam will host), or the step ladder (no last-resort step for a starving body)?
2. A fix ruled by rpg-designer, kind-neutral and from properties, with mechanic-scenario tests and a failing control.
3. Re-run the gate: the two wolf rows are gone or re-attributed with a cause.
4. OWNER DIRECTION (#715 7094165498, item 1), folded in by lead-planner-u24:
   - A bounded hunt: a hunt ends with a typed end after a data-declared limit (the code has no time bound on a hunt today, per the lead's read at 13844fee8). The limit is a data setting, not a code constant.
   - Prey slightly easier to catch. rpg-designer picks the mechanism from properties (for example a speed or readiness change), never from kind names; the value lives in data.
   - The exact values go to the owner as numbers BEFORE they enter data.
   - Ecosystem effects are measured and reported; any extinction trip goes to the owner (§12.5). The owner: "we can balance it later if that destroy the ecosystem".

## Out of Scope
- #992's permission rule (correct, owner-accepted).
- Any other V3 row.

## Acceptance Criteria
1. The cause is read (inspected/executed) and named.
2. The fix lands with its tests; the gate re-run shows the 2 rows gone or re-attributed.
3. The scoped known entry for these 2 rows is removed (#998's V3 wolf entry, which expires 2026-12-15).
4. A hunt past its data limit ends typed (a mechanic-scenario test plus a failing control); the prey-catch change is from properties only, and its values carry the owner's approval comment id.
5. The ecosystem report (populations against the base, extinction trips) is attached and read by rpg-designer.

## Known entry (testing-planner drafts it)
- It names exactly the 2 rows above and cites this ticket.
- It expires on the EARLIER of this ticket's fix landing or 2026-12-15.
- Separately, #994's entry SHRINKS when #992 lands, to CF/45 goblin 30 only. FLW/42 goblin 30 and FLW/45 human 5 are retired with "no longer occurs after #992 (#715 <id>); the cause ticket stays open".

## Related Tickets
- #998 (the V3 wolf known entry this ticket retires; expires 2026-12-15)
- TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS (#992, the exposer)
- TCK-20261122-AN-ARENA-OF-PREDATORS-AND-PREY-SHOWS-HOW-ATTACKED-BODIES-REACT
- TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM (the hunt belief's home)
- TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM

## Related Docs
- docs/world_rules/capability-progression/conflict-combat.md (CONFLICT-03); docs/world_rules/life-body/survival-needs.md (SURV-02, SURV-07)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wolfstarve_992_run/ (sealed; transit 87849eb3c); #715 7081215688

## Related Code Areas
- src/ai/goals/opening_steps.py (HUNT, SCAVENGE, HUNT_EAT_RAW steps); src/engine/appraisal.py (can_overcome)

## Assumptions / Open Questions
- Whether 0 carcasses is a world-content fact or a lifecycle effect is unknown.
- Order (#715 7094165498): systemic_foundation backlog, behind #995 and #996 unless the owner rules it ahead. No dispatch until they settle.

## Durable state, lifecycle and clocks
None.

## Problem

A starving meat eater with no carcass and no weaker prey near had no way left to food: it believed it could not win against an equal, and it never looked for living game farther off.

## Approach

At the starving line a hunter also starts on an equal it can eat (the one power judgement, no second comparison); a merely hungry one does not. The other ways out come from the same batch: the longer reach, the remembered sighting and the search for living game. The time limit on a hunt became "a chase ends when it stops gaining" (divergence 2.361).

## Revert Path

Revert this ticket's commit: hunters start again only on prey they believe they can overcome, and the known-entry for V9 comes back.

## Implementation Notes
**2027-01-02, rpg-planner: takes over TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL and belongs to the milestone "creatures look after themselves" (rpg-designer).** In daily run 53211483095 31 wolves and 31 spiders stood at hunger 95 or more for over 1,500 ticks without a meal, many without any known way to food; in the same run wolves died out in 7 of 14 worlds. The same bodies also went unrested for thousands of ticks: recount TCK-20261125-A-COHORT-IN-FRONTIER-NEVER-SLEEPS once these eat.
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** The rows that raised it are gone and the owner held it. M1 to M4 change who can catch whom, so numbers set now would not last. Keep in mind: Owner direction #715 7094165498: a time limit on a hunt, prey slightly easier to catch, values shown to the owner first.
- The read kit's next version stores the first NON-null DeathRecord, and classifies hunt ends by reason (OUT_OF_RANGE as out of range). Both are disclosed defects of kit ecd6f8d8 (rpg-designer).
- 2026-11-30 note: its rows (frontier_living_world s42 e47, s45 e49) are absent on main a6500f95e in gate runs 46349547413 and 46351293965 (designer's read 5cd36047; cause unread, no attribution). This ticket stays open (HELD by the owner); it is not closed. Its known entry was removed in the same PR as the close of the three row tickets; a returning row reads UNOWNED and turns the gate red.

**2027-01-02, hunt batch run 4 (plan section 5 of TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH).**

Decided:
- `appraisal.strong_enough_to_start`: band above, or an equal band once hunger is at `STARVING_LINE` and the body can eat the other. Read by `appraise` and `may_start_on`; `can_overcome` is unchanged (WARY reads it). The equal test is the one power judgement, no second comparison.
- In `may_start_on` the side-defence test now only adds permission, so a starving body with help value 0 keeps its hunger tie against a body that struck its side.
- The time limit on a hunt is replaced by "a chase ends when it stops gaining" (delivered, divergence 2.361). "Prey easier to catch" is not built; it waits for a new count.

Tried and failed: a scene that made the wolf equal to a person by weakening only the wolf was wrong, as the stronger person drove it off; both sides of an equal pair now have the same attack.

Open: before it has fought an individual, the hunter judges its kind's believed rank, so "equal" can be a body that is really stronger.

The gate re-run and the V9 entry: done, see Test Summary.

Moved pins: none seen. Changed old tests: none.

## Test Summary

- The starvation check (V9) through the gate harness at aa5e4d23d, 15 (world, seed) pairs, the 14 of the known-entry among them: 0 violations each.
- `tests/unit/engine`, `ai`, `strategic`, `content`, `tactical`: 6781 passed, 3 skipped.
- 21 hunt, hungry, search and carcass scenarios with `tests/unit/tools` and `observability`: 3908 passed, 2 skipped, 1 xpassed, 3 failed under load; their 2 files rerun alone: 69 passed.
- `tests/architecture`: 406 passed. `tests/tools`: 10001 passed, 1 xfailed, 1 failed (`test_paths_under_tmp_are_bound_again_after_the_tmp_mount`: the worker's test temp directory is not under `/tmp`).
- mypy: no new errors. Import contracts: 18 kept. Code health: 0 new, 0 worse.

## Files Changed

- src/engine/appraisal.py, src/engine/decision/strike_candidates.py, docs/mechanics/04_strategic_cognition.md, tools/test_architecture/rpg_gate_known.yaml, tests (see the batch)

## Completion Summary

A starving hunter dares an equal, people included, where a merely hungry one does not; a starving person still hunts no people. The starvation check is clean in all 14 (world, seed) pairs of its known-entry, so the entry is removed. Main was not run beside it: which merge since 2026-12-13 mended which pair is not known.
Two points of the scope went elsewhere. "Prey slightly easier to catch" is not built; it stands, with the new kill counts, in TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-WITH-ITS-PACK-OR-LEAVES-FOR-NEW-LAND. Wolves drained by harmful land while they search go with the danger tickets (TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE). The ecosystem figures for three worlds are in TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH, Test Summary. They cover 4,000 ticks; whether a kind dies out later is for the long test of the milestone.
