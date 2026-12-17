---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
tags: []
---

# investigation: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES

All "inspected" at main fbff4c4dc; nothing was run before the plan.

- Since S2a (#1087) `ways_in_reach` reads `known_place_of`, so both starvation columns came from the subject's known places: the record had no true column.
- Coordinates reached VAGUE/APPROXIMATE leads by five routes: `GuildAction.visit` (true map), `decay_stale_leads`, `apply_contradiction`, `process_rumor`, `create_lead` and the normalizer's partial/rumour leads. `LeadService.evaluate_lead_outcome` rebuilds a lead field by field.
- Readers of a lead's coordinate: the fused strategic pass (material blocker and observation confirm), `ResolveBlockerScorer`, detour suggestion, lead routing. `StrategicRedirectionSystem` also parses it but no pipeline phase calls it.
- `certification/scenarios.py` built a default-VAGUE lead with "1.0,0.0"; it is now PRECISE, which keeps its coordinate.
