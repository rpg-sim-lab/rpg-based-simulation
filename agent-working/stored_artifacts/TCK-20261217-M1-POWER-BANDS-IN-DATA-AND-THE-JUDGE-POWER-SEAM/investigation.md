---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
date: 2026-12-17
tags: [combat, cognition, content]
---

# Investigation (source reads only, evidence: inspected)

- Compiled level-1 stats: `worldassembly/resolver.py` (~423, ~1009-1013, `_resolve_entity_stats` ~1137) takes an archetype population's stat profile from the archetype, and `worldbuilding/compiler.py` (~760) copies atk/def/max_hp from the compile context. So archetype profile equals compiled level-1 unless a recipe overrides it.
- Outcomes (Q6): written only by `learning_outcome.apply_combat_learning` (attacker and defender) and `apply_fled_learning` (the fleer, about each evaded hostile). The witness and observation writes in `combat_engagement/phase.py` (~165, ~462) only copy prior outcomes. A witness never writes one.
- `believed_danger_rank` returns 0..3, undeclared = 1.
- Catalog fingerprint (`content/repository.py:561-570`) hashes every family's records, so a new family and new species fields change it. It reaches the run manifest (`engine/kernel.py:357-366`), `worldassembly/resolver.py:695-705` (content_fingerprint, manifest_id) and `worldgeneration/generator.py:335-340`. No reference to it was found in the compiler's state build. Checked-in `data/worlds/*/resolved/` files carry the old value.
- A new family also needs a `content/matrix.py` entry with evidence_tests, a row in `docs/mechanics/content_usage_matrix.md` and `_registries_by_kind`.
- `resolver.py` (~155) puts every non-ERROR catalog issue into assembly warnings, so wiring `CAT-BAND-001` into `CatalogValidator.validate()` would change warnings_count. Decide before wiring.
- "7 gate worlds" is not defined in the repo (the rpg gate config names 3). Inferred: the 7 worlds with merchant_caravan: crowded_frontier, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, simq_scale_stress_seed42, urban_political.
- The compiler path to reuse: `tools/test_architecture/rpg_gate_run.build_kernel`, or `WorldRepository.load_world_with_context` + `WorldCompiler.compile`.
