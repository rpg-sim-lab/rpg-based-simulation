---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
artifact_type: plan
tags: []
---

# Docs draft (written during the code phase; applied to docs/ when the groups are settled; divergence number checked against main at that time)

- **docs/mechanics/04_strategic_cognition.md (perception):** a decision sees another body only through `perceived_neighbours` (radius, sense gate, then saliency top-k; the gate runs before the cap). A body lying in reach is seen through the same gate (salience only). A held entity target ends when the subject no longer perceives it; the step reads no position of an unperceived body (the navigation target stands as the last-perceived tile). "Coming for me" = the other closed the distance on its last step or hit the subject within the hit window; no other body's task or internal mode is read.
- **docs/world_rules/knowledge-agency/perception.md (PERC-02):** implementation note citing the query, `include_dead`, and the limits below.
- **docs/guidelines/intentional_divergences.md:** divergence <next free number on main; ticket text says 2.211, check it>, class Enforced; verification test path tests/unit/engine/test_decisions_read_bodies_through_perception.py and tests/unit/engine/test_perceived_neighbours.py. Records: saliency cap now over perceived bodies only; intent reads dropped (SURV-07 row 88 shift, reported); a dead target not perceived ends ABANDONED instead of RESOLVED.
- **docs/parity_ledger/strategic_cognition.yaml:** STRAT-353 status and v2_evidence (query, tests); P0 needs a passing test_path.
- **docs/engine/known_limitations.md (limits lines):** K2 grief is read from a body lying in reach, not from memory of a death (Item 4/5); K4 combat witnesses are all living bodies in range (unchanged, deferred); K5 whole-world censuses (adventure anchor, occupation headcount, coming of age) stay true-state, Item 4 ticket TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY; D28/A10 group leader/ally task reads are the group channel (Item 5, communication); D22/D24/D25 (combat risk scan, role model, cooperation radius) read the radius view unchanged until TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES (designer ruling b; D22 first); a held target lost from sight ends the objective and the hero does not search its last seen place until TCK-20261127-A-HERO-WHO-LOSES-SIGHT-OF-A-HELD-TARGET-SEARCHES-ITS-LAST-SEEN-PLACE (P3); intent reads in hostility `is_engaged` / TARGETED / acting-on pending the owner's answer on the pinned tests; legality's relation context reads the other's task (execution truth, A2).
- **Run after the docs:** `make knowledge-index-update` (gated host job, ask rpg-planner), `docs/REGISTRY.yaml` regeneration at close.
- **Report as:** P1 "0 unlisted, 3 deferred (D22, D24, D25; TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES)", never "0" alone; PN marks those three NOT MEASURED with that reason. The PERC-02b divergence also carries the deferred line.
