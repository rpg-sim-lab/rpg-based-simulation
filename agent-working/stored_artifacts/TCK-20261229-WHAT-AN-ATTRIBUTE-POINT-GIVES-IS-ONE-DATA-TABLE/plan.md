---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
A content family with one record, `attribute_uses`, under progression. The home of attribute terms adds up its rows.

## Decisions
1. **A row:** `attribute`, `changes`, `how`, and the fields that this `how` needs. `adds` needs `per_point` and `counted_from` (0 or 5) and may have `most`: the most the row may ADD, not the height of the attribute nor the result (grazing: 5 in 100 at the start, `most` 35, so 40 at the top). Each `how` owns its fields and their checks; `one more at a height` will have a height and no amount per point. The attribute's name is checked against the body's attribute record in code, not against the content file of attributes, which lacks three. No id: the pair of attribute and `changes` is the name and may stand once.
2. **`changes`** is a name from a fixed list in code. This change knows four: `largest_health`, `physical_attack`, `physical_defence`, `graze_chance` (today's dodge number). A new name comes with the code that asks for it.
3. **`how`** is a name too. This change knows one, `adds`: amount per point times the points above `counted_from`, at most `most`. The two others on the approved page, "quicker or longer by a share" and "one more at a height", come with their first row. The meaning of each word is code; a row holds no formula (#1093 8142474941).
4. **One function,** `attribute_amount(uses, changes, attributes)`, sums the rows of one target. All rows of one target have the same `how`, or the load stops; a later word says itself how its rows combine. `attribute_stat_terms` calls it four times. Health is cut to a whole number once, after its rows are summed: the same as today, because vitality's part is whole.
5. **Core may not read content.** The rows reach the core function as an argument. The derivation reads them from the warmed catalog. The build of a body takes them where a maker says that its stats are final; all makers stand above content. The rows are a required argument there, so no maker can forget them.
6. **Points below the start:** `counted_from: 5` counts nothing below 5, never less than nothing. The bar's speed, which today falls below 5, is not moved here: the graze change replaces it.
7. **The table is part of the catalog's fingerprint,** as every family. No save changes.

## Steps
One run. Family, schema, load checks, accessor; the function; the makers; tests; Bible 01 names the table as the home of the amounts; the content usage matrix gets its row.

## Proof
Two worlds, two seeds, one day each: the same state hash before and after. The fingerprint differs and is not part of it. Plus the unit tests of the ticket.

## Vision and consumers
Known next rows: magic attack and magic defence; largest stamina; quickness and grazing; carrying; then the shares of time of actions, sight, firmness, plans. Growth asks the same table when a body weighs where to put a point, so a use added later is seen without code. That is why every use belongs here and not in the settings of the system it changes. A system still keeps its own first number and its own meaning.

## Scope guards
No amount changes. No row for something no code asks for.

## Risks
A test that builds a body without the catalog fails where it did not before: it warms the catalog, as the skill rows already ask.

## Revert path
Revert the PR.

## Design review
2026-12-29: FIT_WITH_NOTES, all notes taken in. Sentence for the pull request: "What a point gives in health, attack, defence and dodge is now a row in one data file; no result changes."
