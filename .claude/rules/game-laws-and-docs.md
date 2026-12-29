---
paths:
  - "src/**"
  - "data/**"
  - "config/**"
  - "docs/mechanics/**"
  - "docs/engine/**"
  - "docs/core/**"
  - "docs/parity_ledger/**"
  - "docs/architecture/**"
  - "docs/combat/**"
  - "docs/strategy/**"
  - "docs/world_rules/**"
---

# Authoritative Mechanics Rule

The owner's decisions about the game are in `agent-working/lead/rules_in_force_game.md`. Read it before you change game code or game data.

The **Mechanics Bible** (`docs/mechanics/`) and the **Engine Contracts** (`docs/engine/`) are the definitive sources for simulation laws, formulas, and pipeline behavior.

- **Consistency**: All logic changes MUST be consistent with the laws defined in the Mechanics Bible.
- **Parity**: Documentation and source code must remain in semantic parity. If logic changes, update the corresponding doc in the same session. The parity ledger (`docs/parity_ledger/`) and divergence notes are updated once per milestone (#1093 8024911069).
- **Reference**: When explaining or implementing mechanics, cite the specific chapter in `docs/mechanics/` or the contract ID in `docs/engine/`.
- **Divergence**: Any intentional behavior change that differs from the Mechanics Bible MUST be recorded in `docs/guidelines/intentional_divergences.md` with a rationale class (`Hardened` / `Enforced` / `Unified` / `Stabilized` / `Bounded` / `Bug Fix` / `Intentional Gameplay Change`) and a `Verification` test path.
- **Precedence**: In case of ambiguity between legacy behavior and the V2 Mechanics Bible, the Mechanics Bible takes precedence.

### Mechanics Bible — `docs/mechanics/`

Chapters 01–04, 06 and 07 are Certified Level 1 (Authoritative): every formula is verified for bit-identical parity with source code. Chapter 05 is Partially Verified: 2 numeric constants (resource respawn interval, trauma delta per death) are not yet verified against source (`docs/mechanics/README.md`, "Compliance Status").

Chapters in `docs/mechanics/`: 01 entity anatomy, 02 combat laws, 03 economic laws, 04 strategic cognition, 05 world evolution, 06 worldbuilding foundation, 07 social and political dynamics. Also `content_usage_matrix.md` (content resolution rules), `regional_sovereignty.md` (region boundaries). Contents per chapter: `docs/mechanics/README.md`.

### Engine Contracts — `docs/engine/`

The master index is `project_lawbook_m10.md`. Key contracts: `kernel.md` (7-phase deterministic loop), `authoritative_pipeline.md` (refinement phases), `authoritative_mutation_pipeline_contract.md` (mutation rules and apply-path law), `governance_logic.md`, `performance_contract.md`, `known_limitations.md`.

### Core State — `docs/core/`

| File | Covers |
|---|---|
| `state.md` | Immutability law, authoritative vs non-authoritative state partitioning |
| `entities.md` | Entity lifecycle and identity |
| `attributes_and_classes.md` | Attribute definitions and class rules |

### Parity Ledger — `docs/parity_ledger/`

Machine-readable parity tracking. One YAML file per subsystem, schema in `schema.json`.

Each entry has: `id`, `text`, `status` (`verified` / `divergent` / `missing` / `unsupported` / `legacy_verified`), `priority` (`P0`/`P1`/`P2`), `v2_evidence`, `test_path`, `divergence_note`.

**At each milestone:** update `status` and `v2_evidence` for the behavior that changed; add missing entries. `P0` entries require a passing `test_path`.

| File | Subsystem |
|---|---|
| `substrate.yaml` | World generation, authoritative objects, determinism |
| `combat_movement.yaml` | Combat resolution, movement, legality |
| `strategic_cognition.yaml` | AI goal hierarchy, leads, attention bounds |
| `town_resource.yaml` | Resource nodes, harvesting, crafting, economy |
| `progression.yaml` | XP, rewards, skill advancement |
| `social_narrative.yaml` | Reputation, relationships, social events |
| `world_dynamics.yaml` | World evolution, ecology, calamities |
| `infrastructure.yaml` | Replay, telemetry, observability, workers |

### Other Active Doc Areas

- `docs/architecture/` — ADR-shaped design docs (`simulation_watchdog.md`, `performance_optimization.md`, world assembly, world repository layout)
- `docs/combat/` — Combat rulebooks (`combat_movement_overhaul_spec.md`, `observability_rulebook.md`, `rollout_hardening_rulebook.md`)
- `docs/strategy/` — Bounded cognition contracts and test matrices
- `docs/guidelines/design_patterns.md` — Coding and design conventions
- `docs/compliance/gap_analysis.md` — Compliance tracking; `docs/compliance/checklist.md` is historical, the live ledger is `docs/parity_ledger/`
- `docs/testing/test_taxonomy.md` — Test classification rules
