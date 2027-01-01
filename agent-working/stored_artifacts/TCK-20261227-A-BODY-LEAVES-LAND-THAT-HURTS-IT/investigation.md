---
status: historical
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
date: 2027-01-02
tags: []
---

# Investigation

Short record; the decisions and the code read are in `plan.md` and in the two design reads (`design_fit_reply.md`, `design_fit_diff_reply.md`).

- Before the change only a body that went to rest left land that takes health from it (divergence 2.137). Every other goal was scored with no look at the land, so a body stood and died on it, or went there for something small.
- One reader of the harm exists: `land_hazard.hazard_rate`. The price, the resting tile and the walk off all ask it.
- The goal competition is one list with one place for a price: before the score modifiers in `_rank_tier5_candidates`.
- Found on the way: a project that no goal scores is not priced (named in ch04); a walk off taken up again kept its old tile (repaired); the world generator gave wild land no kind of harm (repaired).
