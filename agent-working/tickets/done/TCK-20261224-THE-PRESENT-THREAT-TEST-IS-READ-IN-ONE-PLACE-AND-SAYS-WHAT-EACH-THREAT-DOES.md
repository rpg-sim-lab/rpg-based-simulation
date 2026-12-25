---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES
phase: done
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES

## Title
The present-threat test is read in one place, and says what each threat is doing

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R3

## Estimate
files 8; src medium; layers 2

## Request Summary
Small PR (b) before the scored brain's first slice (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA; owner #1093 8025134361, 8026826158). It is correct on its own. **Starts when #1289 and the small PR (c) are merged** (#1276 is merged, 1789e42cf). The small PRs share files, so they land one after another: (c), this one, (d). The text below is the approved plan for this PR; the whole slice's plan is in that ticket's artifacts folder.

## Scope
**Files:** new `src/engine/decision/__init__.py`, new `src/engine/decision/threat_reading.py`; `src/engine/{tactical,tactical_threat,tactical_rest,work_wake}.py`; `src/ai/goals/present_threat.py`; `registries/mechanisms.yaml` (its rows cite `present_threat_terms`, `present_threats`, `safety_retreat_warranted`).

**Change:**
`read_threats(entity, hostiles, state) -> ThreatReading`. The reading holds the group terms in today's order (WOUNDED, ADJACENT, TARGETED, CLOSING, OUTMATCHED), one `ThreatFacts` per body (id, distance, adjacent, coming for me, closing), and `is_present`. It replaces `present_threat_terms` and `present_threats`, which are deleted. `ThreatTerm` and the three constants beside it move to the new module, and `tactical_threat` imports from it, never the reverse.

**Which list each caller passes stays as it is.** This is what keeps behaviour identical:

| Caller | List today, unchanged |
|---|---|
| Panic flight in `evaluate_entity_intent` | `perceived_threats` over the neighbours (catalog hostility) |
| Safety retreat, same function | `hood.hostiles` (pair relation), a different list |
| `tactical_rest.in_danger` | the caller's list |
| `held_work_is_threatened` | `perceived_threats` within 10 tiles |
| `present_threat_to` (retreat scorer, `retreat_outcome`, `retreat_window_update`, `escalated_need_takes_switch`) | `perceived_hostiles` |

## Out of Scope
`acting_threat_to`, `need_yields`, `_threat_resolved` (it asks another question), who is hostile, any distance or window, `src/systems` imports.

## Acceptance Criteria
- AC1: a grid test of term lists, written and passing on the parent commit first, passes unchanged after. Rows: wounded alone, idle far hostile, adjacent, coming, closing, one equal and two equal near, no hostiles.
- AC2: no pinned state hash is edited.
- AC3: `judge_power` is called as often as before (one per hostile within 4 tiles, none without hostiles), by a counting test.
- AC4: a scan test: nothing else in src builds the term list.
- No scenario: no behaviour changes. If a hash moves, stop and report.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (parent; its PR 2 needs this)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/engine/contracts/tactical_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
See Scope.

## Assumptions / Open Questions
- Code facts were read at origin/main 9fabe2a8c; #1276 is merged (1789e42cf) and its files were read again on main at a4c709a03. Nothing was run. Read them again on the head you start from.
- Hashes and pins: rpg-planner rules on each one that moves. No ledger or divergence edit; name the rows in the PR body.

## Durable state, lifecycle and clocks
none.

## Problem
`present_threat_terms` (src/engine/tactical_threat.py): the test is one function over a list, but its callers ask it in five modules and get back a flat list of terms. The scored brain needs the facts per body.

## Approach
As in Scope; one PR with its own tests, before the scored brain switches over.

## Revert Path
revert the PR.

## Implementation Notes
- AC1: the grid was committed and run on the old code (q446 at 17ae93619: 11 passed), with two rows added on rpg-planner review for the order of all five terms. Its old-code fallback import was then dropped (rpg-planner); rows and expected lists unchanged.
- Other tests that imported the two removed functions call `read_threats` instead; no expectation changed.

## Test Summary
- tests/unit/engine/test_threat_terms_grid.py (AC1); tests/unit/engine/test_threat_reading_is_the_one_place.py: counts the `judge_power` calls (AC3: one per hostile within 4 tiles, none without), the per-body facts, and scans that nothing else in src builds the term list (AC4).
- Run locally: the grid on the old code only, and code-health. The tests on the new code were not run locally; CI is the result.

## Files Changed
- docs/engine/contracts/tactical_contract.md
- docs/mechanics/04_strategic_cognition.md
- registries/mechanisms.yaml
- src/ai/goals/present_threat.py
- src/engine/decision/__init__.py
- src/engine/decision/threat_reading.py
- src/engine/tactical.py
- src/engine/tactical_rest.py
- src/engine/tactical_threat.py
- src/engine/work_wake.py
- tests/unit/combat/test_flight_uses_the_present_threat_test.py
- tests/unit/engine/test_acting_hostile_is_an_act_not_a_state.py
- tests/unit/engine/test_biological_needs.py
- tests/unit/engine/test_closing_is_an_act_only_while_recent.py
- tests/unit/engine/test_coming_for_reads_only_observables.py
- tests/unit/engine/test_in_danger_reads_a_hit_the_subject_felt.py
- tests/unit/engine/test_present_threat_weights.py
- tests/unit/engine/test_safety_retreat_needs_present_threat.py
- tests/unit/engine/test_threat_reading_is_the_one_place.py
- tests/unit/engine/test_threat_terms_grid.py

## Completion Summary
The present-threat test is read by one function, `read_threats`, which also says what each body is doing. No behaviour changes; each caller passes the list it passed before. No pinned hash is edited.
