---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE
phase: done
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE

## Title
The score a body keeps on its current goal is this pass's score, not the one from its creation

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 7; src medium; layers 3

## Request Summary
Small PR (d) before the scored brain's first slice (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA; owner #1093 8025134361, 8026826158). It is correct on its own. **Starts when R3c (TCK-20261224-M1-R3C-ADVENTURING-AND-JOB-CHOICE-READ-THE-OCCUPATION-NOT-A-ROLE-NUMBER) and the small PR (b) are merged** (#1276 is merged, 1789e42cf). The small PRs share files, so they land one after another: (c), (b), this one. The text below is the approved plan for this PR; the whole slice's plan is in that ticket's artifacts folder.

## Scope
**Files:** `src/core/strategic.py`, `src/core/update_models/strategic.py`, `src/engine/patches.py` (`StrategicPatch.apply`), `src/systems/strategic_systems/intelligence.py`, ch04 ("Project Switching Compares Live Scores").

**Change:**
1. Core `live_current_score(entity, live_scores) -> Optional[tuple[str, float]]`: project id and value, only when the current project is a `GoalKind`, a live score of the same kind exists, and the value differs. `with_live_current_score` calls it, so both use one matching rule. Its docstring ("never refreshed") is corrected.
2. `StrategicUpdate.project_scores_set: Dict[str, float]`. Add it by hand to `is_noop` and `merge` (later wins per id); both list every field.
3. `StrategicPatch.apply`: after the project records are merged, set `score` on each named project that still exists and is live (`is_live_project`). Never write a whole record.
4. `evaluate_strategic_intent`: split at the point where the goals are scored. The outer part adds the score to whatever the inner part returns, so no return after scoring can miss it: route update, no capacity, switch, orphan, bandwidth, memory, boredom only, empty. The returns before scoring keep the last value.

## Out of Scope
The switch rule, modifiers, `ProjectKind` scores, `process_project_outcome` (no caller in src; it goes to the cuts ticket).

## Acceptance Criteria
- AC1: a project ended or removed in the same tick as a refresh stays ended.
- AC2: every return kind after scoring carries the refresh (one parametrised test); a worker-fast-path return keeps the old value.
- AC3: a `ProjectKind` project keeps its creation score; an unchanged score writes nothing.
- AC4: merge in both orders; an objective change from another writer in the same tick survives.
- AC5, one kernel scenario: a hungry body on a long walk; its stored score rises with its hunger. Control: a body on an adventure project keeps its score.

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
no new state field, only a new writer of `ProjectState.score`.

## Problem
A goal project that stays current keeps the score it got when it was created. ch04 already says that switching compares live scores.

## Approach
It moves the hash of almost every body that holds a goal project. Inside PR 2 nobody could tell those changes from the brain's. It is also correct alone: ch04 already says switching compares live scores.

PR body must say: capacity trimming ranks by `score`, so another project may be dropped; the recorder's `source_goal_score` becomes the live value; a score can be more than one pass old.

## Revert Path
revert the PR; the last refreshed values stay in saves and load normally.

## Implementation Notes
`live_current_score` (core) is the one rule; `with_live_current_score` calls it. `StrategicUpdate.project_scores_set` is staged by `evaluate_strategic_intent`, which adds it to whatever `_evaluate_strategic_intent` returns; `StrategicPatch.apply` sets the score on a live record only. The guard tests, the code-health rows, the tuning-literal allowlist rows (with `renamed_from`) and the place-lookup row follow the body to its new name.

## Test Summary
Unit tests for AC1 to AC4 and one kernel scenario with a control for AC5 (tests run in CI). No stored hash went red. A host probe of the scenario showed the stored score go 10.0, 45.9, 46.9 as the pass ran at ticks 19 and 39. The last CI run before this closure had one red, a fixture fault in the orphan-return case, fixed here; the PR's checks give the final verdict. No SimQ run.
Known gap: `intentional_divergences.md` section 2.79 and parity row STRAT-279 still say nothing is written for a kept project; both are due at the milestone.

## Files Changed
src/core/strategic.py, src/core/update_models/strategic.py, src/engine/patches.py, src/systems/strategic_systems/intelligence.py, docs/mechanics/04_strategic_cognition.md, two new test files, four adjusted tests or allowlists, codebase/baselines/code_health_exceptions.jsonl.

## Completion Summary
The score a body keeps on its current goal project is this pass's score. Every strategic pass that scores the goals writes it, on a live record only, and writes nothing else on that record. A pass that returns before scoring keeps the last value.
