---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
artifact_type: investigation
phase: done
date: 2026-12-20
tags: [testing]
---

# investigation for TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Evidence (inspected tier: AST read of main debcc1822, nothing imported or run)
- Oracle: rpg-planner's site list v1 (sha256 30ce9d32564a43a58cc07cfa9f8fe5fefe199c77037e943d635c3f64b4e2d717), measurement disk, taken at main debcc1822.
- A throwaway AST scan (callee-name set below, `src/<pkg>` in `name_switch_scan.SCAN`, scope joined with dots as name_switch does) gives 30 rows on main debcc1822. It reproduces every site in rpg's list.
- Callee set: faction_hostile, relation, perceived_hostile, is_feeding_kill, attack_allowed, are_entities_hostile, is_hostile_compat.
- Gating packages: every listed site is under ai, domains, engine or systems, all already in `SCAN`. No widening is needed; the scan reuses `name_switch_scan.SCAN` (the ticket says reuse, not copy).
- Nested scope: legality.py `has_hostile_at` reports as `LegalityServiceV2.check_flanking.has_hostile_at` (name_switch's dotted scope). intelligence.py:342 reports as the outer `StrategicIntelligenceSystem.fused_strategic_pass` (the inner `has_item` is not a def in the AST, so the scope is the outer method). Both match the way name_switch reports scopes.
- Rows beyond rpg's list: one, `src/content_semantics/faction.py` `are_entities_hostile` -> `is_hostile_compat`. It is the verdict's own internals; rpg said to exclude it, so it goes in an explicit excluded list with the reason.
- rpg named a second internal, the relation.py:259 legacy fallback. The scan finds no row there (the call is not by a name in the callee set), so an excluded entry for it would be stale. It is not added; I tell rpg-planner.
- serves.serves is a row marked `pair: false` (building controller vs body), per rpg.
- Not seen (stated in the probe's docstring): dynamic dispatch, getattr, a callee rebound to another name, a call through a lambda or partial.
- Same-faction compares (`get_faction_id_str(a) == get_faction_id_str(b)`): the detector is built, with unit cases. On main the scan finds none (hostility.py's compare is in `relation`'s legacy path or is gone; to be confirmed by the real-tree run on CI). If it finds none, zero pinned rows, as testing-planner said.
