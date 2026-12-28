---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
artifact_type: investigation
date: 2026-12-29
tags: [social, cooperation]
---

# Design-fit reply (plan at b3dd0233d6, before code; source read selectively, nothing run)

```
DESIGN-FIT TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER
Identity: existing record, holder and other body's id; no new record or field
Lifecycle: unchanged; process_update writes, the campaign importer seeds
Consumers: card (step 2a) readers unchanged yes, moved_trust and known_trust no (notes 1, 2); told beliefs (C4) unchanged yes
Coupling: none to a kind or use case
Accepted coupling: none
Seams: none tied to one use
Principles: P5, P6, P8 met; P7 met (the numbers define the scale)
Verdict: FIT_WITH_NOTES
Reason: the holder-based readers are neutral; two functions expose today's dict, and the guard misses easy evasions.
```

## Notes, each with the change to make

1. **`moved_trust` returns today's dict and takes `SocialComponent`, so the card cannot use it.** Replace it with `moved(value: float, delta: float) -> float` (add and clamp). Both writers keep their loop: `new_trust[eid] = moved(stored_trust(new_trust, eid), delta)`.
2. **`known_trust` hands out the store; `known_trust_in` invites `or 0.5`.** Replace both with `known_ids(holder) -> AbstractSet[int]` (the dict's keys view, same order). `providers.candidate_ids` needs only ids. The two observability readers use `other_id in known_ids(prior)` and `trust_in`. That leaves eight functions, each with a caller.
3. **The guard misses a new default in these forms:**
   - `scores = rec.relationship_scores; scores.get(x, 0.0)`
   - `known = known_trust(e); known.get(x, 0.5)`
   - `known_trust_in(e, x) or 0.5`
   - `dict(e.social.trust_history).get(x, 0.5)`
   - a dict comprehension that filters on the value

   Note 2 removes the second and third. For the rest, allow by place, not by form. Report every read of `trust_history` or `relationship_scores`, and every `getattr` with either name, outside a closed list of (file, function) that copy or walk the whole record. An argument of `stored_trust(...)` is also allowed. Add the first, fourth and fifth forms to the self-test. This replaces "no file list, no exceptions": a closed list is stricter here. State the remaining limit: a default written around `known_ids` is not seen.
4. **"The later card changes only this module" is too strong.** Say: the deciding readers stay. The writers, the campaign record, the state hash, the presenter and `prune_low_salience` change with the card. Fading (step 3) also needs the tick and the other body's kind, so the signatures change then. Do not add those arguments now.

## Readers and writers
No deciding reader or writer of `trust_history` or `relationship_scores` in `src` is missing from the plan or the investigation. `private_trust` has no reader but its own count. `lifecycle.py:200` holds one more copy of the conversion, for bond sentiment only; leaving it is fine, but the module's "one conversion" should say "for trust".

## Later users
- **Grief:** `trust_in`, as planned.
- **Told beliefs (C4):** its design does not say which scale its acceptance value 0.3 is on. On the share a stranger (0.5) is believed, on the stored scale (0) it is not. Its plan must name the function.
- **Writers that raise trust:** they send `trust_delta` through `process_update` and need nothing new.

## The three recommendations
1. **Convert the bond sentiment: accept.** It follows the ruling of one conversion for decisions from 0 to 1.
2. **Clamp in the importer: accept.** One rule for adding to trust.
3. **Total distrust from history alone: accept and disclose.** It follows from "thresholds are not retuned" and the documented weight of 0.3. Add to the limits: S2 makes -1 reachable without a betrayal, since repeated abandonment cuts trust and writes no bond. That leader's offer can then pass the first gate, though a team-up still fails.

## Second check, on the finished diff (86b79f94bc)
Verdict: FIT_WITH_NOTES, no must-fix. Read only; tests were not reviewed.

- Neutral module, one home, layer and state rules kept, order of the record unchanged, the guard is sound for its purpose.
- For the card: the storage can change without touching the deciding readers, but fading computed at read time needs a tick they do not pass. The card's plan decides whether fading happens at read or at write.
- For the card: `known_ids` means "has a stored trust value". A card with only a grudge or a defeat must not appear there, or the `social_memory_created` event changes its meaning.
- Limits of the guard: it does not see `vars`, `asdict`, `attrgetter`, or a hand-written `(x + 1) / 2`.
- Told beliefs: that plan says whether 0.3 is a share or a stored value.

Sentence for the pull request: "Trust in another body now has one scale and one home, so every rule treats a stranger the same and a first good deed always counts as a gain."
