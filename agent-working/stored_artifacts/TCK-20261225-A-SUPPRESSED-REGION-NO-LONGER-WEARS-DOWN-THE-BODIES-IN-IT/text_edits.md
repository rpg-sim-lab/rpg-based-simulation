---
status: active
layer: world
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT
date: 2026-12-26
tags: []
---

# Text edits: a suppressed region no longer wears down the bodies in it (rpg-designer, 2026-12-26)

For TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT. Written against main dca88986a. INSPECTED, nothing run.
Each BEFORE block stands exactly once in its file on that commit (checked by script). Apply in the PR that removes the code, not earlier.

**Statuses: none changes.** LAW-03 stays PARTIAL and TERR-01, TERR-02, TERR-03 keep theirs. The evidence moves from the penalty to "who a building serves or hires": a building serves or hires a body only while the faction that holds its region is not hostile to that body. That is a real effect of place plus affiliation, and it runs in every world. The remaining gate (no sabotage, recruiting or theft in a suppressed region) is no evidence for LAW-03: it depends on the place only and binds everybody.

## 1. docs/world_rules/institutions-politics/law-enforcement.md
### 1a. LAW-03 evidence
BEFORE
```text
this engine.** `region.suppression_active` combined with `entity.identity.faction !=
region.owner_faction_id` (`src/engine/town_resolution.py`) applies a real, scoped combat
penalty only to entities of a non-controlling faction physically located in a suppressed
region — a live instance of exactly the location-plus-affiliation scoping shape this Rule
requires, though built for a military-suppression mechanic, not a law/rule mechanic. No
mechanism scopes a *law* or *institutional rule*'s own applicability this way, since no
in-world law concept exists at all (LAW-01's own finding).
```
AFTER
```text
this engine.** A building serves or hires a subject only while the faction that holds the
building's region is not hostile to that subject — a live instance of exactly the
location-plus-affiliation scoping shape this Rule requires, though built for trade and work,
not as a law/rule mechanic. No mechanism scopes a *law* or *institutional rule*'s own
applicability this way, since no in-world law concept exists at all (LAW-01's own finding).
(Until 2026-12 this evidence was a combat penalty on strangers in a suppressed region. It was
removed: it lowered stored values for good, and nothing ever switched it on.)
```
### 1b. Repository Findings
BEFORE
```text
  exists elsewhere in the engine** (`region.suppression_active`), **but is not applied to any
  law/rule concept**, since none exists. See LAW-03 above; cross-referenced in
```
AFTER
```text
  exists elsewhere in the engine** (who a building serves or hires), **but is not applied to any
  law/rule concept**, since none exists. See LAW-03 above; cross-referenced in
```

## 2. docs/world_rules/institutions-politics/politics-authority.md
BEFORE
```text
  though no law/rule subsystem yet consumes it.** `region.suppression_active` combined with
  `entity.identity.faction != region.owner_faction_id` applies real combat penalties to
  entities in enemy-controlled, suppressed territory (`src/engine/town_resolution.py`) — a
  live example of location-plus-affiliation-scoped effect, the same general shape
```
AFTER
```text
  though no law/rule subsystem yet consumes it.** A building does not serve or hire a subject
  to whom the faction holding its region is hostile — a
  live example of location-plus-affiliation-scoped effect, the same general shape
```

## 3. docs/world_rules/README.md
BEFORE
```text
  `owner_faction_id` is actively read as both control (taxation, suppression) and, per
```
AFTER
```text
  `owner_faction_id` is actively read as both control (taxation, who is served) and, per
```

## 4. docs/world_rules/scenarios/places-territory-batch-11a.md
BEFORE
```text
found `owner_faction_id` is actively read as both control (taxation, `suppression_active`)
```
AFTER
```text
found `owner_faction_id` is actively read as both control (taxation, and then a combat penalty that was removed in 2026-12)
```

## 5. docs/world_rules/places-culture/territory-control.md
### 5a. TERR-01 evidence
BEFORE
```text
tax/maintenance pass and `region.suppression_active`'s combat-penalty check both read it as
```
AFTER
```text
upkeep pass, the tax on a sale or wage, and the check of whom a building serves all read it as
```
### 5b. TERR-02 evidence
BEFORE
```text
effects (tax collection, `suppression_active` combat penalties for non-controlling-faction
entities, `region_trauma`/pricing) — confirmed control is not entirely inert once assigned, it
```
AFTER
```text
effects (tax collection, upkeep paid from the holder's treasury, whom a building serves or
hires) — confirmed control is not entirely inert once assigned, it
```
### 5c. TERR-03 evidence
BEFORE
```text
`TownResolutionSystem`/`suppression_active`, and documented as "Sovereignty override").
```
AFTER
```text
`TownResolutionSystem` and by the check of whom a building serves, and documented as
"Sovereignty override").
```
### 5d. Inherited jurisdiction entry
BEFORE
```text
instance of it exists to check either. The one real, adjacent mechanism —
`region.suppression_active` combined with faction affiliation — remains a military-suppression
effect, not a law/jurisdiction mechanism, per Batch 10's own prior finding.
```
AFTER
```text
instance of it exists to check either. The one real, adjacent mechanism — a building serves or
hires no one to whom the holder of its region is hostile — is a rule of trade and work, not a
law/jurisdiction mechanism.
```
### 5e. Repository Findings, control
BEFORE
```text
  representation of at least **control** (tax collection, `suppression_active` combat
  penalties) and **sovereignty** (`PlaceState`'s own field comment: "Sovereignty override")
```
AFTER
```text
  representation of at least **control** (tax collection, whom a building serves or
  hires) and **sovereignty** (`PlaceState`'s own field comment: "Sovereignty override")
```
### 5f. Repository Findings, jurisdiction
BEFORE
```text
  `region.suppression_active` combined with faction affiliation is a real location-plus-
  affiliation-scoped effect — but a military-suppression mechanic, not a law/jurisdiction
  mechanism, since no law concept exists (Batch 10's own LAW-01 finding, reused here).
```
AFTER
```text
  Whom a building serves or hires, by the holder of its region, is a real location-plus-
  affiliation-scoped effect — but a rule of trade and work, not a law/jurisdiction
  mechanism, since no law concept exists (Batch 10's own LAW-01 finding, reused here).
```

