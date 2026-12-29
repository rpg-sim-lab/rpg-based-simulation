---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
artifact_type: plan
date: 2026-12-29
tags: [social, cooperation]
---

# Implementation Plan

## Summary
One pure module, `src/core/trust.py`, knows the scale (-1 to 1), a stranger's value (0) and the one conversion of trust to a share, `(trust + 1) / 2`. Every reader asks it by **holder**, not by dict, so the deciding readers do not change when the later card per known body comes. The writers, the campaign record, the state hash, the presenter and `prune_low_salience` do change with the card. Rules that decide from 0 to 1 ask for the share; grief and party composition ask for the stored value. Every threshold stays where it is. The writer's scale is kept, so stored numbers, checkpoints and campaign records keep their meaning.

Find code by symbol: line numbers are those of b3dd0233d6. The design-fit review is done: FIT_WITH_NOTES (`design_fit_reply.md`), and its notes are taken in here.

## Steps

### Step 1 - The module, and the two writers
**Files:** new `src/core/trust.py`; `src/systems/social_systems/relationships.py`; `src/domains/campaigns/social_memory.py`; new `tests/unit/core/test_trust.py`; `tests/unit/social/test_social_memory.py`.

**Change:** `src/core/trust.py` imports `EntityState` only under `TYPE_CHECKING`. The docstring states the scale, the stranger's value, and that these define the number and are not tuning. Functions, each with a one-line docstring, **none with a default argument**:

```python
def as_share(value: float) -> float:                                      # (value + 1.0) / 2.0
def stored_trust(record: Mapping[int, float], other_id: int) -> float:    # record.get(other_id, 0.0)
def known_ids(holder: "EntityState") -> AbstractSet[int]:                 # holder.social.trust_history.keys(), same order
def trust_in(holder: "EntityState", other_id: int) -> float:              # stored scale
def trust_share_in(holder: "EntityState", other_id: int) -> float:        # as_share(trust_in(...))
def regard_in(holder: "EntityState", other_id: int) -> float:             # bond.sentiment when there is a bond, else trust_in
def regard_share_in(holder: "EntityState", other_id: int) -> float:       # as_share(regard_in(...))
def moved(value: float, delta: float) -> float:                           # max(-1.0, min(1.0, value + delta))
```

- The numbers stay in the expressions, as in the writer today. Fading (a later step) needs the tick and the other body's kind; do not add those arguments now. Do not add module-level number constants: `tuning_literal_scan` would ask for a row in a file of another team.
- `RelationshipService.process_update` (`relationships.py:32,40-42`): keep the copy and the loop; the loop body becomes `new_trust[eid] = moved(stored_trust(new_trust, eid), delta)`. Keep the SOC-196 comment. The arithmetic is the same, so results are bit-identical.
- `SocialMemoryImporter.apply` (`social_memory.py:515-518`): keep the copy and the loop; the loop body becomes `new_trust[eid] = moved(stored_trust(new_trust, eid), score)`. The `dc_replace` below it stays. New: the sum is clamped. It matters only when the entity already holds trust at episode start; it normally holds none.

**Other writers of `trust_history`:** the builder's setup dict (`builder.py:541`) and `prune_low_salience` (`relationships.py:148`). Neither adds to a value and neither changes. The importer runs before the first tick and `process_update` during ticks, so they never race. `src/core/update_models/social.py:87-89` adds deltas: leave it.

**Do NOT touch:** the other fields in `process_update`; `SocialMemoryDecay`; the `trust_delta` amounts.

**Verify:** `test_trust.py`; `test_relationships.py`, `test_social_memory.py`; `lint-imports`.

### Step 2 - The readers that decide from 0 to 1
**Files and changes:**

