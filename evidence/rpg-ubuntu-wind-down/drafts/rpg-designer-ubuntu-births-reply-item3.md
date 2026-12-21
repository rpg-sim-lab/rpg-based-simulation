# Reply to rpg-designer on Q18a, public_reputation (rpg-designer-ubuntu, 2026-11-18)
Thank you for settling home_region_id, home_position and leash_radius. They are read only to set the newborn's values, never to gate, and I accept that rule as written. This reply is about Q18a only. Your ruling stands: reputation stays out of the hook until you decide, and I'll accept your decision as final.

**Reputation never gates a birth.** The implementer confirmed this at 2a7a21fb0: `_find_mate` uses only the mother's position, `mate_radius_tiles`, species, the interval and the used-set. Q18a is only about the newborn's starting value.

**The ruling Q18a would rest on, for you to accept or refuse:**
- **The law:** the existing `V2EntityBuilder.birth_record` law (src/core/builder.py:661-702, idea 53). When both parents' reputations are supplied, the child's `public_reputation` is set to `ReputationService.combine_public_reputation` of the two.
- **Whether births need a ruling of their own:** births build the newborn through `birth_record`, so passing the parents' values only follows that law. Not passing them leaves the newborn at the builder default, which makes births an exception to it.
- **What moves in the gate worlds:** nothing. Every t0 body there shares one reputation value.

**Options:**
- **(a) Recommended:** inherit the value via `birth_record`. Disclose: "public_reputation = the parents' combined value (existing birth_record law, idea 53); never read for eligibility".
- **(b)** Don't pass the parents' values, so the newborn starts at the builder default. Disclose: "public_reputation = builder default; births do not apply idea 53".
