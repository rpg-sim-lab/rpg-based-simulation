---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES
artifact_type: investigation
tags: []
---

# Investigation: subjects remember the places they perceive as typed known places (S1)

**Written at close (2026-12-07).** The findings below were recorded in the ticket's Implementation Notes as the work went; this restates them. Evidence labels: inspected unless marked executed.

- **Twin equality (executed, #1045 7470335055):** E1-E5 pass; 56 vs 56 entities hold places and 0 differ; per-kind maximum 8; the final masked hash is the same for both arms (57bb3e51c5b3e63f).
- **Tick cost (executed, flag only):** NEW +6.4% vs main (85.2 vs 80.1 ms/tick, FLW s42 5000 t, one run per arm), down from 13-18% before the write-on-change fix; the owner accepted it as an M1 cost (#1045 7474528552). The writer's own code is about 1% of profiled time; no optimisation was done (owner 11-30).
- **Cause of the first cost:** the phase staged a cognition write for every body that re-saw any place, because `last_seen_tick` moved. Fixed by writing only on substance.
- **Pins the first list missed:** proof-digest tests, golden recordings, FIELD_RULES name set, the mechanism scope count. Resolved by the owner-approved rows 1-7 (#1045 7468968297), the row 5 correction (7471547505) and the atlas set 42 to 43 (7474528552).
- **Import cycle:** births.py and compiler.py import known_places lazily; retiring ticket TCK-20261207-KNOWN-PLACES-IS-IMPORTED-LAZILY-BY-BIRTHS-AND-THE-COMPILER-THROUGH-AN-ENGINE-CYCLE.
- **Limits:** P4 is a single run per arm; no homed newborn with a non-zero leash is tested (every leash is 0 today); `carcass:unknown` is unreachable by a grep of `entities_remove` producers (a dynamic producer was not read); the town-subject count changes between the first and final stage are inferred from counts, not by subject id.