| File, symbol | Change |
|---|---|
| `src/ai/goals/agreed_task.py` `_trust_in` | delete the function; call `regard_share_in(entity, entry.asker_id)` |
| `src/ai/goals/social_contract_scorer.py:97-102` | the `bond` branch becomes `trust = regard_share_in(entity, contract.source_id)` |
| `src/systems/social_systems/appraisal.py` `calculate_recruitment_cost` | the branch becomes `trust = regard_share_in(candidate, recruiter.id)`; keep the comment on the multiplier |
| `appraisal.py` `appraise_contract` | keep `bond` (the -0.8 gate uses it): `trust_score = as_share(bond.sentiment)`; in the else branch `history_trust = trust_share_in(entity, source_id)` |
| `src/systems/world_systems/groups.py:257-258` | `trust = regard_share_in(member, leader.id)`, drop `bond` |
| `src/engine/tactical.py:266-267` | `trust = regard_share_in(entity, group.leader_id)`, drop `bond` |
| `src/domains/cooperation/services.py:428,494` | `trust = trust_share_in(mb, leader.id)` |
| `src/domains/cooperation/providers.py:80-82` | `for cand_id in known_ids(entity):` with `if trust_share_in(entity, cand_id) > 0.7 and cand_id in self.rank: ids.add(cand_id)` |
| `providers.py:146` | `trust = trust_share_in(entity, cand_id)` |
| `src/domains/cooperation/evaluators.py:138-145` | `trust_score = trust_share_in(requester, candidate.id)`; with a bond `trust_score = max(trust_score, as_share(bond.sentiment))` (decision 1) |

In `providers.py` both 0.7 stay comparisons in `candidate_ids` and `get_candidates`: the literal scan has a row for each, and a 0.7 passed as an argument would leave its row stale.

Which record a rule asks (bond first, or trust only) does not change. Every threshold stays in its present function. In the same commit restage the tests listed in `test_plan.md` section 3.

**Do NOT touch:** any threshold or weight; `ask_settings.yaml`; the grudge, familiarity and public reputation reads; the S2 cut in `phase.py`; `lifecycle.py:200`; `mate_gate.py`.

**Verify:** new `tests/unit/social/test_trust_scale_contract.py`; the restaged tests; `test_no_new_tuning_literals_in_decision_paths.py` passes with its YAML unchanged.

### Step 3 - The stored-scale readers, observability, and the guard
**Files and changes:**
- `src/core/grief_triggers.py:34`: `trust = trust_in(other, eid)`.
- `src/systems/social_systems/party_composition.py` `_candidate_trust_value`: body becomes `return regard_in(actor, candidate.id)`; shorten the docstring to the scale and "a stranger is 0".
- `src/domains/campaigns/orchestrator.py:347`: `trust = stored_trust(mem.relationship_scores, dead_id)`.
- `src/observability/extraction/social.py:65-73`: `for other_id in known_ids(entity)`; `curr_score = trust_in(entity, other_id)`; `is_new = other_id not in known_ids(prior_ent)`; `prior_score = trust_in(prior_ent, other_id)`, used only when it is not new.
- `src/observability/shapers/social.py:111-127`: `is_new = other_id not in known_ids(prior_ent)`; `new_score = trust_in(prior_ent, other_id) + delta_val`. It stays inside the `prior_social is not None` branch.
- New `tests/static/test_trust_is_read_in_one_place.py` (rule in `test_plan.md` section 2).

If a test fixture gives a `social` without `trust_history`, give the fixture the field; do not add a fallback to the module.

**Other writers of the event `social_memory_created`:** the extractor and the shaper, each with its own once-per-pair set. Neither set changes, so nothing is counted twice.

**Do NOT touch:** `plan_revision.py`, `consequence_events.py`, the exporter, `canonical_strata.py`, `state_presenter.py`, the frontend.

**Verify:** the guard; grief, party composition, campaign grief and observability tests pass **without** a changed expectation.

### Step 4 - The scene
**Files:** new `tests/mechanic_scenarios/test_a_body_asks_the_one_it_trusts_more.py`. Staging in `test_plan.md` section 4.

**Do NOT touch:** `tests/helpers/scenario.py`; never build a `Kernel`.

**Verify:** the scene; the good-deed test fails with step 2 reverted (record that run in the ticket).

