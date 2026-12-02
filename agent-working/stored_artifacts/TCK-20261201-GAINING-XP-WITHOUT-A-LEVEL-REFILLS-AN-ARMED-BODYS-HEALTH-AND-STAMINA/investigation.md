---
status: draft
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA
artifact_type: investigation
---
# Investigation (written before the branch; reading only, nothing run by this author)
rpg-implementer-3, 2026-12-01. Tree read: origin/main 86cf91782. Evidence by others (not re-run here): lane A #715 7300328189 (out_xp_refill.json df88752e, hand-made bodies, main b7ae07560) and #715 7300418150 (out_compiled_refill.json 36ad7ad0, a compiled frontier body), the designer's reads 0159e020 and 1999b585.
## Mechanism (inspected)
1. `EvolutionSystem.evaluate` (evolution.py, called at pipeline.py:378) skips a body only when `raw_delta == 0 and not ent_upd.identity` (:37-38). So any entity update with an identity sub-update is rewritten with `identity.evolution_level_set = new_level` (:121), where `new_level` is the CURRENT level when no level was gained.
2. `ApplyPath._apply_entity_update_to_dict` (apply.py:640-706) recomputes derived stats when `stats_dirty` (:652-665), then at :699 refills hp and stamina when `update.identity.evolution_level_set is not None` (always true after step 1) OR a reward-with-rise condition. So any identity update plus any other stats-dirty cause (attributes, equipment (the weapon's wear), a wound update, learned skills/traits/breakthroughs/class) refills.
3. The level rise test already exists in the same function: `evolution_level_set > entity.identity.evolution_level` at :661 and `curr_id.evolution_level > entity.identity.evolution_level` at :664.
## Executed evidence (others), as reported
A armed kill: hp 100 -> max, stamina 50 -> 100 (level unchanged); B unarmed kill: no refill (stamina 50 -> 42); C armed hit, no XP: no refill; compiled A' 50 -> 100 / 50 -> 100, B' and C' no refill, D' a real level refills (documented). S1: a landed skill refilled stamina (cooldown identity update + wear). One staged tick each; no frequency.
## Not shown
Frequency in any world; quest XP as the trigger; a wound as the trigger; territory/role/AP/recipe triggers (by reading only; see plan.md section 2); a killer that dies in the same tick.
## Other writers of hp/stamina to max: none on the tick path (plan.md section 3, by grep).
## Overlap
The ticket records no open duplicate. Divergences 2.114 documents the level-up refill as a source (kept). The strip (TCK-20261201-AN-ATTACKS-PROPOSAL-...) is the order dependency: after it, skills land for the first time, so each armed skill use would be a free refill; the strip's own wear is also a stats-dirty cause.
