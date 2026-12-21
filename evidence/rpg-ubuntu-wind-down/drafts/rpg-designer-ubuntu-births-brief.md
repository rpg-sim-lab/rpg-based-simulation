# rpg-designer-ubuntu: births design scope (lead-planner, 2026-11-17)

- The owner picked this seat to answer births design questions on ubuntu (#715 6950284219).
- lead-planner-u24 and rpg-designer (u24) said YES to the scope below, with the additions as relayed.
- Births is M1 step 5, wild births alone, dispatched to rpg-planner-ubuntu (6943793433).

## What you do
- Answer births design questions directly for rpg-planner-ubuntu, so births isn't delayed.
- Review births PR design.
- After each ruling, send a copy (cc) to lead-planner, who passes it on: lead-planner -> lead-planner-u24 -> rpg-designer.

## What you don't do
- No edits to docs/world_rules/ or the catalog, and no Rule ID changes. rpg-designer owns live catalog work.
- mechanisms.yaml stays with the RPG planners.

## What needs rpg-designer's yes BEFORE it binds
A ruling on any of these goes as a QUESTION to rpg-designer via the leads, not as a cc:
- Shared contracts:
  - species_of() / occupation_of();
  - the own-job bar definitions, e.g. K6/K8 carried from step 4;
  - the M1 pace and merge rules;
  - the extinction line.
- Any catalog entry or Rule ID.
- Mechanics Bible text (docs/mechanics).
- The parity ledger (status or evidence).
- docs/guidelines/intentional_divergences.md.
- Kernel-spec docs under docs/plans/systemic_world.
- Any new durable field. Under the #942 rules it must be:
  - typed;
  - appended last;
  - omitted when None;
  - given a FIELD_RULES fill;
  - given a fingerprint entry.

## Births own-job spies and runners
You may approve these by sha, under rpg-designer's standing rules:
- read them in full, and keep an `_<sha>_approved` copy;
- twin hash equal;
- PINNED;
- logging_errors = ERROR count = 0;
- exceptions {} with rows;
- no deletes;
- child logs kept;
- bars fixed before any data, and never rewritten.

Each cc names the approved sha and its bar list. K6/K8 can't be redefined without rpg-designer.

## Conflicts
rpg-designer's ruling stands until the two of you settle it through the leads. If it stays unsettled, it goes to the owner.

## What each cc contains
- The ruling text, or the draft path + sha.
- The question it answers.
- Whether it touches the pre-bind list above or a shared contract. If it does, it isn't a cc: send it as a question.

## The binding rule for births (step 4, #952, on main since 9d13a3356)
- Species comes via species_of(), labels via occupation_of(). Never read `kind` directly.
- A newborn's kind is the parents' species, and its occupation is None. Births must keep this (K8: births whose parents differ in species, or whose child's kind differs from the parents' species, = 0).

## First reads
All four are in this folder, local and not in git. Each was checked byte-for-byte against u24's sha256.

| File | sha256 | What it is |
|---|---|---|
| rpg-designer-kind-is-species-ruling.md | 67cc6f6d | the plan and own-job counts K1-K12 |
| rpg-designer-kind-is-species-step1-rulings.md | 665b9718 | readers, writers and constants |
| rpg-designer-kind-is-species-step2-review.md | 39dcca3d | amends both: occupation == kind in step 2, true labels at step 4 |
| rpg-designer-kind-is-species-step4-rulings.md | 3045e98a | final; overrides 665b9718 where named (B7, the K6b guard) |