### Step 5 - Docs
- `docs/mechanics/07_social_political_dynamics.md` section 1: `history_trust = (trust + 1) / 2`, trust stored -1..1, a stranger 0, so 0.5. In the section with the field table add two sentences: the scale has one home, `src/core/trust.py`; rules from 0 to 1 ask for the share, grief and party composition for the stored value.
- `docs/mechanics/04_strategic_cognition.md`: section 7.2 ("else `trust_history.get(candidate.id, 0.0)`" becomes "else the stored trust, 0 for a stranger"); the clan blend (say that `history_trust` is the share); "The bid" (the trust history is mapped the same way, a stranger is one half).
- `docs/simulation/social_systems_contract.md`: trust pipeline step 3, the same sentence. `docs/simulation/domains/social_memory_contract.md`: the import is clamped to -1..1.
- `docs/guidelines/intentional_divergences.md`: a new entry, number **next free** (2.328 is taken by another branch). Title "A Stranger Is Trusted The Same Everywhere, And A First Good Deed Is A Gain". Class **Bug Fix**. Limits: nothing raises trust yet; one abandonment still cuts every tick (S2); a body at -1 without a bond is no longer total distrust when its public name is neutral. S2 can bring trust to -1 without any betrayal, because repeated abandonment writes no bond; that leader's offer can then pass the first gate, though a team-up still fails. Verification: the scene, the per-reader test, the guard.
- `docs/plans/systemic_world/v1_disclosure.md`: S3 is done, with this ticket. S1: the starting value is fixed; trust still never rises, so its text stays otherwise. S2 unchanged.
- No parity-ledger change (once per milestone). Run `make knowledge-index-update`.

**Verify:** `python3 tools/validate_frontmatter.py <path>` for each changed doc that has frontmatter.

## Commits
One per step, in this order, each starting with the ticket ID. Every commit is green.

## Final check
- pytest, whole folders: `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools`, `tests/static`, `tests/simulation_quality`; `@slow` tests of cooperation and social; from `tests/architecture` the boundary, tuning-literal and social-write-path tests.
- mypy: `src/core/trust.py`, `src/core/grief_triggers.py`, `src/systems/social_systems/{relationships,appraisal,party_composition}.py`, `src/systems/world_systems/groups.py`, `src/domains/campaigns/{social_memory,orchestrator}.py`, `src/domains/cooperation/{evaluators,providers,services}.py`, `src/ai/goals/{agreed_task,social_contract_scorer}.py`, `src/engine/tactical.py`, `src/observability/{extraction,shapers}/social.py`.
- `lint-imports --no-cache --config codebase/structure/importlinter.toml`; the code health check; `graphify update .` only in the main checkout.
- PR body: a `Watch: ... Wrong if: ...` line, the SimQ coverage line, and the design-fit verdict. Watch: bands after a leader is lost. Wrong if: a band never ends, or a body asks the one that betrayed it.

## Scope Guards
- No writer that raises trust is connected. No card, no new field, no migration.
- S2 stays. No threshold, weight or data value changes.
- No default argument, no per-reader default, no entry in the guard's list for a reader that decides about one body.
- Trust in information sources, factions, clans and public reputation is another number.
- `tests/architecture` and its YAML files are not edited. If a row there goes red, stop and report.

## Dependency Map
1 before 2 and 3; 2 and 3 are independent, but the guard (end of 3) needs both; 4 needs 2; 5 last.

## Acceptance Criteria Map
| AC | Step | Test |
|---|---|---|
| A first good deed never below a stranger, a first bad deed never above, for every reader; red before, green after | 1, 2, 3 | `tests/unit/social/test_trust_scale_contract.py` |
| Scene with two kinds: betrayed by one, unknown to another; control without betrayal | 4 | `test_a_body_asks_the_one_it_trusts_more.py` |
| A test fails when a reader takes its own default | 3 | `tests/static/test_trust_is_read_in_one_place.py` |

The bad-deed half was never broken, so those rows are green before and after. The same holds for the readers that kept the stored scale. The test file marks which rows were red.

## Anti-Drift Notes
- A failing old test is restaged with `new = 2 x old - 1`, which keeps what it meant. Never move a threshold to make it pass.
- `max(trust, bond)` in the evaluator is not "bond first". Do not unify it with `regard_share_in`.
- Bodies without a trust entry and without a bond must behave bit-identically.

## Revert Path
Revert the PR. The writer's scale is the one kept, so stored values, checkpoints and campaign records stay valid both ways.

## Decided (rpg-planner, 2026-12-29)
1. **Bond sentiment in `evaluators.py:145` is converted too** (step 2). Leaving it raw would keep two scales in one `max`. Effect: a child's bond of 0.8 to a parent reads 0.9, about +0.035 in the fit; a weak bond of 0.2 now beats a stranger.
2. **The campaign importer clamps** (step 1): one rule for adding to trust.
3. **Total distrust from history alone is accepted and disclosed** (step 5, Limits). Thresholds are not retuned, and a real betrayal still refuses through the bond.

## Unresolved Questions
None.
