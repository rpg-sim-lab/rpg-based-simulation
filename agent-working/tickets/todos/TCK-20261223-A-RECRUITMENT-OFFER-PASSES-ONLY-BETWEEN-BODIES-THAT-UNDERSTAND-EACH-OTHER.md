---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER
phase: open
date: 2026-12-23
tags: [cooperation, cognition, content]
---

# TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER

## Title
A recruitment offer passes only between bodies that can understand each other

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 14; src 51-150; layers 3

## Request Summary
In the pinned scenario `lifecycle_full_coverage_world`, on R3b's head, body 42 (a small plant eater, wild_creature) offers a recruitment contract to body 12 (a human merchant) at tick 21. Partner candidates are filtered by distance or trust and by hostility only. Nothing asks whether either body can make a contract.

R3b exposes this and did not create it: before R3b a merchant only scored lower for a requester that could not pay the role-1 hire cost, and any other non-hostile person could already be chosen.

rpg-designer ruled it 2026-12-23, by reading on origin/main a2111e0f0, nothing run.

A second case, seen 2026-12-25 in a trace of the decided-flight scene `6-True-goblin-49` (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA): a goblin (id 22, `opportunistic_humanoid`, language medium) offers a recruitment contract to the wolf hunting it (id 45, `instinctive_animal`, language none). SOC-06 bars the pair: one of the two has no language and they are of different kinds (the profiles are read from the data files, not from the run). The rows are the same on the tree with the scored brain and on its parent 990f2c7d5:

| tick | row |
|---|---|
| 2 | contract `cnt_recruit_22_45_1` RECRUITMENT 22 to 45, OFFERED, expiry 11 |
| 3 | the same contract ACTIVE, expiry 102 |
| 4 | group 10000 exists, leader 22, members [22, 45], shared target none |

The wolf starts 6 tiles from the goblin with hunger 85 and a posture of `engage` toward it.

## Scope
Proposed rule SOC-06, for docs/world_rules/social-lineage/social-relations.md, verbatim from rpg-designer:

> An offer of help or hire can only pass between two subjects that can understand each other. Two subjects that both have language can, whatever their kinds. Subjects without language can only within their own kind, where that kind is declared to cooperate. Understanding makes an offer possible; it never makes it welcome.

1. FIRST STEP, before any code: count offers, accepts and groups formed over the corpus worlds, split into person with animal, animal with animal of the same species, animal with animal of another species, both with language, and undead pairs as their own row.
2. The property is the cognition profile in data/content/living/cognition_profiles.yaml. `language_capacity` above "none" means the body has language. `social_reasoning: pack_basic` means it cooperates within its own species. Nothing in src reads either field today. Do not use `keeps_coin_and_trades`, `person` or `intelligence_tier`: dragonkin and spirits speak but keep no coin.
3. One symmetric check, read where partner candidates are chosen and again when an offer is accepted. The accept also refuses an offer already held in a loaded state.
4. Read the body's own cognition profile, else its species' profile. Do not reuse `_resolve_cognition_profile_id` (adventure_scorer): it has a HERO role branch and can return None.
5. `language_capacity` and `social_reasoning` become required in the schema, with a fixed value list, refused at load.
6. Filter before the 5-candidate cap, so barred bodies do not use up places.
7. Hostility and trust apply on top, as today.
8. List the creators of the other contract kinds (loan, trade, team-up, marriage) in the investigation. The same check applies when one of them is wired.

Why the own-kind clause: apart from the military_conflict writer, groups form only from a live contract (groups.py `_formation_partner`). Barring every body without language would also end wolf-with-wolf groups, and no pack mechanism exists to replace them. If one is built, the clause can move to it.

## Out of Scope
- The check on loan, trade, team-up and marriage contracts.
- Taming, companions and mounts. They are a bond with an animal, not a contract, and would be their own design. This rule does not close them off.
- A pack mechanism for animals.
- The `block_no_partner` pile-up itself (TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK).

## Acceptance Criteria
- The count of Scope 1 is recorded before the code change and again after it.
- An offer from an animal to a person is refused, and one from a person to an animal is refused.
- Two animals of the same cooperating species still form a group. Two of different species are refused.
- Two speakers of different kinds are allowed, one of them without the coin trait.
- An offer held in a loaded state between two barred bodies is refused at accept.
- An ACTIVE contract between two barred bodies in a loaded state expires normally, and no new offer follows.
- A body with no resolvable cognition profile is refused; the count reports such bodies.
- Barred bodies take none of the 5 candidate places.
- A cognition profile missing either field, or with a value outside the list, is refused at load.
- No kind, species or role name is tested in the code.
- The tick-21 offer from body 42 to body 12 disappears; the fixture is re-anchored with this reason.
- `block_no_partner` blockers and RESOLVE_BLOCKER wins of bodies without language are reported before and after. If they rise, rpg-designer decides before the merge ask.
- Before the merge ask, the owner has had the fyi through the lead: the rule text, the line that animals recruit only within their own kind, and whether the count shows person-with-animal parties are common today.
- SOC-06, the Bible (ch07 contract kinds), the parity ledger and a divergence entry land with the code.

## Related Tickets
- TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED (found there; lands first)
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK
- TCK-20261101-A-LODGER-OFFERS-AND-ACCEPTS-RECRUIT-CONTRACTS (another filter on the same candidate and accept paths)
- TCK-20261222-A-HIRE-PRICE-COMES-FROM-A-DECLARED-CONTRACT-TERM

## Related Docs
- docs/world_rules/social-lineage/social-relations.md (SOC-05)
- docs/mechanics/07_social_political_dynamics.md
- docs/guidelines/intentional_divergences.md (2.119, 2.205)

## Related Stored Artifacts
None.

## Related Code Areas
- src/domains/cooperation/providers.py, src/domains/cooperation/services.py, src/domains/cooperation/phase.py
- src/content/schema.py (CognitionProfileDefinition), src/content/validator.py
- src/engine/behavior_consumers.py (`get_cognition_profile_definition`)
- src/systems/world_systems/groups.py

## Assumptions / Open Questions
1. RULED (rpg-designer, 2026-12-23): a body for which neither its own nor its species' profile resolves is refused, and the count says how many such bodies the corpus worlds hold. One in a shipped world is a content defect to fix, not a case to allow.
2. It changes who forms groups, so it needs a behaviour kit and its own landing window.

## Durable state, lifecycle and clocks
No new durable state is expected. Existing offers and active contracts keep their clocks. A contract between two barred bodies that is already ACTIVE in a loaded state runs to its own end date and is not renewed: SOC-06 governs making an offer, so the change ends nothing by itself (rpg-designer, 2026-12-23).

## Problem
`PartnerCandidateProvider.get_candidates` keeps any body that is near or trusted and not hostile. The accept path does not ask either.

## Approach
Per the ruling in Scope. The count comes first.

## Revert Path
Revert the fix commit. No data migration is expected.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
