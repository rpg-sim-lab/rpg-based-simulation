---
status: authoritative
layer: architecture
authority: P1
audience: agent
tags: [architecture, cognition]
last_verified: "2026-12-17"
---

# Simulation design principles

Owner-confirmed on #1093 7800115598 (2026-12-17). This page distils the owner's design rulings into checks a reviewer can apply. It adds no rule of its own: each principle cites the rulings it comes from, and a newer owner ruling wins over this page. Architecture review checks plans against it (#1093 7800006115). Each review names the principles it checked and gives each a pass or a concern, with file:line.
## P1. Every action comes from the brain
Rulings: 7548260204, 7572551320.
Check: can the body act without passing through its thinking component? A reflex is allowed only as a fast path inside that component. It uses the same per-kind data, it shows in the same decision trace, and normal thinking reassesses it afterwards.
Example: on main, `in_place_survival_update` rests the body, eats carried food at hunger ≥ 40, or eats at a corpse before goal scoring, and the trace does not record it. That is the bad case. The good case: a starving body in extreme danger flees first because the brain scored fleeing higher.

## P2. Needs and goals propose; one selection picks
Ruling: 7651336050.
Check: does the plan add an `if` condition that picks one action for one case? Instead, each need or goal should propose an action with an urgency score on one shared scale held in data, and the best score wins. Danger competes with eating instead of vetoing it. Physical limits stay hard rules.
Example: "if hungry and wolf nearby then flee" is the bad case. The good case: hunger proposes eat at 0.7, danger proposes flee at 0.9, and flee wins. Raising the hunger weight in data can change the outcome without touching code.

## P3. Factors, not branches
Ruling: 7651559173.
Check: search the diff for `if day` / `else night`, `if kind == ...` or per-species branches in decision logic. Context such as time of day, weather or terrain should enter as a multiplier on scores: one shared formula, with per-kind numbers in data.
Example: ten species with night behaviour means ten numbers in data and one formula, not ten conditions.

## P4. No narrow exceptions to a foundation rule
Ruling: 7651419538.
Check: does the change bend a world rule (sight, night, movement, conservation) for one state or case? Only natural traits declared per kind may differ.
Example: better night sight at hunger 95+ was rejected. Only a kind's natural night vision changes night sight.

## P5. Kinds are equal; only properties differ
Rulings: 7074277591, 6966949325, 7074514233.
Check: does the code or a gate split by class (person vs monster, natural vs fantasy, eaten vs not eaten) instead of reading properties from data? Does a rule assume that every kind comes from natural biology?
Examples: no "person" victim class exists. Undead come from corpses or magic, not from births. Combat is counted by motive (hunt, defend, loot, aggression), not by diet.

## P6. Durable records and shared mechanisms have a neutral identity
Rulings: 7799757328, 7800077363.
Check (ask before code):
- Does the record's identity, key, lifecycle or seam signature name why one use wants it?
- Can a named second consumer use it without a breaking change or a checkpoint migration?
- Does the use-specific logic sit in a policy the use supplies, not in the lifecycle?
- Does the plan name the likely second consumers, so the reviewer can check them?

Bad example, PR #1154 `AreaSearch` before the fix (owner hold 7799757328, design confirmed 7800077363): the record was keyed by material and its lifecycle called `known_node_of`, so every future search would have been a "material" search and changing that would have needed a migration.
Good shape after the fix: key `intent_kind:subject@region_id`; a lifecycle that never reads the kind; a policy that supplies wanted, found and selected; and the remaining coupling written down (the sight check, ordering across kinds), with a tripwire test that fails if a second kind arrives before that deferral (TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE).

## P7. Tuning lives in data
Rulings: #715 6997644382 (all simulation configuration lives in data files), 7651559173 (per-kind numbers in data).
Check: does the diff add a numeric constant (a rate, radius, threshold or timer) in `src/`? It should live in data unless it is a physical law.
Example: `CAMP_FOOD_RADIUS` 8.0 stays in src for item 6 R1 because it was renamed, not added. It is a candidate to move to data.

## P8. Good enough and detectable, never case-specific
Ruling: 7505730069.
Check: does the fix work only for the observed case? Would the logic still make sense for the next kind or place? Is a failure visible (in a test, the trace or SimQ)?
Example: about 90% at 1x effort plus a later fix beats 99% at 3-5x. A patch that special-cases one world or one kind is not acceptable at any cost.

## P9. Judge by play, not realism; RPG core first
Rulings: 7572628217, 7131896269.
Check: is the design argued by "fun, diversity, unpredictability, richness" and by its effect on levelling, progression, combat and strategy? "That's how it works in reality" is not an acceptance criterion. Economy and politics only need to work well enough.
Example: real-world mechanisms are borrowed as shortcuts and dropped when they make play flatter.