## 6. docs/world/regional_sovereignty_runtime_contract.md
### 6a. The table of effects
BEFORE
```text
| Sovereignty debuffs | Entities of another faction in a region with `suppression_active` | Stat modifiers applied by `town_resolution.py` |
```
AFTER
```text
| Suppression gate | Everybody in a region with `suppression_active`; no world switches it on | Sabotage, recruiting and theft are refused (`REGIONAL_SUPPRESSION`) |
```
### 6b. The heading
BEFORE
```text
## Sovereignty debuffs
```
AFTER
```text
## Suppression
```
### 6c. The rule
BEFORE
```text
**Today's rule:** `src/engine/town_resolution.py` (`TownResolutionSystem.resolve`, wired in the `town_resolution` phase at `src/engine/pipeline.py:339`). In a region with `suppression_active`, an entity whose faction is not the region owner takes ATK -20%, DEF -20% and SPD -10% (`atk_delta`, `def_delta`, `speed_delta`).
```
AFTER
```text
**Today's rule:** in a region with `suppression_active` nobody can sabotage, recruit or steal. It changes no body's values. Nothing in `src/` switches it on.

**Removed (TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT):** strangers lost 20% attack, 20% defence and 10% speed, and everybody lost 5 readiness a tick. The first was taken off the stored values again at every pass and never given back; the second also hit the land's own defenders. If held land shall weigh on strangers later, it comes back as a held state with its factor in data, once regions store their real owner.
```
### 6d. The older removed service, last sentence only
BEFORE
```text
 Do not treat these constants as the live numbers.
```
AFTER
```text
 No such penalty exists today.
```
### 6e. Regression tests
BEFORE
```text
 — the suppression action-legality gate (`REGIONAL_SUPPRESSION`). No test found asserts the stat debuff of `town_resolution.py`.
```
AFTER (name the PR's new test after this sentence)
```text
 — the suppression action-legality gate (`REGIONAL_SUPPRESSION`). A body in a suppressed region keeps its attack, defence, speed and readiness.
```
### 6f. Delete this line
BEFORE
```text
- Note: the stat debuff in `town_resolution.py` has no test of its own
```
AFTER
```text
```
### 6g. Extension rule 1
BEFORE
```text
1. The live debuff is `town_resolution.py`'s `suppression_active` branch. The retired `apply_sovereignty_debuffs()` (deleted in R3a) had different numbers; reviving it would be a behaviour change (document it in intentional_divergences.md first).
```
AFTER
```text
1. No sovereignty penalty on a body's values exists. A new one is a held state with its factor in data, never a change of stored values, and is a behaviour change (document it in intentional_divergences.md first).
```

## 7. docs/world/affiliation_mutation.md
The two reads it counts are the old levy (gone since #536) and the penalty (gone with this PR).
BEFORE
```text
(`entity.identity.faction != region.owner_faction_id`, taxation and suppression) are structurally
```
AFTER
```text
(`entity.identity.faction != region.owner_faction_id`, taxation and suppression; both removed
since, so neither exists today) were structurally
```

## 8. docs/mechanics/05_world_evolution.md
The Bible states the readiness drain as a law; I missed this in my first list. Without this edit the PR would contradict the Bible.
BEFORE
```text
*   **Suppression**: If a region is "Suppressed," entities lose **-5.0 Readiness** per tick, significantly slowing down their action frequency.
```
AFTER
```text
*   **Suppression**: If a region is "Suppressed," nobody can sabotage, recruit or steal there. It changes no body's values: a body that enters keeps its attack, defence, speed and readiness. No world switches it on today.
```

## 9. New divergence entry (number at merge)
```text
### 2.NNN A Suppressed Region No Longer Wears Down The Bodies In It (TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT)
- **Behavior**: Before: in a region with `suppression_active`, each town pass took 20% attack, 20% defence and 10% speed off the stored values of every body not of the holder's faction, and never gave them back; and every body there lost 5 readiness a tick, the holder's own people too. After: neither happens. The refusal of sabotage, recruiting and theft in such a region stays.
- **Disclosed**: nothing in `src/` sets `suppression_active` and no world declares it, so no world changes. The region field stays, so the state hash does not move.
- **Rationale**: **Bug Fix**: a condition of the place must end when the body leaves it or the condition ends.
- **Verification**: <the PR's test>
```

## Leave as they are
- `docs/audits/D17_documentation_currency.md`, `docs/plans/simulation_semantic_control_plane/rollout_plan.md`, `docs/compliance/checklist.md` and the archive: records of past work.
- `docs/core/state.md`: it already names only the gate.
- `docs/world_rules/review-exports/places-territory-batch-11a-review.md`: an export of a past review.
- `intentional_divergences.md`, the readiness entry of 2026-08 ("suppression drain -5.0/tick"), and parity rows COMB-298, PROG-011 and the strategic `test_regional_suppression` row: they record what was true then, or the gate that stays. The ledger is updated at the milestone; note there that COMB-298's list of drains lost one.

## For the code, seen while reading
`apply_plan.py` counts a region with `suppression_active` as "hazard active". That reason ends with the readiness drain, so the flag should leave that condition too.
