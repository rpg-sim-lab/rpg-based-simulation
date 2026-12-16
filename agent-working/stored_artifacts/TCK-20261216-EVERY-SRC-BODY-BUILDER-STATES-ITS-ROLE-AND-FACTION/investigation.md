---
status: historical
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION
artifact_type: investigation
tags: []
---

# investigation — TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION

Written at close from records (the run's own results and the parent's staging sections), not before the work.

Facts: parent `investigation.md` Q2 (the AST scan found no live world body relying on the 0 default). Found while building: `src/core/builder.py` is the file that defines the default (excluded from the guard by name); a factory that returns an unbuilt builder (`species_builder`) is checked at its callers; monster bodies in the certification builders keep role HERO, which is today's value (listed for R3). `test_campaign_state::test_entity_carry_forward_from_dict_missing_identity_keys` encoded the old tolerance and was narrowed.
