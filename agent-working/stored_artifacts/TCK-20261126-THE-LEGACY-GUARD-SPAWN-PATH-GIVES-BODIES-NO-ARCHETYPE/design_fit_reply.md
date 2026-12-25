---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
artifact_type: investigation
tags: [lifecycle]
---

# Design-fit reply (plan.md at c58c07538, read only, nothing run)

```
DESIGN-FIT TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
```

This is not a pass. The reply goes to the lead like any other.

Also fix while adding the list: the ticket's "Durable state: None new" does not hold. The plan adds `PopulationRecipeSpec.archetype_id` and `ResolvedEntityProfile.archetype_label_only` (the second is written to compile_context.json). State their key (population id) and lifecycle (set from the recipe, fixed at resolve, read at spawn, removed by which ticket).

## Advisory answers (no verdict)

### Flag or field overrides
Use the flag for PR 1. The alternative cannot keep the bodies identical on both build paths by data alone:
- Classic compile: yes, once `inventory_profile` override is read (today it becomes `inventory_seed`; per plan.md nothing reads it).
- Spawner path: no. `resolved_archetype_to_contract` takes stats, traits and profile ids from the row, and `build_entity` stamps them. `cognition_profile` and `drive_profile` are required on a row. New "none" handling would be needed, or an accepted body change.

### Fewer build paths after goods and gear
The alternative: two paths (native, classic) against three with the flag. It gets there only once the spawner differences above are settled, which no listed ticket does.

### When the flag goes
The plan's exit does not work as written. The flag is all-or-nothing: a label-only body takes the recipe branch, so naming gear or goods on a row does not reach it. TCK-20261226 (merchant goods) and TCK-20261202 (gear) therefore cannot land by editing rows. Before PR 1, the plan should say how each of them delivers its part to a label-only body, and name (or file) the ticket that removes the flag. That ticket owns the unscheduled decision: whether these bodies take the row's traits and profiles. Without it the flag has no end.

### Same name, two meanings
`archetype_id` on a recipe means label only; on a directly written population it means the whole row. Say so in the field description.

### Design notes for the rerun
- The flag's name ties to no kind or use case; the check is not specific to heroes or merchants (P6).
- Planned consumers: typed identity fields (TCK-20261127) reads the id and can use it unchanged; merchant goods (TCK-20261226) cannot use the flag unchanged.
- Current milestone epic: delivery_process.md points at `tickets/todos/`, but the epic is in `tickets/done/`. The line is stale (lead's to update).

## Open question 1: body counts
Confirmed by reading the 'resolved' yaml files. Bodies without an archetype: 30 heroes in 10 worlds (3 each), 15 merchants in 4 worlds (urban_political has 6), 6 bandit scouts in 1. Total 51. The ruling's "15 more fighters, 3 in each of 5 worlds" understates the heroes if all 10 worlds count; several of the 10 are unit or test worlds, and I did not check which the ruling meant. Disclose per world, and have the identity test cover all 51, not "30". Send the corrected count to rpg-designer, since it was part of the basis for the 0.8 merge ask.

## Open question 2: three PRs, one ticket
Each PR must close at least one completed ticket (delivery_process.md, "PR size"), and a commit names one ticket. File a child ticket for PR 1 and one for PR 2, each closing with its PR; this ticket closes with PR 3.
