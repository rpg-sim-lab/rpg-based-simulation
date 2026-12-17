---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
date: 2026-12-17
tags: [combat, cognition, content]
---

# M1 item 2, PR1: DRAFT test plan

Companion to `rpg-implementer-item2-pr1-plan.md`. Nothing here was run; paths and existing test patterns were inspected in `/mnt/data2/rpg-wt/places-s3`.
Tests pass their own `PowerSettings` or a temp catalog where the exact value matters, so designer retuning does not break them.

## Settings: `tests/unit/content/test_power_settings.py` (copy `test_pursuit_settings.py`)
- C1 shipped file loads with no schema error.
- C2 changing a value changes the catalog fingerprint.
- C3 missing record -> `PowerSettingsError` naming the file.
- C4 refused: 2 or 4 cuts; equal or descending cuts; 0, negative, NaN or bool cut.
- C5 refused: `band_step` <= 1; confidence key missing or extra; value outside [0, 1]; radius or min bodies 0.
- C6 `band_of`: just below, exactly at (moves up), just above each cut; 0 -> 0; very large -> 3.

## Kinds: `tests/unit/content/`
- K1 each new field accepts its vocabulary and refuses anything else.
- K2 absent `danger` reads as the kind's power band.
- K3 every shipped species declares speed, temperament, group_habit (only once the designer's table is in).
- K4 `CAT-BAND-001` reports a synthetic mismatched archetype as INFO, reports nothing for a matching one, and the catalog still loads.

## Seam: `tests/unit/engine/test_power_judgement.py`
Bodies built with real `EntityState` factories and warmed content; at least one fixture from a compiled world (hand-built bodies differ in species and stats).
- J1 equal bands -> `can_overcome` False, at each level including 3 v 3.
- J2 one band above -> True; one below -> False.
- J3 wolf (1) vs a person believed medium, wounded -> True.
- J4 clamps: wounded band-0 target stays 0; band-3 plus company stays 3; wounded band-0 observer stays 0. A case where clamping only once differs from clamping per step (3 + company - condition).
- J5 hp exactly half is not "under half"; one below is (both sides); odd max_hp.
- J6 wits small: KIND_BELIEF even with a long-standing model and fight outcomes.
- J7 wits medium, no model: KIND_BELIEF; model updated this tick only: KIND_BELIEF; updated on an earlier tick and perceived now: OBSERVED (per Q4).
- J8 fight outcome: FOUGHT with the current true band, also when the body has levelled since (13.6 case) and when not perceived now.
- J9 KIND_BELIEF: changing the other's atk/def/max_hp (hp fraction held) changes nothing (the B1 property). Undeclared species or belief -> 1.
- J10 company: +1 at exactly 2 bodies at distance 4; none with 1; none at distance 5.
- J11 the observer and `other` are never counted.
- J12 dead, lodged or unperceived bodies are not counted.
- J13 a body with a different verdict is not counted (hostile vs neutral; eats-me vs not).
- J14 more than 5 perceived bodies (saliency cap): result pinned and deterministic; report it to the designer if the cap can hide company.
- J15 night: a body the gate loses at night neither gives OBSERVED nor counts as company.
- J16 `confidence` equals the data value for each basis.

## Architecture: `tests/architecture/` and existing guards
- A1 state fingerprint and entity cognition identical before and after a `judge_power` call covering all three bases.
- A2 same inputs twice -> equal results, independent of entity insertion order.
- A3 source test: no module in `src/` outside its own file imports `power_judgement` (PR2 removes this test).
- A4 existing guards stay green: `test_no_name_switches_in_decision_paths.py`, `test_no_new_hardcoded_gameplay_truth.py`, the P1 perceived-neighbours guard (`test_decisions_read_bodies_through_perception.py`), `tests/mechanic_scenarios/test_hungry_wolf_meets_a_wounded_person.py` (xfail still xfails).

## No hash move
- Claim [inferred]: no caller, no state field, so state and record hashes do not move. The catalog fingerprint does change (new family, new species fields).
- Check: a base-vs-branch record-hash comparison on the gate worlds. **Needs an rpg-planner host slot.** Also confirm with that run that a stored provenance manifest carrying the old catalog fingerprint is not rejected (`kernel.py:335-365`).
- The same slot covers the compiled level-1 stat confirmation for the mismatch list.

## S10 run (only with a host slot)
1. Targeted: `tests/unit/content tests/unit/engine tests/unit/combat tests/unit/domains tests/unit/cognition tests/unit/core tests/unit/worldassembly tests/unit/worldbuilding`.
2. `tests/architecture tests/mechanic_scenarios`.
3. Content schema and species fields change, so also whole `tests/unit`, `tests/integration`, `tests/tools` (value-change rule), and `@slow` tests in touched domains.
4. Grep tests for each changed module name (`content.schema`, `content.repository`, `content.validator`, `memory_store`, `phase.opponent_subject_key`) and for species-field or family-count pins.
5. `make typecheck-py` (mypy gate).
6. `lint-imports --config codebase/structure/importlinter.toml`.
7. `python3 -m codebase.health check`.
8. `validate_frontmatter.py` for the ticket and artifacts; `make knowledge-index-update` after the register edit.
Each step: rc 0 and a non-empty output ending in its summary; compare collected with ran; red checks by test id against the base.
